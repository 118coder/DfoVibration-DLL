#include <windows.h>
#include <stdio.h>
int main(int argc, char **argv)
{
    HMODULE h;
    typedef unsigned int (*FnVer)(void);
    FnVer f;
    if (argc < 2) return 2;
    h = LoadLibraryA(argv[1]);
    printf("LoadLibraryA(%s) -> 0x%p gle=%lu\n", argv[1], (void *)h, GetLastError());
    if (!h) return 1;
    f = (FnVer)GetProcAddress(h, "ijlGetLibVersion");
    if (f) printf("ijlGetLibVersion() = 0x%08X\n", f());
    else   printf("GetProcAddress failed gle=%lu\n", GetLastError());
    FreeLibrary(h);
    return 0;
}
