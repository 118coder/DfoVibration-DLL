/* ============================================================
 * 90CN 生产版 - 采集 DLL 主程序 (SorahkDFO 宿主对齐)
 * 挂载: DfoVibration_90CN_Loader.exe (v1.2+) 注入, DLL 文件名 = DfoVibration.dll
 *       (宿主只认游戏进程内的 DfoVibration.dll 模块名)
 * 链路: FONT hook + 只读轮询 -> Local\DfoVibrationShm 环形缓冲 -> 宿主发震动
 * 架构依据: 开发文档/四轮实测定稿_探针v1.3.md
 *   - 行为事件/TextOutW = 死路线, 不实现
 *   - 进图门控 (n2500 有效 + 30s) 后才装 hook/开采集 (探针方案)
 *   - 进程退出 (DETACH reserved!=NULL) 跳过清理, 防退出时序 AV (探针方案)
 * ============================================================ */
#include <windows.h>
#ifndef _WIN32_WINNT
#define _WIN32_WINNT 0x0501
#endif
#ifndef WINVER
#define WINVER 0x0501
#endif
#include <stdio.h>
#include <string.h>
#include "hooks_90cn.h"
#include "../common/vib_protocol.h"
#include "../common/vib_90cn_addrs.h"
#include "../common/ini_util.h"

int g_cameraEvent = 22; /* 0=关，21=旧宿主，22=独立镜头 */

/* ---------------- 全局状态 ---------------- */
static HANDLE  g_hMap = NULL;
static VibShm *g_shm = NULL;
static volatile int g_running = 0;
volatile int g_ringReady = 0;   /* v1.5: 去 static (hooks_90cn.c 的 vib_dispatch_shake_entry 引用) */
static volatile int g_workerStarted = 0;
static volatile int g_collectEnabled = 0;   /* 门控通过后置 1 */
static HANDLE g_hWorker = NULL;
static HANDLE g_hCollector = NULL;
static HMODULE g_hDllMod = NULL;
static char g_iniPath[MAX_PATH] = "";
static char g_logPath[MAX_PATH] = "";

/* ---------------- 日志 ---------------- */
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

/* ---------------- 共享内存环形缓冲 (US 同款 CAS 环) ----------------
 * VibShm 为 pack(1) 协议结构, 编译器无法证明 CAS 目标 4 字节对齐而告警;
 * 实际 MapViewOfFile 返回页对齐基址, head@52/tail@56/capacity@60 偏移均为
 * 4 的倍数, 对齐成立 (US 同款结构实机运行数月), 抑制该诊断 */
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
        g_shm->magic = 0;            /* 通知宿主连接失效 */
        g_shm->flags &= ~1;
        g_shm->flags &= ~2;
        UnmapViewOfFile(g_shm);
        g_shm = NULL;
    }
    if (g_hMap) { CloseHandle(g_hMap); g_hMap = NULL; }
}

/* ---------------- 只读内存访问 ---------------- */
static int mem_valid(DWORD addr, DWORD size)
{
    MEMORY_BASIC_INFORMATION mbi;
    if (VirtualQuery((LPCVOID)addr, &mbi, sizeof(mbi)) == 0)
        return 0;
    if (mbi.State != MEM_COMMIT)
        return 0;
    if (mbi.Protect & (PAGE_NOACCESS | PAGE_GUARD))
        return 0;
    if ((DWORD)((BYTE *)mbi.BaseAddress + mbi.RegionSize - addr) < size)
        return 0;
    return 1;
}

static DWORD try_read(DWORD addr)
{
    if (!mem_valid(addr, 4)) return 0;
    return *(volatile DWORD *)addr;
}

/* 安装前签名校验 */
static int sig_match(DWORD ea, const BYTE *expect, int n)
{
    if (!mem_valid(ea, n)) return 0;
    return memcmp((const void *)ea, expect, n) == 0;
}

/* ---------------- collector 线程 (6ms 聚合冲刷 + 轮询) ---------------- */
static DWORD WINAPI collector_thread(LPVOID p)
{
    (void)p;
    while (g_running) {
        if (g_collectEnabled) {
            vib_flush_counts();
            rank_poll();
            vib_flush_rank_extra();
            if (g_cameraEvent) vib_poll_shake_ctl();
        }
        Sleep(6);
    }
    return 0;
}

/* ---------------- worker 线程 (门控 + 安装 + ini 开关) ---------------- */
/* ini/log 按 DLL 自身文件名派生 (宿主只认 DfoVibration.dll 模块名):
 *   DfoVibration.dll -> DfoVibration.ini / DfoVibration_dll.log (US 生态同款) */
static void build_paths(void)
{
    char dllPath[MAX_PATH];
    char *slash, *dot;

    GetModuleFileNameA(g_hDllMod, dllPath, MAX_PATH);
    slash = strrchr(dllPath, '\\');
    if (!slash) { strcpy(g_iniPath, "DfoVibration.ini"); goto derivLog; }
    *slash = 0;
    dot = strrchr(slash + 1, '.');
    if (dot) *dot = 0;                       /* 去掉 .dll */
    _snprintf(g_iniPath, MAX_PATH, "%s\\%s.ini", dllPath, slash + 1);
derivLog:
    strcpy(g_logPath, g_iniPath);
    dot = strrchr(g_logPath, '.');
    if (dot) *dot = 0;
    strcat(g_logPath, "_dll.log");
}

