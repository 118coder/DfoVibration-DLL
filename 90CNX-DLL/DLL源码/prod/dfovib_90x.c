/* ============================================================
 * 90 系新版 (90CNX / 95CN) 采集 DLL
 * 链路: FONT/震屏/死亡/位置 hook -> Local\DfoVibrationShm 环形缓冲 -> 宿主震动
 * 与 90CN 生产版同一协议 (vib_protocol.h VIB_SHM_VERSION 2)，宿主直接识别
 * 门控: 进程启动 >= 20s 且共享内存可用 -> 校验签名 -> 装 hook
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

void vib_get_counts(LONG *font, LONG *shake, LONG *die, LONG *walk);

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

/* ---------------- 共享内存环形缓冲 (与 90CN 同款 CAS 环) ---------------- */
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wsync-alignment"
static void ring_push(VibEvent *ev)
{
    VibRing *r;
    DWORD head, tail, pos, sz = sizeof(VibEvent), first;

    if (!g_shm) return;
    r = &g_shm->ring;
    for (;;) {
        head = r->head;
        tail = r->tail;
        if ((DWORD)(head - tail) >= r->capacity) return;
        pos = head % r->capacity;
        if (pos + sz <= r->capacity) {
            memcpy(r->data + pos, ev, sz);
        } else {
            first = r->capacity - pos;
            memcpy(r->data + pos, ev, first);
            memcpy(r->data, (BYTE *)ev + first, sz - first);
        }
        if (InterlockedCompareExchange((volatile LONG *)&r->head,
                                       (LONG)(head + sz), (LONG)head) == (LONG)head) {
            break;
        }
    }
    InterlockedIncrement((volatile LONG *)&g_shm->seq);
    g_shm->lastTick = ev->tick;
}
#pragma GCC diagnostic pop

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
    if (!g_shm) {
        CloseHandle(g_hMap);
        g_hMap = NULL;
        return 0;
    }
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

/* ---------------- collector: 10ms 行走停止判定 + 心跳 ---------------- */
static DWORD WINAPI collector_thread(LPVOID p)
{
    (void)p;
    while (g_running) {
        if (g_collectEnabled) {
            vib_poll_walk_stop();
            vib_poll_rank();
            vib_poll_fields();
        }
        Sleep(10);
    }
    return 0;
}

static void build_paths(void)
{
    char dllPath[MAX_PATH];
    char *slash, *dot;

    GetModuleFileNameA(g_hDllMod, dllPath, MAX_PATH);
    slash = strrchr(dllPath, '\\');
    if (!slash) { strcpy(g_logPath, "DfoVibration_dll.log"); return; }
    *slash = 0;
    dot = strrchr(slash + 1, '.');
    if (dot) *dot = 0;
    _snprintf(g_logPath, MAX_PATH, "%s\\%s_dll.log", dllPath, slash + 1);
}

static DWORD WINAPI worker_thread(LPVOID param)
{
    DWORD workerStart;
    (void)param;
    Sleep(1000);
    build_paths();
    log_rotate_check();
    dll_log2("========== 90 系新版 %s v0.3 pid=%lu log=%s ==========",
             VIB_PROFILE_NAME, (unsigned long)GetCurrentProcessId(), g_logPath);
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
                s_beat = now;
                vib_get_counts(&f, &s, &d, &w);
                vib_get_counts_ex(&rk);
                vib_get_counts_fields(&sk, &kp, &ar, &ae);
                dll_log2("alive collect=%d hooks=%d shm=%d | font=%ld shake=%ld die=%ld walk=%ld rank=%ld skill=%ld kp=%ld armor=%ld aerial=%ld",
                         g_collectEnabled, hooks_active(), g_shm ? 1 : 0, f, s, d, w, rk, sk, kp, ar, ae);
            }
        }

        if (!g_shm && now - workerStart > 2000) {
            if (!shm_open()) {
                Sleep(1000);
                continue;
            }
        }

        if (!g_collectEnabled && g_shm && now - workerStart >= 20000) {
            static const BYTE sigFont[8]  = VX_DAMAGE_FONT_SIG;
            static const BYTE sigShake[8] = VX_SHAKE_CONV_SIG;
            static const BYTE sigDie[8]   = VX_DIE_MONSTER_SIG;
            static const BYTE sigPos[8]   = VX_USER_POS_SIG;
            DWORD targets[4];
            int n = 0, ok = 0;

            if (sig_match(VX_DAMAGE_FONT, sigFont, 8)) targets[n++] = VX_DAMAGE_FONT;
            else dll_log2("SELFCHK damage_font @0x%08X 签名不符, 跳过", VX_DAMAGE_FONT);

            if (sig_match(VX_SHAKE_CONVERGE, sigShake, 8)) targets[n++] = VX_SHAKE_CONVERGE;
            else dll_log2("SELFCHK shake_converge @0x%08X 签名不符, 跳过", VX_SHAKE_CONVERGE);

            if (sig_match(VX_DIE_MONSTER, sigDie, 8)) targets[n++] = VX_DIE_MONSTER;
            else dll_log2("SELFCHK die_monster @0x%08X 签名不符, 跳过", VX_DIE_MONSTER);

            if (sig_match(VX_USER_POSITION, sigPos, 8)) targets[n++] = VX_USER_POSITION;
            else dll_log2("SELFCHK user_position @0x%08X 签名不符, 跳过", VX_USER_POSITION);

            if (n > 0) ok = hooks_install(targets, n);
            dll_log2("门控通过 (uptime=%lums) hooks=%d/%d", (unsigned long)(now - workerStart), ok, n);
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
