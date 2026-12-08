/* vib_scoreprobe.c —— 评分链路实测工具 (64 位宿主, 目标 32 位 DNF.exe)
 *
 * 用途: 不进游戏也能确认 90JP 那套"评分对象 + 取伤害 + 取等级"在 S4A21 上是否成立。
 * 做法: 读 *0x03A5AD44 拿评分对象; 若非空, 在目标进程里注入 36 字节桩:
 *         ecx=obj; call rank_dmg   -> dmg 存回结果区
 *         push dmg; ecx=obj; call rank_level -> lvl 存回结果区; ret
 *       再把 [obj+0xBE8](目标总伤害) 读回来一起打印。
 *
 * 编译: x86_64-w64-mingw32-gcc -O2 -o vib_scoreprobe.exe tools/vib_scoreprobe.c
 * 用法: vib_scoreprobe.exe            自动找活着的 DNF.exe
 *       vib_scoreprobe.exe --pid 1234
 */
#include <windows.h>
#include <tlhelp32.h>
#include <stdio.h>
#include <string.h>

#define G_SCORE_OBJ   0x03A5AD44u
#define FN_RANK_DMG   0x01941A90u
#define FN_RANK_LEVEL 0x0193F010u
#define OFF_TOTAL     0x0BE8u

static int get_image_path(DWORD pid, wchar_t *out, DWORD cap)
{
    HANDLE h = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, FALSE, pid);
    DWORD n = cap;
    if (!h) return 0;
    if (!QueryFullProcessImageNameW(h, 0, out, &n)) { CloseHandle(h); return 0; }
    CloseHandle(h);
    return n > 0;
}

static DWORD find_dnf(void)
{
    HANDLE snap = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0);
    PROCESSENTRY32W pe;
    DWORD found = 0;
    wchar_t path[MAX_PATH];

    if (snap == INVALID_HANDLE_VALUE) return 0;
    pe.dwSize = sizeof(pe);
    if (Process32FirstW(snap, &pe)) {
        do {
            if (_wcsicmp(pe.szExeFile, L"DNF.exe") != 0) continue;
            if (!get_image_path(pe.th32ProcessID, path, MAX_PATH)) {
                printf("  跳过无镜像路径的同名进程 pid=%lu (僵尸)\n",
                       (unsigned long)pe.th32ProcessID);
                continue;
            }
            printf("  候选 pid=%lu  %ls\n", (unsigned long)pe.th32ProcessID, path);
            found = pe.th32ProcessID;
        } while (Process32NextW(snap, &pe));
    }
    CloseHandle(snap);
    return found;
}

int main(int argc, char **argv)
{
    DWORD pid = 0;
    HANDLE hp;
    DWORD obj = 0, total = 0, res[2] = {0, 0};
    SIZE_T got;
    void *remote_buf = NULL, *remote_code = NULL, *resbuf = NULL;
    BYTE code[40];
    DWORD n = 0;
    HANDLE th;
    DWORD lvl = 0;

    SetConsoleOutputCP(CP_UTF8);
    for (int i = 1; i < argc; i++)
        if (!strcmp(argv[i], "--pid") && i + 1 < argc) pid = (DWORD)strtoul(argv[i + 1], NULL, 10);

    if (!pid) {
        printf("查找 DNF.exe ...\n");
        pid = find_dnf();
    }
    if (!pid) { printf("没找到活着的 DNF.exe\n"); return 1; }
    printf("目标 pid=%lu\n", (unsigned long)pid);

    hp = OpenProcess(PROCESS_ALL_ACCESS, FALSE, pid);
    if (!hp) { printf("OpenProcess 失败: %lu (游戏以管理员启动时本工具也要管理员)\n", GetLastError()); return 1; }

    if (!ReadProcessMemory(hp, (void *)(ULONG_PTR)G_SCORE_OBJ, &obj, 4, &got) || got != 4) {
        printf("读评分对象全局失败: %lu\n", GetLastError());
        return 1;
    }
    printf("评分对象 *%08X = %08X\n", G_SCORE_OBJ, obj);
    if (!obj) {
        printf("=> 对象为空: 当前不在副本/未创建评分对象, 进图后再跑\n");
        return 2;
    }
    ReadProcessMemory(hp, (void *)(ULONG_PTR)(obj + OFF_TOTAL), &total, 4, &got);
    printf("目标总伤害 [obj+%X] = %lu\n", OFF_TOTAL, (unsigned long)total);

    resbuf = VirtualAllocEx(hp, NULL, 0x1000, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
    remote_code = VirtualAllocEx(hp, NULL, 0x1000, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
    if (!resbuf || !remote_code) { printf("VirtualAllocEx 失败\n"); return 1; }

    /* 36 字节桩 */
    code[n++] = 0xB9; memcpy(code + n, &obj, 4);            n += 4;  /* mov ecx, obj */
    code[n++] = 0xB8; { DWORD f = FN_RANK_DMG; memcpy(code + n, &f, 4); } n += 4; /* mov eax, fn */
    code[n++] = 0xFF; code[n++] = 0xD0;                              /* call eax */
    code[n++] = 0xA3; { DWORD r = (DWORD)(ULONG_PTR)resbuf; memcpy(code + n, &r, 4); } n += 4; /* mov [res], eax */
    code[n++] = 0x50;                                                /* push eax (dmg) */
    code[n++] = 0xB9; memcpy(code + n, &obj, 4);            n += 4;  /* mov ecx, obj */
    code[n++] = 0xB8; { DWORD f = FN_RANK_LEVEL; memcpy(code + n, &f, 4); } n += 4;
    code[n++] = 0xFF; code[n++] = 0xD0;                              /* call eax (ret 4) */
    code[n++] = 0xA3; { DWORD r = (DWORD)(ULONG_PTR)resbuf + 4; memcpy(code + n, &r, 4); } n += 4;
    code[n++] = 0xC3;                                                /* ret */

    if (!WriteProcessMemory(hp, remote_code, code, n, &got) || got != n) {
        printf("写桩失败: %lu\n", GetLastError()); return 1;
    }
    printf("桩 %lu 字节 @%p, 结果区 @%p\n", (unsigned long)n, remote_code, resbuf);

    th = CreateRemoteThread(hp, NULL, 0, (LPTHREAD_START_ROUTINE)remote_code, NULL, 0, NULL);
    if (!th) { printf("CreateRemoteThread 失败: %lu\n", GetLastError()); return 1; }
    WaitForSingleObject(th, 5000);
    GetExitCodeThread(th, &lvl);
    CloseHandle(th);

    ReadProcessMemory(hp, resbuf, res, 8, &got);
    printf("\n结果: 伤害=%lu  等级=%lu  (线程退出码=%lu)\n",
           (unsigned long)res[0], (unsigned long)res[1], (unsigned long)lvl);
    if (res[1] <= 8) {
        static const char *name[9] = {"SSS(最高)","SS","S","A","B","C","D","?","无/最低"};
        printf("=> 评级 = %s\n", name[res[1]]);
    }
    return 0;
}
