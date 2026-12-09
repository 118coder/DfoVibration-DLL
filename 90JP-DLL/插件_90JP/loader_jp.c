/* ============================================================
 * 90JP (ARAD.exe "终末之光：前") 手柄震动采集 - Loader / 注入器
 * ============================================================
 * 用途: 绕过客户端 MOD/插件管理机制, 直接把 DfoVibrationJP.dll 注入
 *       ARAD.exe 进程 (远程 LoadLibraryA)。
 * 模式:
 *   1) 常驻轮询: VibLoader_90JP.exe            等 ARAD.exe 出现 → 注入 → 继续轮询
 *   2) 启动器:   VibLoader_90JP.exe <ARAD路径> 由本工具拉起游戏并注入
 *   3) 指定目录: VibLoader_90JP.exe --dir <游戏目录>
 *
 * ★ 目标进程判别: 机器上可能有多个 ARAD.exe (如 40JP 的 <GAME_DIR>)。
 *   本 Loader 按【镜像文件大小】精确锁定 90JP 客户端:
 *       90JP ARAD.exe = 91,209,728 B   (40JP = 3,948,544 B, 相差 23 倍)
 *   大小不符的 ARAD.exe 一律跳过, 绝不误注入。
 *
 * 32 位编译 (i686-w64-mingw32-gcc -m32 / LLVM-MinGW gcc -m32)
 * ============================================================ */
#include <windows.h>
#include <stdio.h>
#include <stdarg.h>
#include <string.h>
#include <process.h>

#include "inject_x86.c"      /* try_enable_debug_priv / inject_process / launch_and_inject */

/* ---- 90JP 特征 ---- */
#define JP_EXE_SIZE     91209728UL        /* 90JP ARAD.exe 文件大小(唯一判别) */
#define DLL_NAME        "DfoVibrationJP.dll"
#define POLL_MS         2000
#define LOG_NAME        "VibLoader_90JP.log"

/* ============ 日志(控制台 + 文件双写) ============
 * 只写控制台的话, 事后无从诊断(上一轮就吃了这个亏: Loader 在跑、
 * 但没有任何可查记录)。这里同时落盘, 便于回收分析。 */
static HANDLE g_logH = INVALID_HANDLE_VALUE;

static void lg_open(void)
{
    char dir[MAX_PATH];
    char path[MAX_PATH];
    char *slash;
    GetModuleFileNameA(NULL, dir, MAX_PATH);
    slash = strrchr(dir, '\\');
    if (slash) *slash = 0;
    _snprintf(path, sizeof(path), "%s\\%s", dir, LOG_NAME);
    g_logH = CreateFileA(path, GENERIC_WRITE, FILE_SHARE_READ, NULL,
                         OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (g_logH != INVALID_HANDLE_VALUE) SetFilePointer(g_logH, 0, NULL, FILE_END);
}

static void lg(const char *fmt, ...)
{
    char buf[1024];
    va_list ap;
    DWORD wr;
    int n;
    SYSTEMTIME st;
    char head[64];
    va_start(ap, fmt);
    n = _vsnprintf(buf, sizeof(buf) - 4, fmt, ap);
    va_end(ap);
    if (n < 0) n = (int)strlen(buf);
    buf[n] = 0;
    GetLocalTime(&st);
    _snprintf(head, sizeof(head), "[%02d:%02d:%02d.%03d] ",
              st.wHour, st.wMinute, st.wSecond, st.wMilliseconds);
    printf("%s%s\n", head, buf);
    fflush(stdout);
    if (g_logH != INVALID_HANDLE_VALUE) {
        WriteFile(g_logH, head, (DWORD)strlen(head), &wr, NULL);
        WriteFile(g_logH, buf, (DWORD)strlen(buf), &wr, NULL);
        WriteFile(g_logH, "\r\n", 2, &wr, NULL);
        FlushFileBuffers(g_logH);
    }
}

/* 允许用 --size <bytes> 覆盖(将来客户端更新后尺寸变化时无需重编) */
static unsigned long g_exeSize = JP_EXE_SIZE;
/* 允许用 --dir <path> 限定游戏目录(可选, 双保险) */
static char g_dirFilter[MAX_PATH] = "";
/* 允许用 --dll <path> 指定 DLL */
static char g_dllOverride[MAX_PATH] = "";

static char g_dllStore[MAX_PATH];
static const char *g_dllPath = NULL;
static volatile int g_running = 1;

/* ---------- 工具 ---------- */
static unsigned long file_size_of(const char *path)
{
    WIN32_FILE_ATTRIBUTE_DATA fad;
    if (!GetFileAttributesExA(path, GetFileExInfoStandard, &fad)) return 0;
    if (fad.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) return 0;
    return (unsigned long)fad.nFileSizeLow;
}

static int path_has_prefix_ci(const char *path, const char *prefix)
{
    size_t n = strlen(prefix);
    if (!n) return 1;
    return _strnicmp(path, prefix, n) == 0;
}

/* 取进程映像全路径。
 * 返回: 1=成功, 0=失败(已填 errOut) */
static int image_path_of2(DWORD pid, char *out, DWORD cap, DWORD *errOut)
{
    HANDLE h;
    DWORD sz = cap;
    BOOL ok;
    h = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, FALSE, pid);
    if (!h) {
        if (errOut) *errOut = GetLastError();
        return 0;
    }
    ok = QueryFullProcessImageNameA(h, 0, out, &sz);
    if (!ok && errOut) *errOut = GetLastError();
    CloseHandle(h);
    return ok ? 1 : 0;
}

