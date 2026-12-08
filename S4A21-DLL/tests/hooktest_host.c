/* ============================================================
 * hooktest_host.c —— 假客户端 / 注入靶子
 * ------------------------------------------------------------
 * 两种模式:
 *   1) 默认(自加载): 自己 LoadLibrary 加载 DLL, 验证导出/桩/事件
 *   2) --passive :  只铺"假 DNF.exe 内存镜像"然后等别人注入
 *                   (配合宿主 auto_inject 做端到端模拟)
 *
 * 假镜像内容:
 *   - 9 个探针入口 = 可执行假函数(字节与真机同形, 钩长内指令一致)
 *   - 伤害聚合器的 SEH 0x02EC1F18 / cookie 0x0399CEE0 / tail 0x01054180
 *   - 角色全局 0x03B3DFB8(+0x374 = 名字 wchar*) / 包体游标 0x03BAAE38
 * ============================================================ */
#include <windows.h>
#include <stdio.h>
#include <string.h>

#define ADDR_HIT      0x01054030u
#define ADDR_BACK     0x0104AA50u
#define ADDR_DIE      0x01154840u
#define ADDR_RANK     0x01149C30u
#define ADDR_HP       0x0114A800u
#define ADDR_MOVE     0x0118D150u
#define ADDR_STARTMAP 0x01157B30u
#define ADDR_SHAKE    0x0198F580u
#define ADDR_DSTR     0x027BAB90u
#define ADDR_TAIL     0x01054180u
#define ADDR_CALLEE   0x01F00000u
#define ADDR_COOKIE   0x0399CEE0u
#define ADDR_CHARG    0x03B3DFB8u
#define ADDR_CURSOR   0x03BAAE38u

#define D_CHAR        0x04000000u
#define D_SELFNAME    0x04001000u
#define D_NAMEOBJ     0x04002000u
#define D_PAYLOAD     0x04003000u
#define D_NAMEBUF     0x04004000u
#define D_PARAM       0x04005000u
#define D_DSTR_ARG    0x04006000u

typedef struct { DWORD type, strength, tick, reserved; } Ev;
#pragma pack(push,1)
typedef struct { volatile DWORD head, tail, capacity; BYTE data[256*1024]; } Ring;
typedef struct { DWORD magic, version, gamePid, flags; volatile DWORD seq, lastTick;
                 DWORD api[7]; Ring ring; } Shm;
#pragma pack(pop)

extern int   call_hit(void *fn, void *nameObj, int lo, int hi, int ts);
extern int   call_back(void *fn);
extern void  call_v(void *fn);
extern void  call_shake(void *fn, DWORD str_bits, DWORD a2, DWORD a3);
extern void *call_dstr(void *fn, const char *enc, int cs);

static LONG WINAPI veh(EXCEPTION_POINTERS *ep)
{
    CONTEXT *c = ep->ContextRecord;
    printf("VEH code=%08lX addr=%p eip=%08lX esp=%08lX ebp=%08lX eax=%08lX ecx=%08lX\n",
           ep->ExceptionRecord->ExceptionCode, ep->ExceptionRecord->ExceptionAddress,
           (unsigned long)c->Eip, (unsigned long)c->Esp, (unsigned long)c->Ebp,
           (unsigned long)c->Eax, (unsigned long)c->Ecx);
    fflush(stdout);
    return EXCEPTION_CONTINUE_SEARCH;
}

static int map_at(DWORD addr, DWORD len)
{
    DWORD base = addr & ~0xFFFFu;                 /* 64KB 分配粒度 */
    DWORD end = (addr + len + 0xFFFFu) & ~0xFFFFu;
    MEMORY_BASIC_INFORMATION m;

    if (VirtualAlloc((void *)base, end - base, MEM_COMMIT | MEM_RESERVE,
                     PAGE_EXECUTE_READWRITE))
        return 1;
    if (VirtualQuery((void *)base, &m, sizeof(m)) &&
        m.State == MEM_COMMIT && m.BaseAddress == (void *)base &&
        (m.Protect & (PAGE_EXECUTE_READWRITE | PAGE_READWRITE)))
        return 1;
    return 0;
}

