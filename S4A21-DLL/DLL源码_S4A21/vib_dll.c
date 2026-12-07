/* ============================================================
 * S4A21_CN (DNF.exe) 手柄震动采集插件  v0.1 标定版
 * ------------------------------------------------------------
 * 挂载: GameGaurd.dll 插件加载器(客户端补丁框架 ClientPatch)
 *       1) 把 DfoVibrationS4A21.dll / .ini 放进客户端根目录
 *       2) GameGaurd.ini [Plugins] 加一行 PluginN=DfoVibrationS4A21.dll
 *       加载器会 LoadLibraryW 后调用导出 ClientPatchPluginInit()(无参)
 *
 * 输出: 共享内存 Local\DfoVibrationShm (协议 vib_protocol.h v2)
 *       宿主 SorahkDFO / 网页小工具 V3 直接消费, 无需改动
 *
 * v0.1 定位 = 【全静音标定版】(跨版本适配方法论 公理三):
 *   - EmitEvents 默认 0: 不发任何震动事件, 只写日志
 *   - 先把"锚点是否命中、事件流长什么样"做成可观测的
 *   - 用户实测一份日志 -> 按证据开 emit (改 ini 即可, 不用重编译)
 * ============================================================ */
#include <windows.h>
#include <stdio.h>
#include <stdarg.h>
#include "hooks.h"
#include "s4a21_addrs.h"
#include "vib_protocol.h"

#define VIB_S4A21_NAME  "DfoVibrationS4A21"
#define VIB_S4A21_VER   "v0.8-biaoding+back+move"

/* ---------------- 配置(默认值: 全静音标定) ---------------- */
int g_cfg_emit = 0;        /* [Main] EmitEvents  默认 0 */
int g_cfg_diag = 1;        /* [Main] Diag        默认 1(标定期开) */
int g_cfg_pdump_sec = 60;  /* [Main] PdumpSec    对象快照间隔秒 */
int g_cfg_diff_sec = 2;    /* [Main] DiffSec     差分扫描间隔秒(只报变化) */
int g_cfg_mark_enable = 1; /* [Main] MarkEnable  1 = 允许标记键 */
int g_cfg_mark_key_a = 0x78; /* [Main] MarkKeyA  标记键 A 的 VK 码 (0x78=F9) */
int g_cfg_mark_key_b = 0x79; /* [Main] MarkKeyB  标记键 B 的 VK 码 (0x79=F10) */

/* ---------------- 模块信息 ---------------- */
static HMODULE g_module = NULL;
static char    g_dirA[MAX_PATH];      /* 模块目录(ANSI, 客户端目录为 ASCII) */
static wchar_t g_logPathW[MAX_PATH];
static char    g_iniPathA[MAX_PATH];

/* ---------------- 日志(CreateFileW, 不依赖 CRT 文件 I/O 与区域设置) ---------------- */
static HANDLE g_logH = INVALID_HANDLE_VALUE;
static CRITICAL_SECTION g_logCs;
static int g_logCsInit = 0;

