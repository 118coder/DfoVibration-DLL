/* 诊断: 自己是否提权 + 能否打开 ARAD.exe；只 OpenProcess 不注入。 */
#include <windows.h>
#include <tlhelp32.h>
#include <stdio.h>
#include <stdlib.h>

int main(void)
{
    HANDLE hTok = NULL;
    TOKEN_ELEVATION te;
    DWORD cb = sizeof(te);
    BOOL admin = FALSE;
    if (OpenProcessToken(GetCurrentProcess(), TOKEN_QUERY, &hTok)) {
        if (GetTokenInformation(hTok, TokenElevation, &te, sizeof(te), &cb))
            admin = te.TokenIsElevated;
        CloseHandle(hTok);
    }
    printf("own privilege: %s\n", admin ? "Administrator" : "NORMAL USER");

    {
        HANDLE hSnap = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0);
        PROCESSENTRY32W pe;
        int n = 0;
        pe.dwSize = sizeof(pe);
        if (hSnap == INVALID_HANDLE_VALUE) { printf("snapshot failed\n"); return 1; }
        if (Process32FirstW(hSnap, &pe)) {
            do {
                if (_wcsicmp(pe.szExeFile, L"ARAD.exe") == 0 ||
                    _wcsicmp(pe.szExeFile, L"DNF.exe") == 0) {
                    DWORD rights[3];
                    const char *nm[3];
                    int i;
                    n++;
                    rights[0] = PROCESS_ALL_ACCESS;
                    nm[0] = "ALL_ACCESS";
                    rights[1] = PROCESS_CREATE_THREAD | PROCESS_QUERY_INFORMATION |
                                PROCESS_VM_OPERATION | PROCESS_VM_WRITE | PROCESS_VM_READ;
                    nm[1] = "CREATE_THREAD|QUERY|VM_OP|VM_WRITE|VM_READ";
                    rights[2] = PROCESS_CREATE_THREAD | PROCESS_VM_OPERATION | PROCESS_VM_WRITE;
                    nm[2] = "CREATE_THREAD|VM_OP|VM_WRITE";
                    printf("--- %ls pid=%lu ---\n", pe.szExeFile, pe.th32ProcessID);
                    for (i = 0; i < 3; i++) {
                        HANDLE h;
                        SetLastError(0);
                        h = OpenProcess(rights[i], FALSE, pe.th32ProcessID);
                        printf("    %-42s %s err=%lu\n", nm[i], h ? "OK" : "FAIL",
                               (unsigned long)GetLastError());
                        if (h) {
                            DWORD code = 0;
                            GetExitCodeProcess(h, &code);
                            printf("        exitCode=%lu (259=STILL_ACTIVE)\n", (unsigned long)code);
                            CloseHandle(h);
                        }
                    }
                    /* 进程命令行/路径 */
                    {
                        HANDLE hp = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, FALSE, pe.th32ProcessID);
                        if (hp) {
                            char buf[MAX_PATH]; DWORD sz = sizeof(buf);
                            if (QueryFullProcessImageNameA(hp, 0, buf, &sz))
                                printf("    image: %s\n", buf);
                            CloseHandle(hp);
                        } else {
                            printf("    image: (QUERY_LIMITED also denied err=%lu)\n",
                                   (unsigned long)GetLastError());
                        }
                    }
                }
            } while (Process32NextW(hSnap, &pe));
        }
        CloseHandle(hSnap);
        printf("ARAD/DNF processes found: %d\n", n);
    }
    return 0;
}