static void w8(DWORD a, const void *p, int n) { memcpy((void *)a, p, n); }
static void wb(DWORD a, const BYTE *b, int n) { memcpy((void *)a, b, n); }
static void wd(DWORD a, DWORD v) { *(DWORD *)a = v; }

static int build_fake_client(void)
{
    static const BYTE hit[] = {
        0x55,0x8B,0xEC,0x6A,0xFF,
        0x68,0x18,0x1F,0xEC,0x02,          /* SEH 表 */
        0x64,0xA1,0,0,0,0, 0x50,
        0x83,0xEC,0x4C,
        0xA1,0xE0,0xCE,0x99,0x03,          /* cookie */
        0x33,0xC5, 0x8B,0xE5, 0x5D, 0xC2,0x10,0x00
    };
    static const BYTE tail[] = {0x8B,0xE5,0x5D,0xC2,0x10,0x00,0xCC,0xCC};
    static const BYTE back[] = {0x55,0x8B,0xEC,0xE8,0,0,0,0, 0x8B,0xE5,0x5D,0xC3};              /* mov al,1; leave; ret */
    static const BYTE die[]  = {0x55,0x8B,0xEC,0x6A,0xFF, 0x8B,0xE5,0x5D,0xC3};
    static const BYTE rank[] = {0x55,0x8B,0xEC,0x8B,0x0D,0,0,0,0, 0x8B,0xE5,0x5D,0xC3};
    static const BYTE hp[]   = {0x55,0x8B,0xEC,0x83,0xEC,0x0C, 0x8B,0xE5,0x5D,0xC3};
    static const BYTE mv[]   = {0x55,0x8B,0xEC,0x83,0xEC,0x1C, 0x8B,0xE5,0x5D,0xC3};
    static const BYTE sm[]   = {0x55,0x8B,0xEC,0x6A,0xFF,0x68,0x40,0x40,0xD7,0x02, 0x8B,0xE5,0x5D,0xC3};
    /* 真实入口: 55 8B EC 8A 45 24 56 8B F1 (9 字节) + ret 0x28(10 个栈参) */
    static const BYTE shake[] = {0x55,0x8B,0xEC,0x8A,0x45,0x24,0x56,0x8B,0xF1,
                                 0x5E,0x5D,0xC2,0x28,0x00};   /* pop esi; pop ebp; ret 0x28 */
    /* 记录实参, 用来抓"把 cdecl 参数压反"这类错误 */
    static const BYTE dstr[] = {0x55,0x8B,0xEC,0x83,0xEC,0x14,
                                0x8B,0x45,0x08, 0xA3,0,0,0,0,      /* mov eax,[ebp+8];  mov [D_DSTR_ARG],eax */
                                0x8B,0x45,0x0C, 0xA3,0,0,0,0,      /* mov eax,[ebp+0xC]; mov [D_DSTR_ARG+4],eax */
                                0x33,0xC0,0x8B,0xE5,0x5D,0xC3};
    static const BYTE callee[] = {0xB8,0x01,0x00,0x00,0x00,0xC3};
    const wchar_t *self = L"Tester";

    if (!map_at(ADDR_HIT, 0x200) || !map_at(ADDR_BACK, 0x40) ||
        !map_at(ADDR_DIE, 0x40) || !map_at(ADDR_RANK, 0x40) ||
        !map_at(ADDR_HP, 0x40) || !map_at(ADDR_MOVE, 0x40) ||
        !map_at(ADDR_STARTMAP, 0x40) || !map_at(ADDR_SHAKE, 0x40) ||
        !map_at(ADDR_DSTR, 0x40) || !map_at(ADDR_CALLEE, 0x40) ||
        !map_at(ADDR_COOKIE, 0x10) || !map_at(ADDR_CHARG, 0x10) ||
        !map_at(ADDR_CURSOR, 0x10) || !map_at(D_CHAR, 0x1000) ||
        !map_at(D_SELFNAME, 0x1000) || !map_at(D_NAMEOBJ, 0x1000) ||
        !map_at(D_PAYLOAD, 0x1000))
        return 0;

    wb(ADDR_HIT, hit, sizeof(hit));
    wb(ADDR_TAIL, tail, sizeof(tail));
    wb(ADDR_DIE, die, sizeof(die));
    wb(ADDR_RANK, rank, sizeof(rank));
    *(DWORD *)(ADDR_RANK + 5) = D_NAMEBUF;      /* mov ecx,[imm32] 读已映射全局 */
    wb(ADDR_HP, hp, sizeof(hp));
    wb(ADDR_MOVE, mv, sizeof(mv));
    wb(ADDR_STARTMAP, sm, sizeof(sm));
    wb(ADDR_SHAKE, shake, sizeof(shake));
    wb(ADDR_DSTR, dstr, sizeof(dstr));
    *(DWORD *)(ADDR_DSTR + 10) = D_DSTR_ARG;   /* A3 的 imm32 在操作码之后 */
    *(DWORD *)(ADDR_DSTR + 18) = D_DSTR_ARG + 4;
    wb(ADDR_CALLEE, callee, sizeof(callee));
    wb(ADDR_BACK, back, sizeof(back));
    *(int *)(ADDR_BACK + 4) = (int)(ADDR_CALLEE - (ADDR_BACK + 8));

    wd(D_CHAR + 0x374, D_SELFNAME);
    w8(D_SELFNAME, self, (int)((wcslen(self) + 1) * 2));
    wd(ADDR_CHARG, D_CHAR);

    wd(D_NAMEOBJ + 0x14, (DWORD)wcslen(self));
    wd(D_NAMEOBJ + 0x18, 7);                     /* < 8 -> 内联 */
    w8(D_NAMEOBJ + 4, self, (int)((wcslen(self) + 1) * 2));

    wd(ADDR_CURSOR, D_PAYLOAD);
    return 1;
}