static void log_open(void)
{
    if (g_logH != INVALID_HANDLE_VALUE) return;
    g_logH = CreateFileW(g_logPathW, FILE_APPEND_DATA, FILE_SHARE_READ | FILE_SHARE_WRITE,
                         NULL, OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (g_logH == INVALID_HANDLE_VALUE) return;
    SetFilePointer(g_logH, 0, NULL, FILE_END);
}

void vib_log(const char *fmt, ...)
{
    char body[768], line[832], ts[24];
    va_list ap;
    int n;
    DWORD wr;
    va_start(ap, fmt);
    n = vsnprintf(body, sizeof(body) - 1, fmt, ap);
    va_end(ap);
    if (n < 0) body[0] = 0; else body[sizeof(body) - 1] = 0;
    _snprintf(ts, sizeof(ts) - 1, "[%lu] ", (unsigned long)GetTickCount());
    ts[sizeof(ts) - 1] = 0;
    n = _snprintf(line, sizeof(line) - 1, "%s%s\r\n", ts, body);
    if (n < 0) return;
    line[sizeof(line) - 1] = 0;
    if (g_logCsInit) EnterCriticalSection(&g_logCs);
    if (g_logH != INVALID_HANDLE_VALUE)
        WriteFile(g_logH, line, (DWORD)strlen(line), &wr, NULL);
    if (g_logCsInit) LeaveCriticalSection(&g_logCs);
}

/* ---------------- 共享内存(与 90US/90JP 同协议) ---------------- */
static HANDLE  g_hMap = NULL;
static VibShm *g_shm = NULL;
static volatile LONG g_running = 0;
static volatile LONG g_started = 0;
static volatile LONG g_init_done = 0;   /* ★2026-12-07 初始化收尾标志(双路径共享) */
static BOOL          g_init_result = FALSE;
static HANDLE  g_thread = NULL;
static HANDLE  g_boot_thread = NULL;    /* ★2026-12-07 DllMain 自启线程(DETACH 时等待) */

void vib_collect(int type, DWORD strength, DWORD tick, DWORD count)
{
    VibRing *r;
    DWORD pos, head, tail, sz = sizeof(VibEvent);
    VibEvent ev;
    if (!g_shm || g_shm->magic != VIB_SHM_MAGIC) return;
    r = &g_shm->ring;
    if (!r->capacity) return;
    ev.type = (DWORD)type;
    ev.strength = strength;
    ev.tick = tick;
    ev.reserved = count;
    for (;;) {
        head = r->head;
        tail = r->tail;
        if ((DWORD)(head - tail) >= r->capacity - sz) return;   /* 满则丢弃, 绝不阻塞游戏 */
        if (InterlockedCompareExchange((LONG volatile *)&r->head, (LONG)(head + sz), (LONG)head) == (LONG)head)
            break;
    }
    pos = head % r->capacity;
    if (pos + sz <= r->capacity) {
        memcpy(r->data + pos, &ev, sz);
    } else {
        DWORD first = r->capacity - pos;
        memcpy(r->data + pos, &ev, first);
        memcpy(r->data, ((BYTE *)&ev) + first, sz - first);
    }
    InterlockedIncrement((LONG volatile *)&g_shm->seq);
    g_shm->lastTick = tick;
}

static int shm_open(void)
{
    g_hMap = CreateFileMappingA(INVALID_HANDLE_VALUE, NULL, PAGE_READWRITE, 0,
                                sizeof(VibShm), VIB_SHM_NAME);
    if (!g_hMap) { vib_log("[SHM] CreateFileMapping 失败 %lu", GetLastError()); return 0; }
    g_shm = (VibShm *)MapViewOfFile(g_hMap, FILE_MAP_ALL_ACCESS, 0, 0, sizeof(VibShm));
    if (!g_shm) {
        vib_log("[SHM] MapViewOfFile 失败 %lu", GetLastError());
        CloseHandle(g_hMap); g_hMap = NULL; return 0;
    }
    /* 只有全新块才初始化; 附着宿主已持有的旧块时绝不动 head/tail(跨会话续读) */
    if (g_shm->magic != VIB_SHM_MAGIC) {
        memset(g_shm, 0, sizeof(VibShm));
        g_shm->magic = VIB_SHM_MAGIC;
        g_shm->version = VIB_SHM_VERSION;
        g_shm->ring.capacity = VIB_RING_SIZE;
    }
    g_shm->gamePid = GetCurrentProcessId();
    g_shm->flags |= 1u;
    /* 探针地址表(宿主可据此核对版本) */
    g_shm->apiVersion[0] = S4_DMG_AGGREGATOR;
    g_shm->apiVersion[1] = S4_SHAKE_SEASON;
    g_shm->apiVersion[2] = S4_IAT_TEXTOUTW;
    vib_log("[SHM] ok magic=%08X ring=%u", (unsigned)VIB_SHM_MAGIC, (unsigned)VIB_RING_SIZE);
    return 1;
}

static void shm_close(void)
{
    if (g_shm) { g_shm->magic = 0; g_shm->flags &= ~1u; UnmapViewOfFile(g_shm); g_shm = NULL; }
    if (g_hMap) { CloseHandle(g_hMap); g_hMap = NULL; }
}

/* ---------------- 采集线程 ---------------- */
static DWORD WINAPI collector_thread(LPVOID p)
{
    DWORD tick = 0;
    (void)p;
    vib_log("[THREAD] 采集线程启动, 开始安装探针");
    probe_install();
    probe_dump_status();
    g_shm->flags |= 2u;                     /* ringReady */
    while (g_running) {
        collector_poll();
        if (++tick % 833 == 0 && g_shm)     /* 每 ~5s 保活 gamePid */
            g_shm->gamePid = GetCurrentProcessId();
        Sleep(6);
    }
    probe_uninstall();
    vib_log("[THREAD] 采集线程退出");
    return 0;
}

/* ---------------- 客户端身份自检 ----------------
 * 注意: clang(-m32 mingw) 不支持 MSVC 的 __try/__except, 这里改用
 * VirtualQuery 预检页可读性(与 hooks.c 的 mem_readable 同思路), 不触页。 */
static int page_readable(const void *p, DWORD n)
{
    MEMORY_BASIC_INFORMATION mbi;
    if (!p) return 0;
    if (!VirtualQuery(p, &mbi, sizeof(mbi))) return 0;
    if (mbi.State != MEM_COMMIT) return 0;
    if (mbi.Protect & (PAGE_NOACCESS | PAGE_GUARD)) return 0;
    return ((DWORD)(DWORD_PTR)mbi.BaseAddress + mbi.RegionSize) >=
           ((DWORD)(DWORD_PTR)p + n);
}

static void log_identity(void)
{
    HMODULE base = GetModuleHandleW(NULL);
    DWORD sz = 0, ts = 0;
    if (page_readable(base, sizeof(IMAGE_DOS_HEADER))) {
        IMAGE_DOS_HEADER *dos = (IMAGE_DOS_HEADER *)base;
        if (dos->e_magic == IMAGE_DOS_SIGNATURE && dos->e_lfanew > 0 &&
            page_readable((BYTE *)base + dos->e_lfanew, sizeof(IMAGE_NT_HEADERS32))) {
            IMAGE_NT_HEADERS32 *nt = (IMAGE_NT_HEADERS32 *)((BYTE *)base + dos->e_lfanew);
            if (nt->Signature == IMAGE_NT_SIGNATURE) {
                sz = nt->OptionalHeader.SizeOfImage;
                ts = nt->FileHeader.TimeDateStamp;
            }
        }
    }
    vib_log("[IDENT] pid=%lu base=%p SizeOfImage=%08X TimeDateStamp=%08X",
            GetCurrentProcessId(), (void *)base, sz, ts);
    vib_log("[IDENT] 分析基线 dnf.unpacked.crtfix.exe: SizeOfImage=05594000 TimeDateStamp=5858F5E6");
    vib_log("[IDENT] 注意: 运行期模块头来自加壳 DNF.exe, SizeOfImage 不同属正常; 判定只看字节签名");
}

/* ---------------- 配置读取 ---------------- */
static void load_config(void)
{
    UINT e, d, p;
    if (!g_iniPathA[0]) return;
    e = GetPrivateProfileIntA("Main", "EmitEvents", 0, g_iniPathA);
    d = GetPrivateProfileIntA("Main", "Diag", 1, g_iniPathA);
    p = GetPrivateProfileIntA("Main", "PdumpSec", 60, g_iniPathA);
    g_cfg_emit = (int)e;
    g_cfg_diag = (int)d;
    g_cfg_pdump_sec = (int)p;
    g_cfg_diff_sec = (int)GetPrivateProfileIntA("Main", "DiffSec", 2, g_iniPathA);
    g_cfg_mark_enable = (int)GetPrivateProfileIntA("Main", "MarkEnable", 1, g_iniPathA);
    g_cfg_mark_key_a = (int)GetPrivateProfileIntA("Main", "MarkKeyA", 0x78, g_iniPathA);
    g_cfg_mark_key_b = (int)GetPrivateProfileIntA("Main", "MarkKeyB", 0x79, g_iniPathA);
    vib_log("[CFG] EmitEvents=%d Diag=%d PdumpSec=%d DiffSec=%d Mark=%d keys=%d/%d",
            g_cfg_emit, g_cfg_diag, g_cfg_pdump_sec, g_cfg_diff_sec,
            g_cfg_mark_enable, g_cfg_mark_key_a, g_cfg_mark_key_b);
    if (!g_cfg_emit)
        vib_log("[CFG] ★当前为全静音标定模式: 只写日志, 不发任何震动事件");
}

/* ---------------- 路径 ---------------- */
static void init_paths(HMODULE mod)
{
    wchar_t wpath[MAX_PATH];
    wchar_t *p;
    int i;
    g_module = mod;
    if (!GetModuleFileNameW(mod, wpath, MAX_PATH)) return;
    p = wpath + lstrlenW(wpath);
    while (p > wpath && *p != L'\\') p--;
    if (p > wpath) *p = 0;
    lstrcpynW(g_logPathW, wpath, MAX_PATH - 1);
    lstrcatW(g_logPathW, L"\\" VIB_S4A21_NAME L".log");
    WideCharToMultiByte(CP_ACP, 0, wpath, -1, g_dirA, MAX_PATH, NULL, NULL);
    for (i = 0; g_dirA[i] && i < MAX_PATH - 40; i++) ;
    _snprintf(g_iniPathA, MAX_PATH - 1, "%s\\" VIB_S4A21_NAME ".ini", g_dirA);
    g_iniPathA[MAX_PATH - 1] = 0;
}

/* ---------------- 唯一初始化入口(幂等) ----------------
 * ★2026-12-07 双路径自启: 本 DLL 既可能被 GameGaurd 插件加载器 LoadLibrary 后
 * 主动调用 ClientPatchPluginInit(), 也可能被宿主(V3/SorahkDFO)直接 LoadLibrary
 * 注入(只触发 DllMain、不调任何导出)。两条路都落到这里:
 *   - g_started CAS 0->1 保证「只有一条路径真正执行初始化」;
 *   - 后到者自旋等 g_init_done, 拿到与首个执行者完全相同的结果 —— 互不冲突;
 *   - 初始化失败(签名不符/shm失败/线程失败)也置 g_init_done, 后到者立即返回 FALSE。 */
static BOOL do_init_once(void)
{
    int i;
    if (InterlockedCompareExchange(&g_started, 1, 0) != 0) {
        /* 另一条路径正在/已经初始化: 等它收尾(最多 10s), 返回同一结果 */
        for (i = 0; i < 2000 && g_init_done == 0; i++) Sleep(5);
        vib_log("[INIT] 重复入口(另一路径已初始化), 返回首次结果 %d", g_init_result);
        return g_init_result;
    }
    InitializeCriticalSection(&g_logCs);
    g_logCsInit = 1;
    log_open();
    vib_log("==========================================================");
    vib_log("DfoVibrationS4A21 %s  (S4A21_CN / DNF.exe)", VIB_S4A21_VER);
    vib_log("==========================================================");
    load_config();
    log_identity();

    if (!s4_validate_client()) {
        vib_log("[INIT] ★客户端字节签名不匹配 —— 拒绝安装探针(防客户端更新后崩溃)");
        vib_log("[INIT] 请把 EXE备份\\dnf.unpacked.crtfix.exe 重新标定, 更新 s4a21_addrs.h");
        g_init_result = FALSE;
        goto done;
    }
    vib_log("[INIT] 客户端签名校验通过");
    if (!shm_open()) { g_init_result = FALSE; goto done; }
    InterlockedExchange(&g_running, 1);
    g_thread = CreateThread(NULL, 0, collector_thread, NULL, 0, NULL);
    if (!g_thread) {
        vib_log("[INIT] 线程创建失败 %lu", GetLastError());
        g_init_result = FALSE;
        goto done;
    }
    vib_log("[INIT] 初始化完成");
    g_init_result = TRUE;

done:
    g_init_done = 1;   /* 放行后到者(含失败分支) */
    return g_init_result;
}

/* ---------------- 插件入口(GameGaurd/ClientPatch ABI) ----------------
 * 加载器(PluginLoader.cpp): LoadLibraryW 后 GetProcAddress("ClientPatchPluginInit")
 * 并【无参调用】。返回 TRUE=成功。初始化主体在 do_init_once(), 与 DllMain 自启共享。 */
__declspec(dllexport) BOOL __cdecl ClientPatchPluginInit(void)
{
    return do_init_once();
}

/* 诊断用导出(非必需): 让外部能确认 DLL 已加载 */
__declspec(dllexport) DWORD __cdecl DfoVibrationS4A21Loaded(void)
{
    return (DWORD)(DWORD_PTR)g_module;
}

/* ---------------- DllMain ----------------
 * 宿主直接 LoadLibrary 注入时没人调 ClientPatchPluginInit → 这里起延迟线程自启。
 * 延迟原因: DllMain 处于 loader lock 内, 不能在此做 InitializeCriticalSection /
 * CreateFile / CreateThread(collector) 等重活; 交给独立线程, 且在 DllMain 返回后运行。
 * 插件路径(GameGaurd)同时存在时, 两条路都进 do_init_once, g_started 保证只初始化一次。 */
static DWORD WINAPI bootstrap_thread(LPVOID p)
{
    (void)p;
    /* 双重保险: 等 DllMain / loader lock 释放、进程启动窗口过去; 计时器在宿主
     * 注入场景下进程已稳定, 150ms 只是避免与加载器/首个 tick 抢资源。 */
    Sleep(150);
    do_init_once();
    return 0;
}

BOOL WINAPI DllMain(HINSTANCE inst, DWORD reason, LPVOID reserved)
{
    (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(inst);
        init_paths(inst);
        /* 必须 create thread 而非直接初始化: DllMain 里做重活会死锁 loader lock。
         * 句柄留到 DETACH 再等/关 —— 不能立刻 CloseHandle 后就不管:
         * 否则 DLL 被 FreeLibrary 卸载时线程若还没跑完, 会跳到已释放的代码页。 */
        g_boot_thread = CreateThread(NULL, 0, bootstrap_thread, NULL, 0, NULL);
    } else if (reason == DLL_PROCESS_DETACH) {
        /* 卸载前等自启线程收尾(它内部最多等 10s, 这里给足但避免永久挂);
         * 采集线程随 g_running 归零自然退出, 不在此 join 以免 loader lock 期死等。 */
        if (g_boot_thread) {
            WaitForSingleObject(g_boot_thread, 12000);
            CloseHandle(g_boot_thread);
            g_boot_thread = NULL;
        }
    }
    return TRUE;
}
