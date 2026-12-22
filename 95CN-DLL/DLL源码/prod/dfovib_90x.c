/* ============================================================
 * 90 系新版 (90CNX / 95CN) 采集 DLL —— 90JP 对标修补版
 * 链路: hook -> Local\DfoVibrationShm 环形缓冲 -> 宿主震动
 * 协议: vib_protocol.h VIB_SHM_VERSION=2 (未改)
 * 门控: 进程启动 >= 20s 且共享内存可用 -> 逐条字节签名 -> 装钩
 * ============================================================ */
#include <windows.h>
#include <stdio.h>
#include <string.h>
#ifndef _WIN32_WINNT
#define _WIN32_WINNT 0x0501
#endif
#ifndef WINVER
#define WINVER 0x0501
#endif
#include "hooks_90x.h"
#include "vib_90x_addrs.h"
#include "vib_protocol.h"

static HANDLE g_hMap = NULL;
static VibShm *g_shm = NULL;
static volatile int g_running = 0;
volatile int g_ringReady = 0;
static volatile int g_workerStarted = 0;
static volatile int g_collectEnabled = 0;
static HANDLE g_hWorker = NULL;
static HANDLE g_hCollector = NULL;
static HMODULE g_hDllMod = NULL;
static char g_logPath[MAX_PATH] = "";
static char g_iniPath[MAX_PATH] = "";   /* ini 文件全路径 */
static char g_iniDir[MAX_PATH] = "";    /* DLL 所在目录 */

void dll_log2(const char *fmt, ...)
{
    FILE *fp;
    char buf[512];
    va_list ap;
    if (!g_logPath[0]) return;
    va_start(ap, fmt);
    _vsnprintf(buf, sizeof(buf) - 1, fmt, ap);
    va_end(ap);
    fp = fopen(g_logPath, "a");
    if (fp) { fprintf(fp, "[%lu] %s\n", (unsigned long)GetCurrentThreadId(), buf); fclose(fp); }
}

static void log_rotate_check(void)
{
    HANDLE h;
    DWORD size;
    char oldPath[MAX_PATH];
    if (!g_logPath[0]) return;
    h = CreateFileA(g_logPath, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE,
                    NULL, OPEN_EXISTING, 0, NULL);
    if (h == INVALID_HANDLE_VALUE) return;
    size = GetFileSize(h, NULL);
    CloseHandle(h);
    if (size > 2 * 1024 * 1024) {
        _snprintf(oldPath, sizeof(oldPath), "%s.old", g_logPath);
        DeleteFileA(oldPath);
        MoveFileA(g_logPath, oldPath);
    }
}

/* ---------------- 90JP 对标配置（ini 可关，默认全关 = 90JP 发布版）----------------
 * DfoVibration.ini 同目录:
 *   [Vib90JP]
 *   Diag=1           诊断日志（= 90JP 哨兵 DfoVibrationJP.diag）
 *   LegacyShake=1    恢复 shakeCore -> VEV_CRIT_SHAKE(25)
 *   FinalKill=1      BOSS 信号 -> VEV_FINAL_KILL(17)（用户决策：默认不接）
 *   Aerial=1         槽10+14 -> VEV_AERIAL(18)（90JP 停发）
 *   SelfStateFilter=1 + SelfStateRet=<hex>  自身状态流整条丢弃（retaddr 未定位）
 * 另: 同目录放空文件 DfoVibrationVX.diag 亦可开 Diag（等价 90JP 哨兵）。 */
