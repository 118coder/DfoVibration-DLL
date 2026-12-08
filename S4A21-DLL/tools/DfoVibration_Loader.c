/* ============================================================
 * DfoVibration_Loader.exe —— 直连注入器（绕过宿主 auto_inject）
 * ------------------------------------------------------------
 * 为什么需要它:
 *   宿主 find_pid_by_name() 只取第一个同名 DNF.exe；机器上若残留一个
 *   0 线程/无镜像路径的僵尸 DNF.exe，真游戏永远轮不到 -> 静默不注入。
 *   本 Loader 自己遍历【所有】同名进程，跳过取不到镜像路径的，
 *   再对活的那个做 64->32 跨位 LoadLibraryW 注入。
 *
 * 手法与宿主一致:
 *   OpenProcess -> EnumProcessModulesEx(LIST_MODULES_32BIT) 取目标 kernel32
 *   -> 解析远程导出表拿 LoadLibraryW -> VirtualAllocEx 写 UTF-16 路径
 *   -> CreateRemoteThread -> 等线程 -> 取退出码(HMODULE)
 *
 * 用法:
 *   DfoVibration_Loader.exe                 (同目录找 DfoVibration.dll，等 DNF.exe)
 *   DfoVibration_Loader.exe --pid 1234
 *   DfoVibration_Loader.exe --name DNF.exe --dll "D:\x\DfoVibration.dll"
 *   DfoVibration_Loader.exe --wait 120      (等游戏启动，秒)
 *   DfoVibration_Loader.exe --launch "E:\Game\S4A21_CN\DNF.exe"
 *   DfoVibration_Loader.exe --events 5      (注入后观察共享内存 5 秒)
 * ============================================================ */
#include <windows.h>
#include <psapi.h>
#include <tlhelp32.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdarg.h>
#include <time.h>
#include <wchar.h>

#define MAX_PIDS 64u

static FILE *g_logf = NULL;

static void logf_(const char *fmt, ...)
{
    char body[1024];
    va_list ap;
    time_t t;

    va_start(ap, fmt);
    vsnprintf(body, sizeof(body), fmt, ap);
    va_end(ap);

    printf("%s\n", body);
    fflush(stdout);

    if (g_logf) {
        t = time(NULL);
        fprintf(g_logf, "[%ld] %s\n", (long)t, body);
        fflush(g_logf);
    }
}

static void log_open(void)
{
    wchar_t path[MAX_PATH];
    wchar_t *p;

    if (!GetModuleFileNameW(NULL, path, MAX_PATH)) return;
    p = path + lstrlenW(path);
    while (p > path && *p != L'\\') p--;
    if (p > path) *p = 0;
    lstrcatW(path, L"\\DfoVibration_Loader.log");

    /* 二进制追加: mingw/UCRT 的 "a, ccs=UTF-8" 偶发只写 BOM 不落正文, 这里自己写 BOM */
    g_logf = _wfopen(path, L"ab");
    if (g_logf && ftell(g_logf) == 0) {
        fwrite("\xEF\xBB\xBF", 1, 3, g_logf);
        fflush(g_logf);
    }
}

/* ---------------- 进程枚举 ---------------- */

typedef struct { DWORD pid; wchar_t path[MAX_PATH]; } Target;

static int get_image_path(DWORD pid, wchar_t *out, DWORD cap)
{
    HANDLE h;
    DWORD size = cap;
    BOOL ok;

    h = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, FALSE, pid);
    if (!h) return 0;
    ok = QueryFullProcessImageNameW(h, 0, out, &size);
    CloseHandle(h);
    if (!ok || !size) return 0;
    out[size] = 0;
    return 1;
}

static DWORD g_last_skip_pid = 0;
static DWORD g_last_skip_log = 0;

/* 收集【所有】同名且有有效镜像路径的进程; 僵尸(无路径) 直接跳过 */
static int find_targets(const char *name, Target *out, int cap)
{
    HANDLE snap;
    PROCESSENTRY32W pe;
    wchar_t wname[64];
    int n = 0;

    MultiByteToWideChar(CP_ACP, 0, name, -1, wname, 64);
    snap = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0);
    if (snap == INVALID_HANDLE_VALUE) return 0;

    pe.dwSize = sizeof(pe);
    if (Process32FirstW(snap, &pe)) {
        do {
            wchar_t path[MAX_PATH];
            if (_wcsicmp(pe.szExeFile, wname) != 0) continue;
            if (!get_image_path(pe.th32ProcessID, path, MAX_PATH)) {
                DWORD now = GetTickCount();
                g_last_skip_pid = pe.th32ProcessID;
                if (g_last_skip_log == 0 || now - g_last_skip_log >= 5000) {
                    logf_("跳过无镜像路径的同名进程 pid=%lu (僵尸/已退出), 继续找活的",
                          (unsigned long)pe.th32ProcessID);
                    g_last_skip_log = now;
                }
                continue;
            }
            if (n < cap) {
                out[n].pid = pe.th32ProcessID;
                lstrcpynW(out[n].path, path, MAX_PATH);
                n++;
            }
        } while (Process32NextW(snap, &pe));
    }
    CloseHandle(snap);
    return n;
}

