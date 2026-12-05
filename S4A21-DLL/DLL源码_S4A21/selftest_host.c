/* 自检宿主: LoadLibrary + 调 ClientPatchPluginInit, 验证 DLL 能加载/导出/不崩
 * 用途: 无游戏环境下的最小冒烟测试(预期: 签名不匹配 -> 返回 FALSE + 写日志) */
#include <windows.h>
#include <stdio.h>

typedef BOOL (__cdecl *FnInit)(void);

int main(int argc, char **argv)
{
    const char *path = (argc > 1) ? argv[1] : "release\\DfoVibrationS4A21.dll";
    HMODULE m = LoadLibraryA(path);
    FnInit fn;
    BOOL r;
    printf("[TEST] LoadLibraryA(%s) -> %p (err=%lu)\n", path, (void *)m, GetLastError());
    if (!m) return 2;
    fn = (FnInit)(void *)GetProcAddress(m, "ClientPatchPluginInit");
    printf("[TEST] GetProcAddress(ClientPatchPluginInit) -> %p\n", (void *)fn);
    if (!fn) { FreeLibrary(m); return 3; }
    r = fn();
    printf("[TEST] ClientPatchPluginInit() -> %d (0=FALSE 即'签名不匹配, 符合预期')\n", (int)r);
    printf("[TEST] 再次调用(幂等性): %d\n", (int)fn());
    FreeLibrary(m);
    printf("[TEST] FreeLibrary ok\n");
    return 0;
}
