/* ============================================================
 * injector64.c —— 64 位宿主 -> 32 位目标 的跨位注入器
 * ------------------------------------------------------------
 * 与 DfoVibration 宿主 auto_inject 同一套手法:
 *   OpenProcess -> EnumProcessModulesEx(LIST_MODULES_32BIT) 取目标 kernel32
 *   -> 解析远程导出表拿 LoadLibraryW 地址 -> VirtualAllocEx 写 UTF-16 路径
 *   -> CreateRemoteThread(LoadLibraryW) -> 等线程 -> 取退出码(HMODULE)
 *
 * 用法: injector64 <pid> <dll-path>
 * ============================================================ */
#include <windows.h>
#include <psapi.h>
#include <stdio.h>
#include <stdlib.h>
#include <wchar.h>

static int read_remote(HANDLE h, DWORD addr, void *buf, DWORD n)
{
    SIZE_T got = 0;
    return ReadProcessMemory(h, (LPCVOID)(ULONG_PTR)addr, buf, n, &got) && got == n;
}

static DWORD find_export(HANDLE h, DWORD base, const char *name)
{
    IMAGE_DOS_HEADER dos;
    IMAGE_NT_HEADERS32 nt;
    IMAGE_EXPORT_DIRECTORY exp;
    DWORD names_rva, funcs_rva, ords_rva;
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
    names_rva = exp.AddressOfNames;
    funcs_rva = exp.AddressOfFunctions;
    ords_rva  = exp.AddressOfNameOrdinals;

    for (i = 0; i < exp.NumberOfNames; i++) {
        DWORD name_rva = 0, func_rva = 0;
        WORD ord = 0;
        char nm[64];

        if (!read_remote(h, base + names_rva + i * 4, &name_rva, 4)) return 0;
        if (!name_rva || !read_remote(h, base + name_rva, nm, sizeof(nm) - 1)) continue;
        nm[sizeof(nm) - 1] = 0;
        if (lstrcmpA(nm, name) != 0) continue;
        if (!read_remote(h, base + ords_rva + i * 2, &ord, 2)) return 0;
        if (!read_remote(h, base + funcs_rva + ord * 4, &func_rva, 4)) return 0;
        return base + func_rva;
    }
    return 0;
}

int main(int argc, char **argv)
{
    DWORD pid, err;
    HANDLE hp, ht;
    HMODULE mods[1024];
    DWORD need = 0, n, i, k32 = 0;
    DWORD loadlib = 0;
    wchar_t wpath[MAX_PATH];
    DWORD pathBytes;
    void *remote;
    DWORD written = 0;
    DWORD exitCode = 0;

    if (argc < 3) { printf("usage: injector64 <pid> <dll-path>\n"); return 2; }
    pid = (DWORD)strtoul(argv[1], NULL, 0);

    hp = OpenProcess(PROCESS_ALL_ACCESS, FALSE, pid);
    if (!hp) { printf("OpenProcess FAIL %lu\n", GetLastError()); return 1; }
    printf("target pid=%lu handle=%p\n", pid, (void *)hp);

    if (!EnumProcessModulesEx(hp, mods, sizeof(mods), &need, LIST_MODULES_32BIT)) {
        printf("EnumProcessModulesEx FAIL %lu\n", GetLastError());
        CloseHandle(hp);
        return 1;
    }
    n = need / sizeof(HMODULE);
    for (i = 0; i < n && i < 1024; i++) {
        wchar_t base[MAX_PATH];
        if (!GetModuleBaseNameW(hp, mods[i], base, MAX_PATH)) continue;
        if (_wcsicmp(base, L"kernel32.dll") == 0) {
            k32 = (DWORD)(ULONG_PTR)mods[i];
            break;
        }
    }
    if (!k32) { printf("kernel32 not found in target (modules=%lu)\n", n); CloseHandle(hp); return 1; }
    printf("target kernel32=%08lX\n", (unsigned long)k32);

    loadlib = find_export(hp, k32, "LoadLibraryW");
    if (!loadlib) { printf("LoadLibraryW export not found\n"); CloseHandle(hp); return 1; }
    printf("remote LoadLibraryW=%08lX\n", (unsigned long)loadlib);

    if (!MultiByteToWideChar(CP_ACP, 0, argv[2], -1, wpath, MAX_PATH)) {
        printf("path convert FAIL\n"); CloseHandle(hp); return 1;
    }
    pathBytes = (DWORD)((wcslen(wpath) + 1) * sizeof(wchar_t));

    remote = VirtualAllocEx(hp, NULL, pathBytes, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
    if (!remote) { printf("VirtualAllocEx FAIL %lu\n", GetLastError()); CloseHandle(hp); return 1; }
    printf("remote path buf=%p\n", remote);

    if (!WriteProcessMemory(hp, remote, wpath, pathBytes, (SIZE_T *)&written) ||
        written != pathBytes) {
        printf("WriteProcessMemory FAIL %lu\n", GetLastError());
        VirtualFreeEx(hp, remote, 0, MEM_RELEASE);
        CloseHandle(hp);
        return 1;
    }

    ht = CreateRemoteThread(hp, NULL, 0, (LPTHREAD_START_ROUTINE)(ULONG_PTR)loadlib,
                            remote, 0, NULL);
    if (!ht) {
        printf("CreateRemoteThread FAIL %lu\n", GetLastError());
        VirtualFreeEx(hp, remote, 0, MEM_RELEASE);
        CloseHandle(hp);
        return 1;
    }
    printf("remote thread=%p, waiting...\n", (void *)ht);
    WaitForSingleObject(ht, 15000);
    GetExitCodeThread(ht, &exitCode);
    err = GetLastError();

    printf("remote LoadLibraryW exit=%08lX (%s) lastError=%lu\n",
           (unsigned long)exitCode, exitCode ? "OK" : "FAILED", (unsigned long)err);

    CloseHandle(ht);
    VirtualFreeEx(hp, remote, 0, MEM_RELEASE);
    CloseHandle(hp);
    return exitCode ? 0 : 1;
}