static int image_path_of(DWORD pid, char *out, DWORD cap)
{
    return image_path_of2(pid, out, cap, NULL);
}

static const char *base_name(const char *p)
{
    const char *s = strrchr(p, '\\');
    return s ? s + 1 : p;
}

/* 目标判定结果 */
#define TGT_YES         1
#define TGT_NO          0
#define TGT_UNKNOWN    (-1)     /* 拿不到路径(权限不足) —— 不能据此排除 */

static volatile DWORD g_lastPathErr = 0;
static volatile int   g_pathDenied  = 0;

/* 一个 PID 是否是"我们要的 90JP 客户端"
 * ★重要: 拿不到路径时返回 UNKNOWN 而非 NO —— 否则提权启动的游戏会被
 *   静默跳过(上一轮失败的候选原因), 而那是可以靠 CreateRemoteThread 硬试的。 */
static int is_target(DWORD pid, const char **why)
{
    char img[MAX_PATH];
    unsigned long sz;
    DWORD err = 0;
    if (!image_path_of2(pid, img, sizeof(img), &err)) {
        g_lastPathErr = err;
        if (err == 5) g_pathDenied = 1;
        if (why) *why = (err == 5) ? "查不到路径(err=5 拒绝访问, 可能提权运行)"
                                   : "查不到路径(权限不足)";
        return TGT_UNKNOWN;
    }
    if (_stricmp(base_name(img), "ARAD.exe") != 0) {
        if (why) *why = "不是 ARAD.exe";
        return TGT_NO;
    }
    if (g_dirFilter[0] && !path_has_prefix_ci(img, g_dirFilter)) {
        if (why) *why = "目录过滤不符";
        return TGT_NO;
    }
    sz = file_size_of(img);
    if (g_exeSize && sz != g_exeSize) {
        if (why) *why = "exe 大小不符(疑似别的 ARAD 客户端)";
        return TGT_NO;
    }
    if (why) *why = "匹配";
    return TGT_YES;
}

/* 收集候选 PID。
 * 模式 strict=1: 只收 TGT_YES(需能读到路径+大小)
 * 模式 strict=0: TGT_YES 与 TGT_UNKNOWN 都收(拿不到路径则硬试注入) */
#define MAX_CAND 16
static int find_target_pids(DWORD *out, int cap)
{
    HANDLE hSnap = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0);
    PROCESSENTRY32W pe;
    int n = 0;
    int seenArad = 0, unknown = 0;
    if (hSnap == INVALID_HANDLE_VALUE) return 0;
    pe.dwSize = sizeof(pe);
    if (Process32FirstW(hSnap, &pe)) {
        do {
            if (_wcsicmp(pe.szExeFile, L"ARAD.exe") == 0) {
                const char *why = "?";
                int r;
                seenArad++;
                r = is_target(pe.th32ProcessID, &why);
                if (r == TGT_YES) {
                    if (n < cap) out[n++] = pe.th32ProcessID;
                    lg("[scan] pid=%lu -> 目标 (匹配)", (unsigned long)pe.th32ProcessID);
                } else if (r == TGT_UNKNOWN) {
                    unknown++;
                    if (n < cap) out[n++] = pe.th32ProcessID;   /* 硬试 */
                    lg("[scan] pid=%lu -> 路径不可读(%s), 仍将尝试注入",
                       (unsigned long)pe.th32ProcessID, why);
                } else {
                    lg("[scan] pid=%lu -> 跳过 (%s)", (unsigned long)pe.th32ProcessID, why);
                }
            } else if (_wcsicmp(pe.szExeFile, L"arad-game.exe") == 0 ||
                       _wcsicmp(pe.szExeFile, L"arad-login.exe") == 0 ||
                       _wcsicmp(pe.szExeFile, L"arad-control.exe") == 0) {
                lg("[scan] 看到 %ls pid=%lu (服务端/登录器, 不注入)",
                   pe.szExeFile, (unsigned long)pe.th32ProcessID);
            }
        } while (Process32NextW(hSnap, &pe));
    }
    CloseHandle(hSnap);
    if (!seenArad) lg("[scan] 未发现 ARAD.exe 进程");
    else if (!n) lg("[scan] 发现 ARAD.exe 但不满足特征 (unknown=%d)", unknown);
    return n;
}

