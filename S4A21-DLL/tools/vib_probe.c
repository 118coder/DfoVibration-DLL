/* vib_probe.exe <pid> —— 读目标进程内存里的锚点字节, 判断"没解壳"还是"校验逻辑错" */
#include <windows.h>
#include <stdio.h>

typedef struct { const char *name; DWORD va; const char *sig; } Anchor;

static const Anchor kA[] = {
    {"DMG_AGG",      0x01054030, "55 8B EC 6A FF"},
    {"CHANGE_HP",    0x0114A800, "55 8B EC 83 EC 0C"},
    {"PLAY_RESULT",  0x01149C30, "55 8B EC 8B 0D"},
    {"DIE_MONSTER",  0x01154840, "55 8B EC 6A FF 68"},
    {"USER_POSITION",0x0118D150, "55 8B EC 83 EC 1C"},
    {"IS_BACK_ATK",  0x0104AA50, "55 8B EC E8"},
    {"START_MAP",    0x01157B30, ""},
    {"CAM_SETTER_9", 0x0198CEF0, "55 8B EC 8B 45 0C"},
    {"DSTR_UNWRAP",  0x027BAB90, "55 8B EC 83 EC 14"},
    {"DMG_AGG_TAIL", 0x01054180, "8B E5 5D C2 10 00 CC CC"},
};

int main(int argc, char **argv)
{
    HANDLE hp;
    DWORD pid, i;
    BOOL wow = FALSE;
    unsigned char buf[32];
    SIZE_T got;
    int ok = 0, bad = 0;

    if (argc < 2) { printf("usage: vib_probe <pid>\n"); return 2; }
    pid = (DWORD)atoi(argv[1]);
    hp = OpenProcess(PROCESS_QUERY_INFORMATION | PROCESS_VM_READ, FALSE, pid);
    if (!hp) { printf("OpenProcess 失败 %lu (试管理员)\n", GetLastError()); return 1; }
    IsWow64Process(hp, &wow);
    printf("pid=%lu wow64=%d\n", (unsigned long)pid, (int)wow);

    for (i = 0; i < sizeof(kA) / sizeof(kA[0]); i++) {
        SIZE_T n = (SIZE_T)lstrlenA(kA[i].sig) ? 16 : 16;
        got = 0;
        memset(buf, 0, sizeof(buf));
        if (!ReadProcessMemory(hp, (LPCVOID)(DWORD_PTR)kA[i].va, buf, n, &got) || got == 0) {
            printf("  %-14s %08lX 读取失败 %lu\n", kA[i].name,
                   (unsigned long)kA[i].va, GetLastError());
            bad++;
            continue;
        }
        printf("  %-14s %08lX %s", kA[i].name, (unsigned long)kA[i].va,
               kA[i].sig[0] ? "" : "(仅看)");
        for (n = 0; n < 12; n++) printf("%02X ", buf[n]);
        if (kA[i].sig[0]) {
            char want[64];
            unsigned char w[16];
            int m = 0, k = 0;
            const char *p = kA[i].sig;
            while (*p && k < 16) {
                unsigned v;
                while (*p == ' ') p++;
                if (!*p) break;
                sscanf(p, "%2x", &v);
                w[k++] = (unsigned char)v;
                p += 2;
            }
            m = (memcmp(buf, w, (size_t)k) == 0);
            printf("  %s", m ? "MATCH" : "DIFF");
            if (m) ok++; else bad++;
            (void)want;
        }
        printf("\n");
    }
    printf("MATCH=%d DIFF/FAIL=%d\n", ok, bad);
    CloseHandle(hp);
    return ok > 0 ? 0 : 1;
}
