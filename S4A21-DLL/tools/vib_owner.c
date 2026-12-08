/* vib_owner.exe <pid> <hexaddr> —— 查某个地址的内存归属(MEM_IMAGE/PRIVATE) + 模块 + 字节 */
#include <windows.h>
#include <stdio.h>
#include <psapi.h>

int main(int argc, char **argv)
{
    HANDLE hp;
    DWORD pid, addr;
    MEMORY_BASIC_INFORMATION mbi;
    HMODULE mods[512];
    DWORD need = 0, i, n;
    unsigned char buf[48];
    SIZE_T got = 0;
    char name[MAX_PATH];
    static const char *type[] = {"0", "IMAGE", "MAPPED", "PRIVATE"};

    if (argc < 3) { printf("usage: vib_owner <pid> <hexaddr>\n"); return 2; }
    pid = (DWORD)atoi(argv[1]);
    sscanf(argv[2], "%lx", &addr);

    hp = OpenProcess(PROCESS_QUERY_INFORMATION | PROCESS_VM_READ, FALSE, pid);
    if (!hp) { printf("OpenProcess 失败 %lu\n", GetLastError()); return 1; }

    printf("地址 %08lX (所在页 %08lX):\n", (unsigned long)addr, (unsigned long)(addr & ~0xFFF));
    if (VirtualQueryEx(hp, (LPCVOID)(DWORD_PTR)(addr & ~0xFFF), &mbi, sizeof(mbi))) {
        printf("  Base=%08lX RegionSize=%lX State=%lX Type=%s Protect=%lX\n",
               (unsigned long)(DWORD_PTR)mbi.BaseAddress, (unsigned long)mbi.RegionSize,
               (unsigned long)mbi.State,
               (mbi.Type <= 3) ? type[mbi.Type] : "?",
               (unsigned long)mbi.Protect);
    }
    if (ReadProcessMemory(hp, (LPCVOID)(DWORD_PTR)addr, buf, 32, &got) && got)
    {
        printf("  字节: ");
        for (i = 0; i < 32; i++) printf("%02X ", buf[i]);
        printf("\n");
    } else {
        printf("  读取失败 %lu\n", GetLastError());
    }

    if (EnumProcessModules(hp, mods, sizeof(mods), &need)) {
        n = need / sizeof(HMODULE);
        printf("模块 %lu 个, 覆盖 %08lX 的:\n", (unsigned long)n, (unsigned long)addr);
        for (i = 0; i < n; i++) {
            MODULEINFO mi;
            if (!GetModuleInformation(hp, mods[i], &mi, sizeof(mi))) continue;
            if ((DWORD_PTR)addr >= (DWORD_PTR)mi.lpBaseOfDll &&
                (DWORD_PTR)addr < (DWORD_PTR)mi.lpBaseOfDll + mi.SizeOfImage) {
                name[0] = 0;
                GetModuleFileNameExA(hp, mods[i], name, MAX_PATH);
                printf("  -> %s  base=%08lX size=%lX  偏移=+%lX\n", name,
                       (unsigned long)(DWORD_PTR)mi.lpBaseOfDll, (unsigned long)mi.SizeOfImage,
                       (unsigned long)((DWORD_PTR)addr - (DWORD_PTR)mi.lpBaseOfDll));
            }
        }
    }

    /* 反查: 谁把这块改成了 jmp? 打印该页在文件里的备份(如果还有) 不可行, 改为列出所有模块基址 */
    CloseHandle(hp);
    return 0;
}
