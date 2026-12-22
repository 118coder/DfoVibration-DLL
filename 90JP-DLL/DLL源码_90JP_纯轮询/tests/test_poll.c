#include <windows.h>
#include <stdio.h>
#include "common/vib_protocol.h"

typedef struct { DWORD obj; DWORD seen; BYTE flagInit, lastFlag, died; } dummy_t;

/* A getter whose bytes match the decoder: mov eax,[ecx+0x20]; ret.
 * Never called by the DLL; only its bytes are read. */
__attribute__((naked)) static DWORD fake_idx_getter(void)
{
    __asm__ __volatile__(".byte 0x8b,0x81,0x20,0x00,0x00,0x00,0xc3");
}

#define BASE_PLAYER   0x04800000u
#define BASE_TARGET   0x04900000u
#define BASE_SCORE    0x042F0000u
#define BASE_POS      0x042F3000u
#define BASE_DECROOT  0x04438000u

static unsigned char *map_fixed(DWORD addr, DWORD size)
{
    void *p = VirtualAlloc((LPVOID)(UINT_PTR)addr, size, MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE);
    if (!p) { fprintf(stderr, "VirtualAlloc 0x%08lX failed %lu\n", (unsigned long)addr, GetLastError()); return NULL; }
    return (unsigned char *)p;
}

static int count_event(VibShm *shm, DWORD *seenTail, DWORD type, DWORD strength, DWORD *count)
{
    VibRing *r = &shm->ring;
    DWORD tail = *seenTail, head = r->head, sz = sizeof(VibEvent);
    int n = 0;
    if (head - tail > r->capacity) tail = head;
    while (tail != head) {
        DWORD pos = tail % r->capacity;
        VibEvent ev;
        if (pos + sz <= r->capacity) memcpy(&ev, r->data + pos, sz);
        else {
            DWORD first = r->capacity - pos;
            memcpy(&ev, r->data + pos, first);
            memcpy((BYTE *)&ev + first, r->data, sz - first);
        }
        if (ev.type == type && (strength == 0xFFFFFFFFu || ev.strength == strength)) n++;
        tail += sz;
    }
    *seenTail = tail;
    if (count) *count = (DWORD)n;
    return n;
}