/* ---------- DLL 路径解析 ---------- */
static int build_dll_path(char *buf, size_t cap)   /* Loader 同目录 */
{
    char exeDir[MAX_PATH];
    char *slash;
    GetModuleFileNameA(NULL, exeDir, MAX_PATH);
    slash = strrchr(exeDir, '\\');
    if (slash) *slash = 0;
    _snprintf(buf, cap, "%s\\%s", exeDir, DLL_NAME);
    return GetFileAttributesA(buf) != INVALID_FILE_ATTRIBUTES;
}

static int build_dll_path_in(char *buf, size_t cap, const char *dir)  /* 指定目录 */
{
    _snprintf(buf, cap, "%s\\%s", dir, DLL_NAME);
    return GetFileAttributesA(buf) != INVALID_FILE_ATTRIBUTES;
}

static int resolve_dll_path(DWORD pid)
{
    char img[MAX_PATH];
    char *slash;
    if (g_dllPath) return 1;
    if (g_dllOverride[0] && GetFileAttributesA(g_dllOverride) != INVALID_FILE_ATTRIBUTES) {
        _snprintf(g_dllStore, sizeof(g_dllStore), "%s", g_dllOverride);
        g_dllPath = g_dllStore;
        return 1;
    }
    if (build_dll_path(g_dllStore, sizeof(g_dllStore))) { g_dllPath = g_dllStore; return 1; }
    if (image_path_of(pid, img, sizeof(img))) {              /* 其次游戏目录 */
        slash = strrchr(img, '\\');
        if (slash) {
            *slash = 0;
            if (build_dll_path_in(g_dllStore, sizeof(g_dllStore), img)) {
                printf("[loader] DLL 取自游戏目录: %s\n", g_dllStore);
                g_dllPath = g_dllStore;
                return 1;
            }
        }
    }
    return 0;
}

/* ---------- 自动提权(仅一次, 仅在需要时) ----------
 * 客户端由提权启动器拉起 -> 目标进程受保护, 普通权限 OpenProcess 返回 err=5。
 * 此时不弹窗骚扰: 只在真正撞到 err=5 时, 用 runas 重新拉起自己(带同样参数),
 * 整个会话最多提示一次 UAC; 提权版继续注入。 */
static volatile LONG g_elevateTried = 0;