static int dump_events(void)
{
    HANDLE map = OpenFileMappingA(FILE_MAP_READ, FALSE, "Local\\DfoVibrationShm");
    Shm *shm;
    DWORD start, seen = 0;

    if (!map) { printf("shm open FAIL %lu\n", GetLastError()); return 0; }
    shm = (Shm *)MapViewOfFile(map, FILE_MAP_READ, 0, 0, sizeof(Shm));
    if (!shm) { printf("shm map FAIL\n"); CloseHandle(map); return 0; }

    printf("ring head=%lu tail=%lu seq=%lu flags=%lu\n",
           shm->ring.head, shm->ring.tail, shm->seq, shm->flags);
    start = shm->ring.tail;
    while (seen < 20 && (DWORD)(shm->ring.head - start) >= sizeof(Ev)) {
        Ev ev;
        DWORD pos = start % shm->ring.capacity;
        memcpy(&ev, shm->ring.data + pos, sizeof(ev));
        printf("EV type=%lu strength=%lu count=%lu tick=%lu\n",
               ev.type, ev.strength, ev.reserved, ev.tick);
        start += sizeof(ev);
        seen++;
    }
    printf("events=%lu\n", seen);
    UnmapViewOfFile(shm);
    CloseHandle(map);
    return seen > 0;
}