static DWORD WINAPI worker_thread(LPVOID param)
{
    int lastEnabled = -1;
    VibConfig cfg;
    DWORD workerStart;

    (void)param;
    /* 延迟 1s: 避开 DllMain loader lock 窗口 */
    Sleep(1000);
    build_paths();
    g_cameraEvent = GetPrivateProfileIntA("Camera", "Event", 22, g_iniPath);
    if (g_cameraEvent != 21 && g_cameraEvent != 22) g_cameraEvent = 0;
    log_rotate_check();
    dll_log2("========== 90CN 生产版 v7.0 (手感对齐US: FONT聚合/MOVE速度映射/轮询6ms) pid=%lu ini=%s ==========",
             (unsigned long)GetCurrentProcessId(), g_iniPath);
    workerStart = GetTickCount();

    for (;;) {
        DWORD now;
        if (!g_running) break;
        now = GetTickCount();

        /* ini 开关 (enabled=0 时卸载并停采集, 宿主/用户可控) */
        if (g_iniPath[0]) ini_load_config(g_iniPath, &cfg);
        else cfg.enabled = 1;

        /* 心跳 (30s) */
        {
            static DWORD s_beat = 0;
            if (now - s_beat >= 30000) {
                s_beat = now;
                dll_log2("alive enabled=%d collect=%d hooks=%d shm=%d",
                         cfg.enabled, g_collectEnabled, hooks_active(), g_shm ? 1 : 0);
            }
        }

        if (cfg.enabled != lastEnabled) {
            dll_log2("enabled change %d -> %d", lastEnabled, cfg.enabled);
            if (cfg.enabled) {
                if (shm_open()) {
                    lastEnabled = cfg.enabled;
                } else {
                    dll_log2("shm_open FAILED (宿主未运行? 保持重试)");
                    Sleep(2000);
                    continue;
                }
            } else {
                g_collectEnabled = 0;
                hooks_uninstall();
                g_ringReady = 0;
                shm_close();
                lastEnabled = cfg.enabled;
            }
        }

        /* 进图门控 (探针四轮方案): n2500 指针有效 + 启动 >=30s */
        if (!g_collectEnabled && cfg.enabled) {
            DWORD gp = try_read(CN_N2500_PTR);
            if (gp && mem_valid(gp, 0x100) && now - workerStart >= 30000) {
                /* FONT hook: 签名校验先行 (探针四轮验证的签名) */
                static const BYTE fontSig[6] = { 0x55, 0x8B, 0xEC, 0x6A, 0xFF, 0x68 };
                static const BYTE camSig[] = {0x55,0x8B,0xEC,0x8A,0x45,0x24,0x56,0x8B,0xF1,0x84,0xC0,0x75,0x16,0x38,0x86,0xB8,0x07,0,0};
                DWORD targets[2] = {0};
                int n = 0, ok = 0;

                if (sig_match(CN_DAMAGE_FONT, fontSig, 6)) {
                    targets[0] = CN_DAMAGE_FONT; n++;
                } else {
                    dll_log2("SELFCHK damage_font @0x%08X 签名不符, 拒绝 hook (版本变了?)",
                             CN_DAMAGE_FONT);
                }
                /* 保留槽位，FONT 失败时相机仍用槽 1。 */
                if (g_cameraEvent && sig_match(CN_SHAKE_CONVERGE, camSig, sizeof camSig)) {
                    targets[1] = CN_SHAKE_CONVERGE; n++;
                } else if (g_cameraEvent) dll_log2("SELFCHK camera mismatch, skipped");
                if (n) ok = hooks_install(targets, 2);
                dll_log2("cameraEvent=%d hooks=%d/%d", g_cameraEvent, ok, n);
                g_ringReady = 1;
                g_collectEnabled = 1;
                g_shm->flags |= 2;
            }
        }
        Sleep(500);
    }

    /* worker 退出 (仅显式卸载路径; 进程退出时 DETACH 不等线程) */
    g_collectEnabled = 0;
    hooks_uninstall();
    g_ringReady = 0;
    shm_close();
    return 0;
}

/* ---------------- 导出 (注入器/宿主可选调用, 幂等) ---------------- */
__declspec(dllexport) void __cdecl DfoVibrationLoaded(void)
{
    if (InterlockedCompareExchange((volatile LONG *)&g_workerStarted, 1, 0) == 0) {
        g_running = 1;
        CreateThread(NULL, 0, worker_thread, NULL, 0, NULL);
        CreateThread(NULL, 0, collector_thread, NULL, 0, NULL);
    }
}

__declspec(dllexport) void __cdecl VibPluginLoaded(void)
{
    DfoVibrationLoaded();
}

__declspec(dllexport) void __cdecl VibPluginDeinit(void)
{
    g_running = 0;
}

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
        /* 探针四轮定案: 进程退出 (reserved != NULL) 时清理必崩 (退出时序 AV),
         * 只停线程标志, 由 OS 统一回收; 显式 FreeLibrary 才走完整卸载 */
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