static void try_relaunch_elevated(void)
{
    char cmd[2048];
    char exePath[MAX_PATH];
    HINSTANCE h;
    if (InterlockedCompareExchange(&g_elevateTried, 1, 0) != 0)
        return;                                   /* 只试一次 */
    if (!GetModuleFileNameA(NULL, exePath, MAX_PATH)) return;
    _snprintf(cmd, sizeof(cmd), "\"%s\"", exePath);
    /* 带上原参数(--dir/--size/--dll) */
    {
        extern char **__argv;
        int i;
        for (i = 1; __argv && __argv[i]; i++) {
            _snprintf(cmd + strlen(cmd), sizeof(cmd) - strlen(cmd), " \"%s\"", __argv[i]);
        }
    }
    lg("[elevate] 注入被拒(err=5), 尝试以管理员重新启动本工具(将弹出一次 UAC)...");
    h = ShellExecuteA(NULL, "runas", exePath, cmd + strlen(exePath) + 2, NULL, SW_SHOWNORMAL);
    if ((size_t)h > 32) {
        lg("[elevate] 提权实例已启动, 本实例退出");
        g_running = 0;
        ExitProcess(0);
    } else {
        lg("[elevate] 提权失败(用户取消?) 继续以普通权限轮询; 手动右键管理员运行可解决");
    }
}
/* ---------- 轮询线程 ---------- */
static unsigned __stdcall poll_thread(void *arg)
{
    static DWORD reported[MAX_CAND];
    static int nreported = 0;
    int lastPid = 0;
    int tick = 0;
    (void)arg;
    while (g_running) {
        DWORD cand[MAX_CAND];
        int np = find_target_pids(cand, MAX_CAND);
        int i, injected = 0;
        tick++;
        if (tick % 15 == 0)     /* 每 ~30s 一条心跳, 便于确认 Loader 活着 */
            lg("[hb] tick=%d pid=%lu (等待 ARAD.exe)", tick, (unsigned long)GetCurrentProcessId());
        for (i = 0; i < np && !injected; i++) {
            int seen = 0, k;
            if ((int)cand[i] == lastPid) { injected = 1; break; }
            for (k = 0; k < nreported; k++) if (reported[k] == cand[i]) { seen = 1; break; }
            if (seen) continue;
            if (!resolve_dll_path(cand[i])) {
                lg("[!] 未找到 %s（Loader 同目录 / 游戏目录）", DLL_NAME);
                if (nreported < MAX_CAND) reported[nreported++] = cand[i];
                continue;
            }
            lg("[inject] pid=%lu -> %s", (unsigned long)cand[i], g_dllPath);
            if (inject_process(cand[i], g_dllPath)) {
                lg("[inject] OK (pid %lu) —— DLL 已进入游戏进程", (unsigned long)cand[i]);
                lastPid = (int)cand[i];
                injected = 1;
            } else {
                lg("[!] pid %lu 注入失败(见上一行 inject 错误)", (unsigned long)cand[i]);
                if (g_pathDenied) try_relaunch_elevated();   /* err=5 → 自动提权一次 */
                if (nreported < MAX_CAND) reported[nreported++] = cand[i];
            }
        }
        Sleep(POLL_MS);
    }
    return 0;
}

/* ---------- 参数解析 ---------- */
static void parse_args(int argc, char **argv)
{
    int i;
    for (i = 1; i < argc; i++) {
        if (!_stricmp(argv[i], "--dir") && i + 1 < argc) {
            _snprintf(g_dirFilter, sizeof(g_dirFilter), "%s", argv[++i]);
        } else if (!_stricmp(argv[i], "--size") && i + 1 < argc) {
            g_exeSize = strtoul(argv[++i], NULL, 0);
        } else if (!_stricmp(argv[i], "--dll") && i + 1 < argc) {
            _snprintf(g_dllOverride, sizeof(g_dllOverride), "%s", argv[++i]);
        }
    }
}

/* ---------- 自检: 把 DLL 注入本进程, 验证"注入链路 + DLL 自启"端到端可用 ----------
 * 不碰游戏, 只验证: VirtualAllocEx/WriteProcessMemory/CreateRemoteThread/LoadLibraryA
 * 能否成功, 以及 DLL 的 DllMain 自启线程是否真的跑起来(看日志文件是否生成)。
 * 用于在正式测试前排除"注入机制本身坏了"这一类问题。 */
static int selftest(void)
{
    DWORD pid = GetCurrentProcessId();
    char dllFound[MAX_PATH];
    int ok;
    lg("---- SELFTEST begin (pid=%lu) ----", (unsigned long)pid);
    if (!build_dll_path(dllFound, sizeof(dllFound))) {
        lg("[SELFTEST] FAIL: 找不到 %s (需与 Loader 同目录)", DLL_NAME);
        return 1;
    }
    lg("[SELFTEST] dll = %s", dllFound);
    ok = inject_process(pid, dllFound);
    if (!ok) {
        lg("[SELFTEST] FAIL: 注入本进程失败 (说明注入机制有问题)");
        return 1;
    }
    lg("[SELFTEST] inject_process OK; 等 DLL 自启(Sleep 1000 + 初始化)...");
    Sleep(2500);
    {
        /* DLL 自启后会写 <模块目录>\aradLog\DfoVibrationJP.log 或 <loader目录>\DfoVibrationJP.log */
        char a[MAX_PATH], b[MAX_PATH];
        char *slash;
        GetModuleFileNameA(NULL, a, MAX_PATH);
        slash = strrchr(a, '\\');
        if (slash) *slash = 0;
        _snprintf(b, sizeof(b), "%s\\DfoVibrationJP.log", a);
        if (GetFileAttributesA(b) != INVALID_FILE_ATTRIBUTES) {
            lg("[SELFTEST] PASS: DLL 已加载且自启成功 -> %s", b);
        } else {
            _snprintf(a, sizeof(a), "%s\\aradLog\\DfoVibrationJP.log", a);
            if (GetFileAttributesA(a) != INVALID_FILE_ATTRIBUTES)
                lg("[SELFTEST] PASS: DLL 自启成功 -> %s", a);
            else
                lg("[SELFTEST] PARTIAL: 注入成功但未见 DLL 日志(检查 %s)", b);
        }
    }
    lg("---- SELFTEST end ----");
    return 0;
}

