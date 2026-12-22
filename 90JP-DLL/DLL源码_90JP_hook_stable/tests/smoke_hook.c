#include <windows.h>
#include <stdio.h>
int main(int argc, char **argv) {
    HMODULE m;
    typedef unsigned (__cdecl *FnShutdown)(unsigned);
    FnShutdown sd;
    if (argc < 2) return 2;
    m = LoadLibraryA(argv[1]);
    if (!m) { printf("load fail %lu\n", (unsigned long)GetLastError()); return 1; }
    Sleep(1500);
    sd = (FnShutdown)GetProcAddress(m, "AradPluginShutdownV1");
    if (sd) sd(2000);
    FreeLibrary(m);
    printf("smoke ok\n");
    return 0;
}