static void fire_all(void)
{
    printf("fire: hit\n"); fflush(stdout);
    call_hit((void *)ADDR_HIT, (void *)D_NAMEOBJ, 5000, 0, 111);
    printf("fire: back\n"); fflush(stdout);

    call_back((void *)ADDR_BACK);
    printf("fire: die\n"); fflush(stdout);
    call_v((void *)ADDR_DIE);

    *(BYTE *)D_PAYLOAD = 3;
    printf("fire: rank\n"); fflush(stdout);
    call_v((void *)ADDR_RANK);

    *(WORD *)(D_PAYLOAD) = 7; *(DWORD *)(D_PAYLOAD + 2) = 100;
    call_v((void *)ADDR_HP);
    *(DWORD *)(D_PAYLOAD + 2) = 80;
    printf("fire: hp\n"); fflush(stdout);
    call_v((void *)ADDR_HP);

    *(WORD *)(D_PAYLOAD) = 7;
    *(SHORT *)(D_PAYLOAD + 2) = 0;
    *(SHORT *)(D_PAYLOAD + 4) = 0;
    call_v((void *)ADDR_MOVE);
    *(SHORT *)(D_PAYLOAD + 2) = 300;
    printf("fire: move\n"); fflush(stdout);
    call_v((void *)ADDR_MOVE);

    printf("fire: startmap\n"); fflush(stdout);
    call_v((void *)ADDR_STARTMAP);
    {
        typedef void *(*FnGate)(int);
        FnGate g = (FnGate)GetProcAddress(GetModuleHandleW(L"DfoVibrationS4A21.dll"), "vib_dbg_gate");
        if (g) {
            int k;
            for (k = 1; k <= 8; k++) {
                unsigned char *gp = (unsigned char *)g(k);
                int j;
                if (!gp) { printf("gate[%d]=NULL\n", k); continue; }
                printf("gate[%d]=%p:", k, (void *)gp);
                for (j = 0; j < 24; j++) printf(" %02X", gp[j]);
                printf("\n");
            }
            fflush(stdout);
        }
    }
    printf("fire: shake\n"); fflush(stdout);
    call_shake((void *)ADDR_SHAKE, 0x3FC00000u /* 1.5f */, 100, 150);
    printf("fire: dstr\n"); fflush(stdout);
    {
        static const char enc[] = "abc";
        call_dstr((void *)ADDR_DSTR, enc, 0);
        printf("dstr 实参: enc=%08lX(want %08lX) cs=%lu(want 0)  %s\n",
               (unsigned long)*(DWORD *)D_DSTR_ARG, (unsigned long)(DWORD_PTR)enc,
               (unsigned long)*(DWORD *)(D_DSTR_ARG + 4),
               (*(DWORD *)D_DSTR_ARG == (DWORD)(DWORD_PTR)enc &&
                *(DWORD *)(D_DSTR_ARG + 4) == 0) ? "PASS" : "FAIL(参数顺序错)");
        fflush(stdout);
    }
    printf("fire: done\n"); fflush(stdout);
}

typedef BOOL (__cdecl *FN_INIT)(void);

int main(int argc, char **argv)
{
    int passive = (argc >= 2 && strcmp(argv[1], "--passive") == 0);
    int i;

    AddVectoredExceptionHandler(1, veh);
    printf("exe base=%p pid=%lu mode=%s\n", (void *)GetModuleHandleW(NULL),
           GetCurrentProcessId(), passive ? "passive(wait-inject)" : "self-load");
    fflush(stdout);

    if (!build_fake_client()) { printf("fake client map FAIL %lu\n", GetLastError()); return 1; }
    printf("fake client ready\n"); fflush(stdout);

    if (passive) {
        for (i = 0; i < 160; i++) {              /* 40s */
            if (GetModuleHandleA("DfoVibration.dll")) break;
            Sleep(250);
        }
        printf("dll=%p (waited %d ms)\n", (void *)GetModuleHandleA("DfoVibration.dll"), i * 250);
        fflush(stdout);
        if (!GetModuleHandleA("DfoVibration.dll")) return 2;
        Sleep(2000);                             /* 等验签+装钩 */
    } else {
        HMODULE dll;
        FN_INIT init;
        if (argc < 2) { printf("usage: %s <dll> | --passive\n", argv[0]); return 2; }
        dll = LoadLibraryA(argv[1]);
        if (!dll) { printf("LoadLibrary FAIL %lu\n", GetLastError()); return 1; }
        init = (FN_INIT)GetProcAddress(dll, "ClientPatchPluginInit");
        if (!init || !init()) { printf("init FAIL\n"); return 1; }
        Sleep(1500);
    }

    fire_all();
    dump_events();
    return 0;
}