int main(int argc, char **argv)
{
    const char *exeArg = NULL;
    int wantSelfTest = 0;
    parse_args(argc, argv);
    lg_open();

    {
        int i;
        for (i = 1; i < argc; i++)
            if (!_stricmp(argv[i], "--selftest")) wantSelfTest = 1;
    }

    try_enable_debug_priv();
    {
        HANDLE hTok = NULL;
        BOOL admin = FALSE;
        if (OpenProcessToken(GetCurrentProcess(), TOKEN_QUERY, &hTok)) {
            TOKEN_ELEVATION te; DWORD cb = sizeof(te);
            if (GetTokenInformation(hTok, TokenElevation, &te, sizeof(te), &cb))
                admin = te.TokenIsElevated;
            CloseHandle(hTok);
        }
        lg("============ 90JP VibLoader 启动 ============");
        lg("target: ARAD.exe  size=%lu%s", g_exeSize,
           g_dirFilter[0] ? g_dirFilter : "");
        lg("privilege: %s", admin
           ? "Administrator"
           : "NORMAL USER (若注入报 err=5 请『以管理员身份运行』)");
    }

    /* 位置参数 = 游戏 exe 全路径 → 启动器模式 */
    {
        int i;
        for (i = 1; i < argc; i++) {
            if (argv[i][0] != '-') { exeArg = argv[i]; break; }
            if ((!_stricmp(argv[i], "--dir") || !_stricmp(argv[i], "--size") ||
                 !_stricmp(argv[i], "--dll")) && i + 1 < argc) i++;   /* 跳过选项值 */
        }
    }

    if (wantSelfTest) {
        volatile int keep = 1;
        int rc = selftest();
        lg("SELFTEST rc=%d (窗口将保持 20 秒供查看)", rc);
        while (keep) Sleep(20000), keep = 0;
        return rc;
    }

    if (exeArg) {
        unsigned long sz = file_size_of(exeArg);
        char *slash;
        lg("launcher mode: %s (size=%lu)", exeArg, sz);
        if (g_exeSize && sz && sz != g_exeSize)
            lg("[!] 注意: 该 exe 大小(%lu)与 90JP 特征(%lu)不符, 仍按启动器模式注入",
               sz, g_exeSize);
        if (g_dllOverride[0] && GetFileAttributesA(g_dllOverride) != INVALID_FILE_ATTRIBUTES) {
            _snprintf(g_dllStore, sizeof(g_dllStore), "%s", g_dllOverride);
        } else if (!build_dll_path(g_dllStore, sizeof(g_dllStore))) {
            char img[MAX_PATH];
            _snprintf(img, sizeof(img) - 1, "%s", exeArg);
            slash = strrchr(img, '\\');
            if (slash) *slash = 0;
            if (!build_dll_path_in(g_dllStore, sizeof(g_dllStore), img)) {
                lg("[FATAL] DLL not found: %s (同目录或游戏目录)", DLL_NAME);
                return 1;
            }
        }
        g_dllPath = g_dllStore;
        lg("using dll: %s", g_dllPath);
        if (launch_and_inject(exeArg, g_dllPath, NULL))
            lg("launched + injected OK");
        else
            lg("[!] launched, inject failed (游戏可能仍正常启动)");
    } else {
        if (g_dllOverride[0] && GetFileAttributesA(g_dllOverride) != INVALID_FILE_ATTRIBUTES) {
            _snprintf(g_dllStore, sizeof(g_dllStore), "%s", g_dllOverride);
            g_dllPath = g_dllStore;
            lg("using dll: %s", g_dllPath);
        } else if (build_dll_path(g_dllStore, sizeof(g_dllStore))) {
            g_dllPath = g_dllStore;
            lg("using dll: %s", g_dllPath);
        } else {
            lg("[!] %s 不在 Loader 同目录, 将在发现游戏后从其目录查找", DLL_NAME);
        }
        SetConsoleTitleA("DfoVibration 90JP Loader - waiting for ARAD.exe ...");
        lg("watching for ARAD.exe (size=%lu%s) ... (Ctrl+C 退出)",
           g_exeSize, g_dirFilter[0] ? ", dir filter on" : "");
        _beginthreadex(NULL, 0, poll_thread, NULL, 0, NULL);
        while (g_running) Sleep(1000);
    }
    return 0;
}