static void dir_of(const wchar_t *path, wchar_t *out, DWORD cap)
{
    const wchar_t *p = path + lstrlenW(path);
    DWORD n;
    while (p > path && *p != L'\\') p--;
    n = (DWORD)(p - path);
    if (n >= cap) n = cap - 1;
    memcpy(out, path, n * sizeof(wchar_t));
    out[n] = 0;
}

/* 优先选"镜像目录 == DLL 目录"的那个, 否则第一个活的 */
static int pick_target(Target *t, int n, const wchar_t *dllPath)
{
    wchar_t dllDir[MAX_PATH], exeDir[MAX_PATH];
    int i;

    if (n <= 0) return -1;
    dir_of(dllPath, dllDir, MAX_PATH);
    for (i = 0; i < n; i++) {
        dir_of(t[i].path, exeDir, MAX_PATH);
        if (_wcsicmp(exeDir, dllDir) == 0) return i;
    }
    return 0;
}

/* ---------------- 注入 ---------------- */

static int read_remote(HANDLE h, DWORD addr, void *buf, DWORD n)
{
    SIZE_T got = 0;
    return ReadProcessMemory(h, (LPCVOID)(ULONG_PTR)addr, buf, n, &got) && got == n;
}

static DWORD find_export32(HANDLE h, DWORD base, const char *name)
{
    IMAGE_DOS_HEADER dos;
    IMAGE_NT_HEADERS32 nt;
    IMAGE_EXPORT_DIRECTORY exp;
    DWORD i;

    if (!read_remote(h, base, &dos, sizeof(dos)) || dos.e_magic != IMAGE_DOS_SIGNATURE)
        return 0;
    if (!read_remote(h, base + dos.e_lfanew, &nt, sizeof(nt)) ||
        nt.Signature != IMAGE_NT_SIGNATURE)
        return 0;
    if (!nt.OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_EXPORT].VirtualAddress)
        return 0;

    if (!read_remote(h, base + nt.OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_EXPORT].VirtualAddress,
                     &exp, sizeof(exp)))
        return 0;

    for (i = 0; i < exp.NumberOfNames; i++) {
        DWORD name_rva = 0, func_rva = 0;
        WORD ord = 0;
        char nm[64];

        if (!read_remote(h, base + exp.AddressOfNames + i * 4, &name_rva, 4)) return 0;
        if (!name_rva || !read_remote(h, base + name_rva, nm, sizeof(nm) - 1)) continue;
        nm[sizeof(nm) - 1] = 0;
        if (lstrcmpA(nm, name) != 0) continue;
        if (!read_remote(h, base + exp.AddressOfNameOrdinals + i * 2, &ord, 2)) return 0;
        if (!read_remote(h, base + exp.AddressOfFunctions + ord * 4, &func_rva, 4)) return 0;
        return base + func_rva;
    }
    return 0;
}