static void load_config(void)
{
    char diagFile[MAX_PATH];
    g_vxDiag = GetPrivateProfileIntA("Vib90JP", "Diag", 0, g_iniPath);
    g_vxLegacyShake = GetPrivateProfileIntA("Vib90JP", "LegacyShake", 0, g_iniPath);
    g_cameraEvent = GetPrivateProfileIntA("Camera", "Event", g_vxLegacyShake ? 25 : 22, g_iniPath);
    if (g_cameraEvent != 21 && g_cameraEvent != 22 && g_cameraEvent != 25) g_cameraEvent = 0;
    g_vxFinalKill = GetPrivateProfileIntA("Vib90JP", "FinalKill", 0, g_iniPath);
    g_vxAerial = GetPrivateProfileIntA("Vib90JP", "Aerial", 0, g_iniPath);
    g_vxSelfStateFilt = GetPrivateProfileIntA("Vib90JP", "SelfStateFilter", 0, g_iniPath);
    g_vxSelfStateRet = GetPrivateProfileIntA("Vib90JP", "SelfStateRet", 0, g_iniPath);
    _snprintf(diagFile, sizeof(diagFile), "%s\\DfoVibrationVX.diag", g_iniDir);
    {
        HANDLE h = CreateFileA(diagFile, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE,
                               NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
        if (h != INVALID_HANDLE_VALUE) { g_vxDiag = 1; CloseHandle(h); }
    }
}

/* ---------------- 共享内存环形缓冲 (与 90CN 同款 CAS 环) ---------------- */
#ifdef __clang__
#pragma clang diagnostic push
#pragma clang diagnostic ignored "-Wsync-alignment"
#endif
static void ring_push(VibEvent *ev)
{
    VibRing *r;
    DWORD head, tail, pos, sz = sizeof(VibEvent), first;
    if (!g_shm) return;
    r = &g_shm->ring;
    /* 多生产者争用时最多尝试 64 次。先写完整事件，再公布 head，防止宿主读到半条。 */
    static volatile LONG writing;
    unsigned retries = 64;
    if (r->capacity != sizeof r->data) return;
    while (InterlockedCompareExchange(&writing, 1, 0)) {
        if (!--retries) return;
        YieldProcessor();
    }
    head = r->head;
    tail = r->tail;
    if ((DWORD)(head - tail) > sizeof r->data - sz) {
        InterlockedExchange(&writing, 0);
        return;
    }
    pos = head % sizeof r->data;
    first = (DWORD)sizeof r->data - pos;
    if (first > sz) first = sz;
    memcpy(r->data + pos, ev, first);
    if (first < sz) memcpy(r->data, (const BYTE *)ev + first, sz - first);
    InterlockedExchange((volatile LONG *)&r->head, (LONG)(head + sz));
    InterlockedIncrement((volatile LONG *)&g_shm->seq);
    g_shm->lastTick = ev->tick;
    InterlockedExchange(&writing, 0);
}
#ifdef __clang__
#pragma clang diagnostic pop
#endif

void vib_collect(int type, DWORD strength, DWORD tick, DWORD count)
{
    VibEvent ev;
    if (!g_ringReady) return;
    ev.type = (DWORD)type;
    ev.strength = strength;
    ev.tick = tick;
    ev.reserved = count;
    ring_push(&ev);
}

static int shm_open(void)
{
    if (g_shm) return 1;
    g_hMap = CreateFileMappingA(INVALID_HANDLE_VALUE, NULL, PAGE_READWRITE,
                                0, sizeof(VibShm), VIB_SHM_NAME);
    if (!g_hMap) {
        g_hMap = OpenFileMappingA(FILE_MAP_ALL_ACCESS, FALSE, VIB_SHM_NAME);
        if (!g_hMap) return 0;
    }
    g_shm = (VibShm *)MapViewOfFile(g_hMap, FILE_MAP_ALL_ACCESS, 0, 0, sizeof(VibShm));
    if (!g_shm) { CloseHandle(g_hMap); g_hMap = NULL; return 0; }
    if (g_shm->magic != VIB_SHM_MAGIC) {
        memset(g_shm, 0, sizeof(VibShm));
        g_shm->magic = VIB_SHM_MAGIC;
        g_shm->version = VIB_SHM_VERSION;
        g_shm->ring.capacity = VIB_RING_SIZE;
    }
    g_shm->gamePid = GetCurrentProcessId();
    g_shm->flags |= 1;
    return 1;
}

static void shm_close(void)
{
    if (g_shm) {
        g_shm->magic = 0;
        g_shm->flags &= ~1;
        g_shm->flags &= ~2;
        UnmapViewOfFile(g_shm);
        g_shm = NULL;
    }
    if (g_hMap) { CloseHandle(g_hMap); g_hMap = NULL; }
}

static int mem_valid(DWORD addr, DWORD size)
{
    MEMORY_BASIC_INFORMATION mbi;
    if (VirtualQuery((LPCVOID)addr, &mbi, sizeof(mbi)) == 0) return 0;
    if (mbi.State != MEM_COMMIT) return 0;
    if (mbi.Protect & (PAGE_NOACCESS | PAGE_GUARD)) return 0;
    if ((DWORD)((BYTE *)mbi.BaseAddress + mbi.RegionSize - addr) < size) return 0;
    return 1;
}

static int sig_match(DWORD ea, const BYTE *expect, int n)
{
    if (!mem_valid(ea, n)) return 0;
    return memcmp((const void *)ea, expect, n) == 0;
}

/* ---------------- collector: 6ms 轮询(90JP 节奏) + FONT 冲刷 + 心跳 ---------------- */
static DWORD WINAPI collector_thread(LPVOID p)
{
    (void)p;
    while (g_running) {
        if (g_collectEnabled) {
            vib_poll_walk_stop();
            vib_poll_rank();
            vib_poll_fields();
            vib_flush_font();           /* 90JP: 6ms 冲刷 FONT 分类桶 */
        }
        Sleep(6);
    }
    return 0;
}

static void build_paths(void)
{
    char dllPath[MAX_PATH];
    char *slash, *dot;
    GetModuleFileNameA(g_hDllMod, dllPath, MAX_PATH);
    slash = strrchr(dllPath, '\\');
    if (!slash) {
        strcpy(g_logPath, "DfoVibration_dll.log");
        strcpy(g_iniPath, "DfoVibration.ini");
        strcpy(g_iniDir, ".");
        return;
    }
    *slash = 0;
    dot = strrchr(slash + 1, '.');
    if (dot) *dot = 0;
    _snprintf(g_logPath, MAX_PATH, "%s\\%s_dll.log", dllPath, slash + 1);
    _snprintf(g_iniDir, MAX_PATH, "%s", dllPath);
    _snprintf(g_iniPath, MAX_PATH, "%s\\DfoVibration.ini", dllPath);
}

static DWORD WINAPI worker_thread(LPVOID param)
{
    DWORD workerStart;
    (void)param;
    Sleep(1000);
    build_paths();
    load_config();
    log_rotate_check();
    dll_log2("========== 90 系新版 %s v1.0-jpalign pid=%lu ==========",
             VIB_PROFILE_NAME, (unsigned long)GetCurrentProcessId());
    dll_log2("CFG diag=%d legacyShake=%d finalKill=%d aerial=%d selfState=%d ret=%08X",
             g_vxDiag, g_vxLegacyShake, g_vxFinalKill, g_vxAerial,
             g_vxSelfStateFilt, g_vxSelfStateRet);
    dll_log2("CFG cameraEvent=%d", g_cameraEvent);
    if (g_vxFinalKill)
        dll_log2("CFG NOTE: FinalKill=1 需用户明确授权；当前未安装 BOSS hook(只登记通道)");
    workerStart = GetTickCount();

    for (;;) {
        DWORD now;
        if (!g_running) break;
        now = GetTickCount();

        {
            static DWORD s_beat = 0;
            if (now - s_beat >= 30000) {
                LONG f = 0, s = 0, d = 0, w = 0, rk = 0;
                LONG sk = 0, kp = 0, ar = 0, ae = 0;
                LONG se = 0, cm = 0, sc = 0;
                s_beat = now;
                vib_get_counts(&f, &s, &d, &w);
                vib_get_counts_ex(&rk);
                vib_get_counts_fields(&sk, &kp, &ar, &ae);
                vib_get_counts_new(&se, &cm, &sc);
                dll_log2("[PERF] alive collect=%d hooks=%d shm=%d | font=%ld shake=%ld die=%ld walk=%ld rank=%ld skill=%ld kp=%ld armor=%ld aerial=%ld season=%ld cam=%ld screen=%ld",
                         g_collectEnabled, hooks_active(), g_shm ? 1 : 0,
                         f, s, d, w, rk, sk, kp, ar, ae, se, cm, sc);
            }
        }

        if (!g_shm && now - workerStart > 2000) {
            if (!shm_open()) { Sleep(1000); continue; }
        }

        if (!g_collectEnabled && g_shm && now - workerStart >= 20000) {
            static const BYTE sigFont[10]  = VX_DAMAGE_FONT_SIG10;
            static const BYTE sigShake[11] = VX_SHAKE_CONV_SIG11;
            static const BYTE sigDie[10]   = VX_DIE_MONSTER_SIG10;
            static const BYTE sigPos[9]    = VX_USER_POS_SIG9;
            static const BYTE sigSeason[10]= VX_SEASON_SIG10;
            static const BYTE sigScreen[6] = { 0x55,0x8B,0xEC,0x8B,0x45,0x2C };
            static const BYTE sigCam[10]   = VX_CAM_SETTER_SIG10;
            /* ★固定槽位: targets[i] <-> stub i; 0=不装, 绝不压缩数组 */
            DWORD targets[VIB_MAX_HOOKS] = { 0, 0, 0, 0, 0, 0, 0 };
            int n = 0, ok = 0;

            /* 90JP 发布版必装: FONT(0) / DIE(2) / SEASON(4)。
             * SHAKE(1) 按 Camera.Event 安装，SCREEN(5) 仅诊断。
             * USER_POS(3) 只计数保留。CAM(6) 仅诊断时装。 */
            if (sig_match(VX_DAMAGE_FONT, sigFont, 10)) targets[0] = VX_DAMAGE_FONT, n++;
            else dll_log2("SELFCHK font @0x%08X 签名不符, 跳过", VX_DAMAGE_FONT);

            if ((g_cameraEvent || g_vxDiag) && sig_match(VX_DAMAGE_FONT, sigFont, 10) &&
                sig_match(VX_SHAKE_CONVERGE, sigShake, 11) &&
                sig_match(VX_SHAKE_CONVERGE + 11, (const BYTE[]){0x75,0x16,0x38,0x86,VX_SHAKE_FIELD_OFF & 255,VX_SHAKE_FIELD_OFF >> 8,0,0}, 8))
                targets[1] = VX_SHAKE_CONVERGE, n++;
            else if (g_cameraEvent || g_vxDiag)
                dll_log2("SELFCHK shake_core @0x%08X 签名不符, 跳过", VX_SHAKE_CONVERGE);

            if (sig_match(VX_DIE_MONSTER, sigDie, 10)) targets[2] = VX_DIE_MONSTER, n++;
            else dll_log2("SELFCHK die_monster @0x%08X 签名不符, 跳过", VX_DIE_MONSTER);

            if (sig_match(VX_USER_POSITION, sigPos, 9)) targets[3] = VX_USER_POSITION, n++;
            else dll_log2("SELFCHK user_position @0x%08X 签名不符, 跳过", VX_USER_POSITION);

            if (sig_match(VX_SEASON_SHAKE, sigSeason, 10)) targets[4] = VX_SEASON_SHAKE, n++;
            else dll_log2("SELFCHK season_shake @0x%08X 签名不符, 跳过", VX_SEASON_SHAKE);

#if VX_SHAKE_SCREEN != 0
            if (g_vxDiag && sig_match(VX_SHAKE_SCREEN, sigScreen, 6))
                targets[5] = VX_SHAKE_SCREEN, n++;
            else if (g_vxDiag)
                dll_log2("SELFCHK shake_screen @0x%08X 签名不符, 跳过", VX_SHAKE_SCREEN);
#endif

#if VX_CAM_SETTER != 0
            if (g_vxDiag && sig_match(VX_CAM_SETTER, sigCam, 10))
                targets[6] = VX_CAM_SETTER, n++;
            else if (g_vxDiag)
                dll_log2("SELFCHK cam_setter @0x%08X 签名不符, 跳过", VX_CAM_SETTER);
#endif

            if (n > 0) ok = hooks_install(targets, VIB_MAX_HOOKS);
            dll_log2("门控通过 (uptime=%lums) hooks=%d/%d",
                     (unsigned long)(now - workerStart), ok, n);
            g_collectEnabled = 1;
            g_ringReady = 1;
            g_shm->flags |= 2;
        }
        Sleep(500);
    }

    g_collectEnabled = 0;
    hooks_uninstall();
    g_ringReady = 0;
    shm_close();
    return 0;
}

__declspec(dllexport) void __cdecl DfoVibrationLoaded(void)
{
    if (InterlockedCompareExchange((volatile LONG *)&g_workerStarted, 1, 0) == 0) {
        g_running = 1;
        CreateThread(NULL, 0, worker_thread, NULL, 0, NULL);
        CreateThread(NULL, 0, collector_thread, NULL, 0, NULL);
    }
}

__declspec(dllexport) void __cdecl VibPluginLoaded(void) { DfoVibrationLoaded(); }
__declspec(dllexport) void __cdecl VibPluginDeinit(void) { g_running = 0; }

BOOL WINAPI DllMain(HINSTANCE hDll, DWORD reason, LPVOID reserved)
{
    if (reason == DLL_PROCESS_ATTACH) {
        g_hDllMod = (HMODULE)hDll;
        DisableThreadLibraryCalls(hDll);
        if (InterlockedCompareExchange((volatile LONG *)&g_workerStarted, 1, 0) == 0) {
            g_running = 1;
            g_hWorker = CreateThread(NULL, 0, worker_thread, NULL, 0, NULL);
            g_hCollector = CreateThread(NULL, 0, collector_thread, NULL, 0, NULL);
        }
    } else if (reason == DLL_PROCESS_DETACH) {
        g_running = 0;
        if (reserved == NULL) {
            if (g_hWorker) { WaitForSingleObject(g_hWorker, 1500); g_hWorker = NULL; }
            if (g_hCollector) { WaitForSingleObject(g_hCollector, 1500); g_hCollector = NULL; }
            g_collectEnabled = 0;
            hooks_uninstall();
            g_ringReady = 0;
            shm_close();
        }
    }
    return TRUE;
}
