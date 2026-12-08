/* 冒烟测试: LoadLibrary -> 调导出 -> 幂等再调 -> FreeLibrary。只验证不崩、路径正确。 */
#include <windows.h>
#include <stdio.h>

int main(int argc, char **argv)
{
    HMODULE h;
    typedef BOOL (__cdecl *FN_INIT)(void);
    typedef DWORD (__cdecl *FN_LOADED)(void);
    FN_INIT init;
    FN_LOADED loaded;

    if (argc < 2) { printf("usage: selftest_host <dll>\n"); return 2; }
    h = LoadLibraryA(argv[1]);
    if (!h) { printf("LoadLibrary FAIL %lu\n", GetLastError()); return 1; }
    init = (FN_INIT)GetProcAddress(h, "ClientPatchPluginInit");
    loaded = (FN_LOADED)GetProcAddress(h, "DfoVibrationS4A21Loaded");
    printf("module=%p init=%p loaded=%p\n", (void *)h, (void *)init, (void *)loaded);
    if (!init || !loaded) { printf("export missing\n"); FreeLibrary(h); return 1; }
    printf("init#1=%d\n", init());
    printf("init#2=%d (idempotent)\n", init());
    printf("loaded=%08lX\n", (unsigned long)loaded());
    Sleep(300);
    printf("free=%d\n", FreeLibrary(h));
    return 0;
}
