/* ============================================================
 * dfovib.c —— S4A21 R2 采集 DLL 主体
 * ------------------------------------------------------------
 * 分工(见 hooks.h):
 *   本文件     日志 / 配置 / 共享内存环 / 采集线程 / 导出 / DllMain
 *   hooks.c    锚点校验 / 装钩 / 事件翻译
 *
 * 挂载(两条路并存, 第十三轮结论):
 *   1) GameGaurd 插件: LoadLibrary 后调用 ClientPatchPluginInit()
 *   2) 宿主直接注入:  只触发 DllMain, 由 bootstrap_thread 自启
 *   两条路都进 do_init_once(), g_started CAS 保证只真正初始化一次。
 *
 * 启动快: ClientPatchPluginInit 只开线程就返回; 解壳等待 / 验签 / 装钩
 *         全在采集线程里做(上一版在游戏主线程同步等 10s 会卡启动)。
 * ============================================================ */
#include <windows.h>
#include <stdio.h>
#include <stdarg.h>
#include <stdlib.h>
#include <string.h>
#include "hooks.h"
#include "common/vib_protocol.h"

#define VIB_NAME  "DfoVibrationS4A21"
#define VIB_VER   "v2.1-r2-coldfix"

/* ---------------- 配置(默认全静音标定) ---------------- */
int g_cameraEvent = 22;
int   g_cfg_emit        = 0;    /* [Main] EmitEvents   0=只写日志 */
int   g_cfg_loglevel    = 2;    /* [Main] LogLevel     0..3 */
DWORD g_cfg_local_actor = 0;    /* [Main] LocalActorId 0=未知 */
int   g_cfg_hooks       = 1;    /* [Main] HooksEnable  1=装钩 0=只加载(隔离测试) */
DWORD g_cfg_probe_mask  = 0x3FFu; /* [Main] Probes 位掩码, bit i = 第 i 个探针(默认全开) */
int   g_cfg_aerial      = 0;      /* [Main] Aerial: 1=发 VEV_AERIAL(18), 默认关(90JP 停发) */

/* ---------------- 模块 / 路径 ---------------- */
static HMODULE g_module = NULL;
static wchar_t g_logPathW[MAX_PATH];
static char    g_iniPathA[MAX_PATH];
static char    g_dirA[MAX_PATH];

/* ---------------- 日志 ---------------- */
#define LOG_QUEUE_CAP 128u
#define LOG_LINE_CAP  832u
typedef struct { volatile LONG state; char line[LOG_LINE_CAP]; } LogSlot;
static LogSlot          g_logQueue[LOG_QUEUE_CAP];
static volatile LONG    g_logCursor = 0;
static volatile LONG    g_logDropped = 0;
static HANDLE           g_logH = INVALID_HANDLE_VALUE;

/* 给崩溃取证模块用: 它要自己开一个独立句柄(不能共用这里的日志锁) */
const wchar_t *vib_log_path_w(void)
{
    return g_logPathW;
}