int main(int argc, char **argv)
{
    const char *dllPath = (argc > 1) ? argv[1] : "release\\DfoVibrationJP.dll";
    HMODULE hDll;
    unsigned char *player, *target, *score, *pos, *decroot;
    void *tbl, *sub;
    WORD *kslot;
    unsigned char *vtable;
    HANDLE hMap;
    VibShm *shm;
    DWORD seen = 0, n;
    int ok = 1;

    /* 先映射主模块静态地址页(游戏里这些页常驻); 对象指针初值为 0,
     * 先让 DLL 在空对象/无效对象指针状态下跑 700ms，验证不会崩 */
    { unsigned char *pg = map_fixed(0x043F0000u, 0x10000); if (!pg) return 3; }
    player = map_fixed(BASE_PLAYER, 0x10000);
    target = map_fixed(BASE_TARGET, 0x10000);
    score  = map_fixed(BASE_SCORE, 0x10000);
    if (score) pos = score + (0x042F32D0u - BASE_SCORE);
    decroot = map_fixed(BASE_DECROOT, 0x10000);
    if (!player || !target || !score || !pos || !decroot) return 3;
    tbl = map_fixed(0x04A00000u, 0x10000);
    sub = map_fixed(0x04B00000u, 0x10000);
    vtable = map_fixed(0x04C00000u, 0x1000);
    if (!tbl || !sub || !vtable) return 3;

    printf("load %s\n", dllPath);
    hDll = LoadLibraryA(dllPath);
    if (!hDll) { printf("LoadLibrary failed %lu\n", GetLastError()); return 2; }
    Sleep(700);
    printf("alive with null/invalid object pointers: yes\n");

    /* player / vtable / idx */
    *(DWORD *)(player + 0x0000) = (DWORD)(UINT_PTR)vtable;             /* vtable */
    *(DWORD *)(vtable + 0x0C08) = (DWORD)(UINT_PTR)fake_idx_getter;    /* vtable+0xC08 */
    *(DWORD *)(player + 0x0020) = 4;                                   /* idx = 4 */
    *(DWORD *)(player + 0x0058) = (DWORD)(UINT_PTR)target;             /* target */
    /* player HP pair A (+0x10B4/+0x10B8) = 1000/0 ; pair B = 0 */
    *(DWORD *)(player + 0x10B4) = 1000;
    *(DWORD *)(player + 0x10B8) = 0;
    *(DWORD *)(player + 0x0CD8) = 0;
    *(DWORD *)(player + 0x0CDC) = 0;

    /* target death flag = 0 initially */
    *(BYTE *)(target + 0x258) = 0;

    /* score: denom=1000, kp=100; class idx 4 acc = 800 => dmg=900 => ratio 90 => lvl 3 */
    *(DWORD *)(score + 0x0BE8) = 1000;
    *(DWORD *)(score + 0x0C0C) = 100;
    {
        DWORD base = (DWORD)(UINT_PTR)(score + 4 * 0x124 + 0x110);
        DWORD key = (0x12u << 16) | 0x34u;      /* hi=0x12 lo=0x34 */
        DWORD key16 = 0xABCDu;
        DWORD key32 = key16 | (key16 << 16);
        /* decroot[0] = tbl; tbl+0x24+hi*4 = sub; sub+0x2114+lo*4 = WORD key16 */
        *(DWORD *)((unsigned char *)tbl + 0x24 + 0x12 * 4) = (DWORD)(UINT_PTR)sub;
        kslot = (WORD *)((unsigned char *)sub + 0x2114 + 0x34 * 4);
        *kslot = (WORD)key16;
        *(DWORD *)(base + 0) = key;
        *(DWORD *)(base + 4) = 800u ^ key32;
    }

    /* pos object: +4 = x, +8 = y */
    *(float *)(pos + 4) = 10.0f;
    *(float *)(pos + 8) = 20.0f;

    /* globals */
    *(DWORD *)(UINT_PTR)0x043F7050u = (DWORD)(UINT_PTR)player;
    *(DWORD *)(UINT_PTR)0x042F099Cu = (DWORD)(UINT_PTR)score;
    *(DWORD *)(UINT_PTR)0x044381D0u = (DWORD)(UINT_PTR)tbl;

    Sleep(400);   /* let poller initialize baseline */

    /* 1) hit: kp 100 -> 120 */
    *(DWORD *)(score + 0x0C0C) = 120;
    Sleep(80);
    /* 2) hit again: -> 150 */
    *(DWORD *)(score + 0x0C0C) = 150;
    Sleep(80);
    /* 3) hurt: 1000 -> 900 */
    *(DWORD *)(player + 0x10B4) = 900;
    Sleep(80);
    /* 4) move: x 10 -> 15 */
    *(float *)(pos + 4) = 15.0f;
    Sleep(80);
    /* 5) target death flag 0 -> 1 */
    *(BYTE *)(target + 0x258) = 1;
    Sleep(80);
    /* 6) rank change: kp 150 -> 400, acc 800 => dmg 1200 / 1000 => ratio 120+ => lvl 0 (disp 8) */
    *(DWORD *)(score + 0x0C0C) = 400;
    Sleep(120);

    hMap = OpenFileMappingA(FILE_MAP_READ, FALSE, VIB_SHM_NAME);
    if (!hMap) { printf("OpenFileMapping failed %lu\n", GetLastError()); return 4; }
    shm = (VibShm *)MapViewOfFile(hMap, FILE_MAP_READ, 0, 0, sizeof(VibShm));
    if (!shm) { printf("MapViewOfFile failed\n"); return 4; }

    {
        DWORD tail = 0, head = shm->ring.head, sz = sizeof(VibEvent);
        int f01=0,f02=0,kp=0,die=0,rk=0,rk8=0,mv=0;
        while (tail != head) {
            DWORD p = tail % shm->ring.capacity;
            VibEvent ev;
            if (p + sz <= shm->ring.capacity) memcpy(&ev, shm->ring.data + p, sz);
            else {
                DWORD first = shm->ring.capacity - p;
                memcpy(&ev, shm->ring.data + p, first);
                memcpy((BYTE *)&ev + first, shm->ring.data, sz - first);
            }
            if (ev.type==VEV_FONT && ev.strength==0x01) f01++;
            if (ev.type==VEV_FONT && ev.strength==0x02) f02++;
            if (ev.type==VEV_KILLPOINT) kp++;
            if (ev.type==VEV_TARGET_DIE) die++;
            if (ev.type==VEV_RANKING) rk++;
            if (ev.type==VEV_RANKING && ev.strength==8) rk8++;
            if (ev.type==VEV_MOVE && ev.strength==40) mv++;
            printf("  ev type=%lu str=%lu count=%lu tick=%lu\n",
                   (unsigned long)ev.type, (unsigned long)ev.strength,
                   (unsigned long)ev.reserved, (unsigned long)ev.tick);
            tail += sz;
        }
        printf("SUMMARY font01=%d font02=%d killpoint=%d targetdie=%d ranking=%d rankdisp8=%d move40=%d\n",
               f01,f02,kp,die,rk,rk8,mv);
    }

    UnmapViewOfFile(shm);
    CloseHandle(hMap);
    {
        typedef unsigned int (__cdecl *ShutdownFn)(unsigned int);
        ShutdownFn sd = (ShutdownFn)GetProcAddress(hDll, "AradPluginShutdownV1");
        if (sd) { unsigned int r = sd(5000); printf("shutdown=%u\n", r); }
    }
    FreeLibrary(hDll);
    printf("done ok=%d\n", ok);
    return 0;
}
