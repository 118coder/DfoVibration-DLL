#include <windows.h>
#include <stdio.h>
static void put_prologue(DWORD va, const unsigned char *sig, int n) {
    memcpy((void *)(UINT_PTR)va, sig, (size_t)n);
    *((volatile unsigned char *)(UINT_PTR)(va + n)) = 0xC3;
}
int main(int argc, char **argv) {
    HMODULE m;
    typedef unsigned (__cdecl *FnShutdown)(unsigned);
    FnShutdown sd;
    static const unsigned char s1[10] = {0x55,0x8B,0xEC,0x6A,0xFF,0x68,0x9C,0xB6,0x4A,0x03};
    static const unsigned char s2[12] = {0x55,0x8B,0xEC,0x56,0x8B,0xF1,0xFF,0x15,0xDC,0x11,0x76,0x03};
    static const unsigned char s3[6]  = {0x89,0xBE,0x18,0x01,0x00,0x00};
    void *b, *c, *d;
    if (argc < 2) return 2;
    b = VirtualAlloc((LPVOID)0x01E00000, 0x10000, MEM_COMMIT|MEM_RESERVE, PAGE_EXECUTE_READWRITE);
    c = VirtualAlloc((LPVOID)0x01EC0000, 0x10000, MEM_COMMIT|MEM_RESERVE, PAGE_EXECUTE_READWRITE);
    d = VirtualAlloc((LPVOID)0x043F0000, 0x10000, MEM_COMMIT|MEM_RESERVE, PAGE_EXECUTE_READWRITE);
    if (!b) return 11;
    if (!c) return 12;
    if (!d) return 13;
    put_prologue(0x01E0C570, s1, 10);
    put_prologue(0x01ECC6A0, s2, 12);
    put_prologue(0x01EC95F4, s3, 6);
    *(volatile DWORD *)(UINT_PTR)0x043F7050 = 0x043F8000;
    m = LoadLibraryA(argv[1]);
    if (!m) return 1;
    Sleep(5000);
    printf("bytes after: %02X %02X %02X\n",
           *(volatile unsigned char *)(UINT_PTR)0x01E0C570,
           *(volatile unsigned char *)(UINT_PTR)0x01ECC6A0,
           *(volatile unsigned char *)(UINT_PTR)0x01EC95F4);
    sd = (FnShutdown)GetProcAddress(m, "AradPluginShutdownV1");
    if (sd) sd(3000);
    printf("bytes restored: %02X %02X %02X\n",
           *(volatile unsigned char *)(UINT_PTR)0x01E0C570,
           *(volatile unsigned char *)(UINT_PTR)0x01ECC6A0,
           *(volatile unsigned char *)(UINT_PTR)0x01EC95F4);
    FreeLibrary(m);
    return 0;
}