static void log_open(void)
{
    if (g_logH != INVALID_HANDLE_VALUE) return;
    g_logH = CreateFileW(g_logPathW, FILE_APPEND_DATA,
                         FILE_SHARE_READ | FILE_SHARE_WRITE, NULL,
                         OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (g_logH == INVALID_HANDLE_VALUE) return;
    SetFilePointer(g_logH, 0, NULL, FILE_END);
}

void vib_log(int level, const char *fmt, ...)
{
    char body[768], line[LOG_LINE_CAP];
    va_list ap;
    int n, k;
    LONG start;

    if (level > g_cfg_loglevel) return;
    va_start(ap, fmt);
    n = vsnprintf(body, sizeof(body), fmt, ap);
    va_end(ap);
    if (n < 0) body[0] = 0;
    body[sizeof(body) - 1] = 0;

    n = _snprintf(line, sizeof(line) - 1, "[%lu] %s\r\n",
                  (unsigned long)GetTickCount(), body);
    if (n <= 0) return;
    line[sizeof(line) - 1] = 0;

    /* bounded MPSC enqueue: no file I/O, sleep, or critical section here */
    start = InterlockedIncrement(&g_logCursor);
    for (k = 0; k < (int)LOG_QUEUE_CAP; k++) {
        unsigned idx = ((unsigned)start + (unsigned)k) & (LOG_QUEUE_CAP - 1u);
        if (InterlockedCompareExchange(&g_logQueue[idx].state, 1, 0) == 0) {
            memcpy(g_logQueue[idx].line, line, (size_t)n);
            g_logQueue[idx].line[n] = 0;
            InterlockedExchange(&g_logQueue[idx].state, 2);
            return;
        }
    }
    InterlockedIncrement(&g_logDropped); /* full queue: drop rather than stall gameplay */
}

/* Collector-thread only: blocking writes stay outside game callbacks. */
static void log_flush_queue(void)
{
    unsigned i;
    DWORD wr;
    for (i = 0; i < LOG_QUEUE_CAP; i++) {
        LogSlot *slot = &g_logQueue[i];
        if (InterlockedCompareExchange(&slot->state, 3, 2) != 2) continue;
        if (g_logH != INVALID_HANDLE_VALUE)
            WriteFile(g_logH, slot->line, (DWORD)strlen(slot->line), &wr, NULL);
        InterlockedExchange(&slot->state, 0);
    }
    {
        LONG dropped = InterlockedExchange(&g_logDropped, 0);
        if (dropped > 0)
            vib_log(LOG_ERR, "[LOG] 非阻塞日志队列满, 丢弃 %ld 条", (long)dropped);
    }
}

/* ---------------- 共享内存环 ---------------- */
static HANDLE   g_hMap = NULL;
static VibShm  *g_shm = NULL;
static volatile LONG g_running = 0;
static volatile LONG g_started = 0;
static volatile LONG g_init_done = 0;
static BOOL     g_init_result = FALSE;
static HANDLE   g_hCollector = NULL;
static HANDLE   g_hBoot = NULL;

/* 游戏线程调用: 只做一次 CAS 写环, 绝不阻塞、绝不打日志 */
void vib_emit(int type, DWORD strength, DWORD count)
{
    VibRing *r;
    DWORD head, tail, pos, sz = sizeof(VibEvent), first;
    DWORD tick = GetTickCount();
    VibEvent ev;

    if (!g_shm || g_shm->magic != VIB_SHM_MAGIC) return;
    r = &g_shm->ring;
    if (!r->capacity) return;

    ev.type = (DWORD)type;
    ev.strength = strength;
    ev.tick = tick;
    ev.reserved = count;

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
    memcpy(r->data + pos, &ev, first);
    if (first < sz) memcpy(r->data, (const BYTE *)&ev + first, sz - first);
    InterlockedExchange((volatile LONG *)&r->head, (LONG)(head + sz));
    InterlockedIncrement((LONG volatile *)&g_shm->seq);
    g_shm->lastTick = tick;
    InterlockedExchange(&writing, 0);
}

static int shm_open(void)
{
    if (g_shm) return 1;
    g_hMap = CreateFileMappingA(INVALID_HANDLE_VALUE, NULL, PAGE_READWRITE,
                                0, sizeof(VibShm), VIB_SHM_NAME);
    if (!g_hMap) {
        vib_log(LOG_ERR, "[SHM] CreateFileMapping 失败 %lu", GetLastError());
        return 0;
    }
    g_shm = (VibShm *)MapViewOfFile(g_hMap, FILE_MAP_ALL_ACCESS, 0, 0, sizeof(VibShm));
    if (!g_shm) {
        vib_log(LOG_ERR, "[SHM] MapViewOfFile 失败 %lu", GetLastError());
        CloseHandle(g_hMap);
        g_hMap = NULL;
        return 0;
    }
    /* 宿主已持有旧块时绝不清 head/tail —— 跨会话续读 */
    if (g_shm->magic != VIB_SHM_MAGIC) {
        memset(g_shm, 0, sizeof(VibShm));
        g_shm->magic = VIB_SHM_MAGIC;
        g_shm->version = VIB_SHM_VERSION;
        g_shm->ring.capacity = VIB_RING_SIZE;
    }
    g_shm->gamePid = GetCurrentProcessId();
    g_shm->flags |= VIB_FLAG_ATTACHED;
    g_shm->apiVersion[0] = S4_DMG_AGGREGATOR;
    g_shm->apiVersion[1] = S4_FN_IS_BACK_ATTACK;
    g_shm->apiVersion[2] = S4_DIE_MONSTER;
    g_shm->apiVersion[3] = S4_PLAY_RESULT;
    g_shm->apiVersion[4] = S4_CHANGE_HP;
    g_shm->apiVersion[5] = S4_USER_POSITION;
    g_shm->apiVersion[6] = S4_START_MAP;
    vib_log(LOG_INFO, "[SHM] ok magic=%08X ring=%u", (unsigned)VIB_SHM_MAGIC,
            (unsigned)VIB_RING_SIZE);
    return 1;
}

static void shm_close(void)
{
    if (g_shm) {
        g_shm->flags &= ~(VIB_FLAG_ATTACHED | VIB_FLAG_RINGREADY);
        g_shm->magic = 0;
        UnmapViewOfFile(g_shm);
        g_shm = NULL;
    }
    if (g_hMap) { CloseHandle(g_hMap); g_hMap = NULL; }
}

/* ---------------- 路径 / 配置 ----------------
 * ini / log 跟【部署文件名】走(不是编译名):
 *   部署成 DfoVibration.dll      -> DfoVibration.ini / DfoVibration.log
 *   部署成 DfoVibrationS4A21.dll -> DfoVibrationS4A21.ini / .log
 * 宿主按体系统一命名(S4= DfoVibration.dll), 配置必须能跟着走, 否则读不到。
 * ini 兼容回退: <base>.ini 不存在时再找 DfoVibrationS4A21.ini。 */
static void init_paths(HMODULE mod)
{
    wchar_t wpath[MAX_PATH], baseW[MAX_PATH];
    wchar_t *dir, *name, *dot;
    DWORD pathLen;

    g_module = mod;
    pathLen = GetModuleFileNameW(mod, wpath, MAX_PATH);
    if (!pathLen || pathLen >= MAX_PATH) return;
    dir = wpath + lstrlenW(wpath);
    while (dir > wpath && *dir != L'\\') dir--;
    name = (dir > wpath) ? dir + 1 : wpath;
    if (dir > wpath) *dir = 0;                     /* wpath = 目录 */

    lstrcpynW(baseW, name, MAX_PATH);
    dot = baseW + lstrlenW(baseW);
    while (dot > baseW && *dot != L'.') dot--;
    if (dot > baseW) *dot = 0;                     /* 去掉 .dll */

    WideCharToMultiByte(CP_ACP, 0, wpath, -1, g_dirA, MAX_PATH, NULL, NULL);
    if (lstrlenW(wpath) + lstrlenW(baseW) + 6 > MAX_PATH) return;

    lstrcpynW(g_logPathW, wpath, MAX_PATH - 1);
    lstrcatW(g_logPathW, L"\\");
    lstrcatW(g_logPathW, baseW);
    lstrcatW(g_logPathW, L".log");

    _snprintf(g_iniPathA, MAX_PATH - 1, "%s\\%ls.ini", g_dirA, baseW);
    g_iniPathA[MAX_PATH - 1] = 0;
    if (GetFileAttributesA(g_iniPathA) == INVALID_FILE_ATTRIBUTES &&
        lstrcmpiW(baseW, L"" VIB_NAME) != 0) {
        _snprintf(g_iniPathA, MAX_PATH - 1, "%s\\" VIB_NAME ".ini", g_dirA);
        g_iniPathA[MAX_PATH - 1] = 0;
    }
}

static void load_config(void)
{
    if (!g_iniPathA[0]) return;
    g_cameraEvent = GetPrivateProfileIntA("Camera", "Event", 22, g_iniPathA);
    if (g_cameraEvent != 21 && g_cameraEvent != 22) g_cameraEvent = 0;
    vib_log(LOG_INFO, "[CFG] cameraEvent=%d", g_cameraEvent);
    g_cfg_emit = (int)GetPrivateProfileIntA("Main", "EmitEvents", 0, g_iniPathA);
    g_cfg_loglevel = (int)GetPrivateProfileIntA("Main", "LogLevel", 2, g_iniPathA);
    g_cfg_local_actor = (DWORD)GetPrivateProfileIntA("Main", "LocalActorId", 0, g_iniPathA);
    g_cfg_hooks = (int)GetPrivateProfileIntA("Main", "HooksEnable", 1, g_iniPathA);
    if (g_cfg_hooks != 0) g_cfg_hooks = 1;
    {
        char buf[32];
        GetPrivateProfileStringA("Main", "Probes", "0x3FF", buf, sizeof(buf), g_iniPathA);
        g_cfg_aerial = GetPrivateProfileIntA("Main", "Aerial", 0, g_iniPathA);
        g_cfg_probe_mask = (DWORD)strtoul(buf, NULL, 0) & 0x3FFu;
        if (!g_cfg_probe_mask) g_cfg_probe_mask = 0x3FFu;
    }
    if (g_cfg_loglevel < 0) g_cfg_loglevel = 0;
    if (g_cfg_loglevel > 3) g_cfg_loglevel = 3;
    vib_log(LOG_INFO, "[CFG] EmitEvents=%d LogLevel=%d LocalActorId=%u HooksEnable=%d Probes=%03X Aerial=%d",
            g_cfg_emit, g_cfg_loglevel, (unsigned)g_cfg_local_actor, g_cfg_hooks,
            (unsigned)g_cfg_probe_mask, g_cfg_aerial);
    if (!g_cfg_hooks)
        vib_log(LOG_INFO, "[CFG] HooksEnable=0: 只加载不装钩(隔离测试模式)");
    if (!g_cfg_emit)
        vib_log(LOG_INFO, "[CFG] 当前为静音标定模式: 只写日志, 不发事件");
}

static void log_identity(void)
{
    HMODULE base = GetModuleHandleW(NULL);
    DWORD sz = 0, ts = 0;
    IMAGE_DOS_HEADER *dos;
    IMAGE_NT_HEADERS32 *nt;

    dos = (IMAGE_DOS_HEADER *)base;
    if (dos && dos->e_magic == IMAGE_DOS_SIGNATURE && dos->e_lfanew > 0) {
        nt = (IMAGE_NT_HEADERS32 *)((BYTE *)base + dos->e_lfanew);
        if (nt->Signature == IMAGE_NT_SIGNATURE) {
            sz = nt->OptionalHeader.SizeOfImage;
            ts = nt->FileHeader.TimeDateStamp;
        }
    }
    vib_log(LOG_INFO, "[IDENT] pid=%lu base=%p SizeOfImage=%08X TimeDateStamp=%08X",
            GetCurrentProcessId(), (void *)base, sz, ts);
}

/* ---------------- 采集线程 ---------------- */
/* 解壳/登录/进图都可能晚于注入; 锚点区域在壳里, 先等签名出现再装钩 */
static int wait_client_ready(void)
{
    int i, stable = 0;
    DWORD t0 = GetTickCount();

    /* 2026-12-13 冷启动首崩修复: 验签(7/10 投票)在解壳半途就可能凑够通过,
     * 过早装钩会崩。现要求"验签通过 + 解壳完成判定"连续 2 次(隔 250ms)
     * 同时成立才放行 —— 瞬时假象撑不过第 2 次, 真解壳完成则稳定通过。 */
    for (i = 0; i < 240 && g_running; i++) {          /* 240 * 250ms = 60s */
        if (s4_validate_client() && s4_client_unpacked_ready()) {
            if (++stable >= 2) {
                vib_log(LOG_INFO, "[INIT] 客户端签名校验通过+解壳稳定 (%lu ms)",
                        GetTickCount() - t0);
                log_flush_queue();
                return 1;
            }
        } else {
            stable = 0;
        }
        if (i % 20 == 19)
            vib_log(LOG_INFO, "[INIT] 等待客户端解壳/映射... %lu ms (稳定 %d/2)",
                    GetTickCount() - t0, stable);
        log_flush_queue();
        Sleep(250);
    }
    if (!g_running) {
        vib_log(LOG_INFO, "[INIT] 采集在验签前被卸载请求中止 (属正常卸载)");
        log_flush_queue();
        return 0;
    }
    vib_log(LOG_ERR, "[INIT] 60s timeout: signatures not stable, collection disabled");
    log_flush_queue();
    return 0;
}

static DWORD WINAPI collector_thread(LPVOID param)
{
    (void)param;
    vib_log(LOG_INFO, "[THREAD] 采集线程启动 tid=%lu", GetCurrentThreadId());

    vib_crash_install();                  /* 先把取证挂上, 后面出什么事都有记录 */

    if (!wait_client_ready()) { log_flush_queue(); return 0; }
    if (!shm_open()) { log_flush_queue(); return 0; }

    if (!g_cfg_hooks) {
        vib_log(LOG_ERR, "[INIT] HooksEnable=0: 跳过全部装钩, 只跑保活(隔离测试)");
        g_shm->flags |= VIB_FLAG_RINGREADY;
    } else {
        int n = hooks_install();
        vib_log(LOG_INFO, "[INIT] 探针安装完成 %d/%d", n, (int)PB_COUNT);
        if (n == 0) {
            vib_log(LOG_ERR, "[INIT] 一个探针都没装上, 采集线程空转");
            log_flush_queue();
            return 0;
        }
        g_shm->flags |= VIB_FLAG_RINGREADY;   /* 装钩后再放行, 宿主不会读到半初始化 */
    }

    while (g_running) {
        DWORD now = GetTickCount();
        hooks_tick(now);
        if (g_shm) g_shm->gamePid = GetCurrentProcessId();
        log_flush_queue();
        Sleep(50);
    }

    hooks_uninstall();
    vib_log(LOG_INFO, "[THREAD] 采集线程退出");
    log_flush_queue();
    return 0;
}

/* ---------------- 唯一初始化入口(幂等) ---------------- */
static BOOL do_init_once(void)
{
    int i;

    if (InterlockedCompareExchange(&g_started, 1, 0) != 0) {
        for (i = 0; i < 2000 && g_init_done == 0; i++) Sleep(5);
        vib_log(LOG_INFO, "[INIT] 重复入口(另一路径已初始化), 返回首次结果 %d",
                (int)g_init_result);
        return g_init_result;
    }
    log_open();
    vib_log(LOG_INFO, "==========================================================");
    /* 身份自证串: 宿主按 "target=<版本>" 认客户端(与其它版本构建同约定) */
    vib_log(LOG_INFO, "target=S4A21 anchors=%d  %s %s  (S4A21_CN / DNF.exe)",
            (int)PB_COUNT, VIB_NAME, VIB_VER);
    vib_log(LOG_INFO, "==========================================================");
    load_config();
    log_identity();

    InterlockedExchange(&g_running, 1);
    g_hCollector = CreateThread(NULL, 0, collector_thread, NULL, 0, NULL);
    if (!g_hCollector) {
        vib_log(LOG_ERR, "[INIT] 采集线程创建失败 %lu", GetLastError());
        InterlockedExchange(&g_running, 0);
        g_init_result = FALSE;
        InterlockedExchange(&g_init_done, 1);
        log_flush_queue();
        return FALSE;
    }

    g_init_result = TRUE;
    vib_log(LOG_INFO, "[INIT] 初始化完成(异步)");
    InterlockedExchange(&g_init_done, 1);
    return TRUE;
}

/* ---------------- 导出 ---------------- */
__declspec(dllexport) BOOL __cdecl ClientPatchPluginInit(void)
{
    return do_init_once();
}

__declspec(dllexport) DWORD __cdecl DfoVibrationS4A21Loaded(void)
{
    return (DWORD)(DWORD_PTR)g_module;
}

/* ---------------- DllMain ---------------- */
static DWORD WINAPI bootstrap_thread(LPVOID p)
{
    (void)p;
    Sleep(150);            /* 等 DllMain 返回 / loader lock 释放 */
    do_init_once();
    return 0;
}

BOOL WINAPI DllMain(HINSTANCE inst, DWORD reason, LPVOID reserved)
{
    (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(inst);
        init_paths(inst);
        g_hBoot = CreateThread(NULL, 0, bootstrap_thread, NULL, 0, NULL);
    } else if (reason == DLL_PROCESS_DETACH) {
        InterlockedExchange(&g_running, 0);
        if (reserved) return TRUE; /* 进程已退出，不在加载器锁里等待 */
        if (g_hBoot) {
            WaitForSingleObject(g_hBoot, 3000);
            CloseHandle(g_hBoot);
            g_hBoot = NULL;
        }
        if (g_hCollector) {
            WaitForSingleObject(g_hCollector, 2000);
            CloseHandle(g_hCollector);
            g_hCollector = NULL;
        }
        shm_close();
    }
    return TRUE;
}