static int inject_dll(DWORD pid, const wchar_t *dllPath)
{
    HANDLE hp = NULL, ht = NULL;
    HMODULE mods[1024];
    DWORD need = 0, n, i, k32 = 0, loadlib;
    DWORD pathBytes, written = 0, exitCode = 0;
    void *remote;
    BOOL wow = FALSE;
    int ok = 0;

    hp = OpenProcess(PROCESS_ALL_ACCESS, FALSE, pid);
    if (!hp) { logf_("  OpenProcess 失败: %lu (试过管理员权限?)", GetLastError()); return 0; }

    if (!IsWow64Process(hp, &wow) || !wow) {
        logf_("  目标不是 32 位进程(WOW64=%d) —— 本 Loader 只注 32 位客户端", (int)wow);
        CloseHandle(hp);
        return 0;
    }

    if (!EnumProcessModulesEx(hp, mods, sizeof(mods), &need, LIST_MODULES_32BIT)) {
        logf_("  EnumProcessModulesEx 失败: %lu", GetLastError());
        CloseHandle(hp);
        return 0;
    }
    n = need / sizeof(HMODULE);
    for (i = 0; i < n && i < 1024; i++) {
        wchar_t base[MAX_PATH];
        if (!GetModuleBaseNameW(hp, mods[i], base, MAX_PATH)) continue;
        if (_wcsicmp(base, L"kernel32.dll") == 0) { k32 = (DWORD)(ULONG_PTR)mods[i]; break; }
    }
    if (!k32) { logf_("  目标里找不到 kernel32 (模块数=%lu)", n); CloseHandle(hp); return 0; }

    loadlib = find_export32(hp, k32, "LoadLibraryW");
    if (!loadlib) { logf_("  解析 LoadLibraryW 失败"); CloseHandle(hp); return 0; }

    pathBytes = (DWORD)((wcslen(dllPath) + 1) * sizeof(wchar_t));
    remote = VirtualAllocEx(hp, NULL, pathBytes, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
    if (!remote) { logf_("  VirtualAllocEx 失败: %lu", GetLastError()); CloseHandle(hp); return 0; }

    if (!WriteProcessMemory(hp, remote, dllPath, pathBytes, (SIZE_T *)&written) ||
        written != pathBytes) {
        logf_("  WriteProcessMemory 失败: %lu", GetLastError());
        VirtualFreeEx(hp, remote, 0, MEM_RELEASE);
        CloseHandle(hp);
        return 0;
    }

    ht = CreateRemoteThread(hp, NULL, 0, (LPTHREAD_START_ROUTINE)(ULONG_PTR)loadlib,
                            remote, 0, NULL);
    if (!ht) {
        logf_("  CreateRemoteThread 失败: %lu", GetLastError());
        VirtualFreeEx(hp, remote, 0, MEM_RELEASE);
        CloseHandle(hp);
        return 0;
    }

    logf_("  kernel32=%08lX LoadLibraryW=%08lX buf=%p 等待远程线程...",
          (unsigned long)k32, (unsigned long)loadlib, remote);
    WaitForSingleObject(ht, 20000);
    GetExitCodeThread(ht, &exitCode);
    if (exitCode) {
        logf_("  注入成功: HMODULE=%08lX", (unsigned long)exitCode);
        ok = 1;
    } else {
        logf_("  注入失败: LoadLibraryW 返回 0 (路径错/位数不符/被拦截)");
    }

    CloseHandle(ht);
    VirtualFreeEx(hp, remote, 0, MEM_RELEASE);
    CloseHandle(hp);
    return ok;
}

/* ---------------- 共享内存观察 ---------------- */

#pragma pack(push,1)
typedef struct { volatile DWORD head, tail, capacity; BYTE data[256*1024]; } Ring;
typedef struct { DWORD magic, version, gamePid, flags; volatile DWORD seq, lastTick;
                 DWORD api[7]; Ring ring; } Shm;
#pragma pack(pop)

static void watch_shm(int seconds)
{
    HANDLE map;
    Shm *shm;
    DWORD t0, lastSeq;
    int moved = 0;

    map = OpenFileMappingA(FILE_MAP_READ, FALSE, "Local\\DfoVibrationShm");
    if (!map) {
        logf_("  [shm] 打不开 —— DLL 可能还没初始化完；稍后看游戏目录日志");
        return;
    }
    shm = (Shm *)MapViewOfFile(map, FILE_MAP_READ, 0, 0, sizeof(Shm));
    if (!shm) { logf_("  [shm] 映射失败"); CloseHandle(map); return; }

    logf_("  [shm] magic=%08lX flags=%lu seq=%lu ring=%lu",
          (unsigned long)shm->magic, (unsigned long)shm->flags,
          (unsigned long)shm->seq, (unsigned long)shm->ring.capacity);
    lastSeq = shm->seq;
    t0 = GetTickCount();
    while (seconds > 0 && GetTickCount() - t0 < (DWORD)seconds * 1000u) {
        Sleep(500);
        if (shm->seq != lastSeq) {
            logf_("  [shm] 事件在流动: seq %lu -> %lu", (unsigned long)lastSeq,
                  (unsigned long)shm->seq);
            lastSeq = shm->seq;
            moved = 1;
        }
    }
    if (!moved && seconds > 0)
        logf_("  [shm] 观察期内 seq 未变化 (EmitEvents=0 或还没触发事件属正常)");

    UnmapViewOfFile(shm);
    CloseHandle(map);
}

/* ---------------- main ---------------- */

int main(int argc, char **argv)
{
    const char *name = "DNF.exe";
    const char *dllArg = NULL;
    const char *launch = NULL;
    long pidArg = 0;
    int waitSec = 60, watchSec = 0, i;
    wchar_t dllPath[MAX_PATH];
    Target targets[MAX_PIDS];
    int n = 0, pick = -1;
    DWORD t0;

    SetConsoleOutputCP(CP_UTF8);
    SetConsoleCP(CP_UTF8);
    log_open();
    logf_("=== DfoVibration_Loader ===  pid=%lu", (unsigned long)GetCurrentProcessId());

    for (i = 1; i < argc; i++) {
        if (!strcmp(argv[i], "--pid") && i + 1 < argc) pidArg = strtol(argv[++i], NULL, 0);
        else if (!strcmp(argv[i], "--name") && i + 1 < argc) name = argv[++i];
        else if (!strcmp(argv[i], "--dll") && i + 1 < argc) dllArg = argv[++i];
        else if (!strcmp(argv[i], "--wait") && i + 1 < argc) waitSec = atoi(argv[++i]);
        else if (!strcmp(argv[i], "--launch") && i + 1 < argc) launch = argv[++i];
        else if (!strcmp(argv[i], "--events") && i + 1 < argc) watchSec = atoi(argv[++i]);
        else logf_("忽略未知参数: %s", argv[i]);
    }

    /* DLL 路径: 参数 > 同目录 DfoVibration.dll > 同目录 DfoVibrationS4A21.dll */
    if (dllArg) {
        MultiByteToWideChar(CP_ACP, 0, dllArg, -1, dllPath, MAX_PATH);
    } else {
        wchar_t self[MAX_PATH];
        wchar_t *p;
        GetModuleFileNameW(NULL, self, MAX_PATH);
        p = self + lstrlenW(self);
        while (p > self && *p != L'\\') p--;
        if (p > self) *p = 0;
        lstrcpynW(dllPath, self, MAX_PATH);
        lstrcatW(dllPath, L"\\DfoVibration.dll");
        if (GetFileAttributesW(dllPath) == INVALID_FILE_ATTRIBUTES) {
            lstrcpynW(dllPath, self, MAX_PATH);
            lstrcatW(dllPath, L"\\DfoVibrationS4A21.dll");
        }
    }
    if (GetFileAttributesW(dllPath) == INVALID_FILE_ATTRIBUTES) {
        logf_("找不到 DLL: %ls", dllPath);
        logf_("把 DfoVibration.dll 放在 Loader 同目录, 或用 --dll 指定");
        if (argc == 1) { printf("按回车退出..."); getchar(); }
        return 1;
    }
    logf_("DLL: %ls", dllPath);

    if (launch) {
        wchar_t wl[MAX_PATH];
        STARTUPINFOW si;
        PROCESS_INFORMATION pi;
        MultiByteToWideChar(CP_ACP, 0, launch, -1, wl, MAX_PATH);
        memset(&si, 0, sizeof(si)); si.cb = sizeof(si);
        memset(&pi, 0, sizeof(pi));
        if (CreateProcessW(wl, NULL, NULL, NULL, FALSE, 0, NULL, NULL, &si, &pi)) {
            logf_("已启动: %ls (pid=%lu)", wl, (unsigned long)pi.dwProcessId);
            CloseHandle(pi.hThread);
            CloseHandle(pi.hProcess);
        } else {
            logf_("启动失败 %ls: %lu", wl, GetLastError());
        }
    }

    if (pidArg > 0) {
        wchar_t p[MAX_PATH];
        if (!get_image_path((DWORD)pidArg, p, MAX_PATH)) {
            logf_("pid=%ld 无效/无镜像路径", pidArg);
            return 1;
        }
        targets[0].pid = (DWORD)pidArg;
        lstrcpynW(targets[0].path, p, MAX_PATH);
        n = 1;
        pick = 0;
    } else {
        t0 = GetTickCount();
        for (;;) {
            DWORD el = GetTickCount() - t0;
            n = find_targets(name, targets, MAX_PIDS);
            if (n > 0) break;
            if ((int)(el / 1000) >= waitSec) break;
            if (el % 5000 < 500)
                logf_("等待 %s ... (%lu 秒)", name, (unsigned long)(el / 1000));
            Sleep(500);
        }
        if (n <= 0) {
            logf_("等了 %d 秒也没找到活着的 %s", waitSec, name);
            if (argc == 1) { printf("按回车退出..."); getchar(); }
            return 1;
        }
        pick = pick_target(targets, n, dllPath);
    }

    logf_("候选 %d 个, 选中 pid=%lu  %ls", n, (unsigned long)targets[pick].pid, targets[pick].path);
    for (i = 0; i < n; i++)
        logf_("  候选[%d] pid=%lu %ls", i, (unsigned long)targets[i].pid, targets[i].path);

    if (!inject_dll(targets[pick].pid, dllPath)) {
        logf_("注入失败。排查: 1) 客户端是否 32 位 2) 是否管理员/反作弊拦截 3) DLL 是否被占用");
        if (argc == 1) { printf("按回车退出..."); getchar(); }
        return 1;
    }

    logf_("注入完成, 等 2 秒让 DLL 初始化...");
    Sleep(2000);
    watch_shm(watchSec);

    logf_("完成。游戏目录应出现 DfoVibration.log; 宿主能收到事件即可出震动。");
    if (argc == 1) { printf("按回车退出..."); getchar(); }
    return 0;
}
