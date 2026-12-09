/* ============================================================
 * 90JP 探针 hook 引擎 (probejp.c)  v0.7 — 一次性定案版
 * ============================================================
 * 13 个探针, 覆盖: 飘字双候选 / 死亡链 ×3 / 评分四件套 / 震屏双候选。
 * 安装前逐个校验完整序言字节; 只计数不发事件(P4 除外→命中通道)。
 * ============================================================ */
#include <windows.h>
#include <string.h>
#include "probejp.h"
#include "memprims.h"

extern void dll_log2(const char *fmt, ...);

/* ---- 探针表(地址 + 完整期望字节 + hookLen + 名称) ---- */
typedef struct {
    DWORD target;
    int   hookLen;
    BYTE  sig[10];
    const char *name;
} ProbeDesc;

/* 签名/hookLen 取自 2026-10-06 静态反汇编(各入口实测字节, 全部真序言) */
static const ProbeDesc g_probes[PROBE_COUNT] = {
    /* 序言 55 8B EC 6A FF = push ebp/mov ebp,esp/push -1 → hookLen 5 */
    { 0x00E01040UL, 5, { 0x55,0x8B,0xEC,0x6A,0xFF },                     "font_init?" },
    { 0x00F20AC0UL, 5, { 0x55,0x8B,0xEC,0x6A,0xFF },                     "monster_die?" },
    { 0x01E25470UL, 5, { 0x55,0x8B,0xEC,0x6A,0xFF },                     "shake_merge?" },
    { 0x01E266A0UL, 5, { 0x55,0x8B,0xEC,0x6A,0xFF },                     "shake_screen?" },
    { 0x01DD4A70UL, 5, { 0x55,0x8B,0xEC,0x6A,0xFF },                     "rank_dmg" },
    /* 序言 55 8B EC 81 EC xx xx xx xx = sub esp,imm32 → hookLen 9 */
    { 0x01DD1BB0UL, 9, { 0x55,0x8B,0xEC,0x81,0xEC,0x48,0x01,0x00,0x00 }, "rank_level?" },
    /* 序言 55 8B EC 51 56 → hookLen 5 */
    { 0x01DD38B0UL, 5, { 0x55,0x8B,0xEC,0x51,0x56 },                     "slot_score?" },
    /* 新增 6 个(90US 对应物重定位) */
    { 0x00E02E10UL, 5, { 0x55,0x8B,0xEC,0x6A,0xFF },                     "font_creator?" },
    { 0x01C58AA0UL, 5, { 0x55,0x8B,0xEC,0x6A,0xFF },                     "die_chain1?" },
    { 0x02AA12C0UL, 5, { 0x55,0x8B,0xEC,0x6A,0xFF },                     "die_chain2?" },
    { 0x01CB72A0UL, 9, { 0x55,0x8B,0xEC,0x81,0xEC,0x28,0x04,0x00,0x00 }, "evt149?" },
    { 0x01DD9B10UL, 6, { 0x55,0x8B,0xEC,0x83,0xEC,0x08 },                "killpoint_calc?" },
    { 0x01D1E8C0UL, 6, { 0x55,0x8B,0xEC,0x8B,0x45,0x08 },                "kill_chain?" },
};

/* ---- 计数器(游戏线程只碰这些) ---- */
static volatile LONG g_pcnt[PROBE_COUNT];
static volatile LONG g_installed = 0;

/* trampoline: 每 hook 32 字节 = 原字节(<=9) + E9 回跳
 * (汇编 stub 引用这些符号, 必须是全局非 static) */
void *vib_ptramp_0, *vib_ptramp_1, *vib_ptramp_2, *vib_ptramp_3,
     *vib_ptramp_4, *vib_ptramp_5, *vib_ptramp_6,
     *vib_ptramp_7, *vib_ptramp_8, *vib_ptramp_9,
     *vib_ptramp_10, *vib_ptramp_11, *vib_ptramp_12;
static void **const g_trampVars[PROBE_COUNT] = {
    &vib_ptramp_0, &vib_ptramp_1, &vib_ptramp_2, &vib_ptramp_3,
    &vib_ptramp_4, &vib_ptramp_5, &vib_ptramp_6, &vib_ptramp_7,
    &vib_ptramp_8, &vib_ptramp_9, &vib_ptramp_10, &vib_ptramp_11,
    &vib_ptramp_12,
};
static BYTE  *g_page = NULL;
static BYTE   g_orig[PROBE_COUNT][10];
static int    g_origLen[PROBE_COUNT];
static DWORD  g_targets[PROBE_COUNT];

void __cdecl vib_plog(int idx)
{
    if ((unsigned)idx < PROBE_COUNT)
        InterlockedIncrement(&g_pcnt[idx]);
}

/* ---------------- hook 安装 ---------------- */
int probe_install(void)
{
    int i, ok = 0;
    extern void vib_pstub_0(void), vib_pstub_1(void), vib_pstub_2(void),
                vib_pstub_3(void), vib_pstub_4(void), vib_pstub_5(void),
                vib_pstub_6(void), vib_pstub_7(void), vib_pstub_8(void),
                vib_pstub_9(void), vib_pstub_10(void), vib_pstub_11(void),
                vib_pstub_12(void);
    static void *stubs[PROBE_COUNT] = {
        (void*)vib_pstub_0, (void*)vib_pstub_1, (void*)vib_pstub_2,
        (void*)vib_pstub_3, (void*)vib_pstub_4, (void*)vib_pstub_5,
        (void*)vib_pstub_6, (void*)vib_pstub_7, (void*)vib_pstub_8,
        (void*)vib_pstub_9, (void*)vib_pstub_10, (void*)vib_pstub_11,
        (void*)vib_pstub_12 };

    if (g_installed) return 0;

    g_page = (BYTE *)VirtualAlloc(NULL, PROBE_COUNT * 32,
                                  MEM_COMMIT | MEM_RESERVE,
                                  PAGE_EXECUTE_READWRITE);
    if (!g_page) { dll_log2("[PROBE] VirtualAlloc failed"); return 0; }

    for (i = 0; i < PROBE_COUNT; i++) {
        BYTE *p = (BYTE *)g_probes[i].target;
        int L = g_probes[i].hookLen;
        MEMORY_BASIC_INFORMATION mbi;
        if (VirtualQuery(p, &mbi, sizeof(mbi)) == 0 ||
            mbi.State != MEM_COMMIT ||
            !(mbi.Protect & (PAGE_EXECUTE | PAGE_EXECUTE_READ |
                             PAGE_EXECUTE_READWRITE | PAGE_EXECUTE_WRITECOPY))) {
            dll_log2("[PROBE] idx=%d %s @0x%08X -> 页不可执行, skip",
                     i, g_probes[i].name, g_probes[i].target);
            continue;
        }
        if (memcmp(p, g_probes[i].sig, L) != 0) {
            dll_log2("[PROBE] idx=%d %s @0x%08X -> sig mismatch REFUSE", i,
                     g_probes[i].name, g_probes[i].target);
            continue;
        }
        memcpy(g_orig[i], p, L);
        g_origLen[i] = L;
        g_targets[i] = g_probes[i].target;
        {
            BYTE *t = g_page + i * 32;
            memcpy(t, g_orig[i], L);
            t[L] = 0xE9;
            /* E9 占 t+L..t+L+4, 下一条 = t+L+5: rel32 = dest - (t+L+5) */
            *(DWORD *)(t + L + 1) = (g_targets[i] + L) - (DWORD)(t + L + 5);
            *g_trampVars[i] = t;
        }
        {
            DWORD stubAddr = (DWORD)stubs[i];
            DWORD oldProt = 0;
            if (!VirtualProtect(p, L + 2, PAGE_EXECUTE_READWRITE, &oldProt)) {
                dll_log2("[PROBE] idx=%d VirtualProtect 失败 %lu, skip", i,
                         (unsigned long)GetLastError());
                g_targets[i] = 0;
                continue;
            }
            p[0] = 0xE9;
            *(DWORD *)(p + 1) = stubAddr - g_targets[i] - 5;
            if (p[0] != 0xE9) {                    /* 写后回读校验 */
                memcpy(p, g_orig[i], L);
                VirtualProtect(p, L + 2, oldProt, &oldProt);
                g_targets[i] = 0;
                dll_log2("[PROBE] idx=%d 写后校验失败, 还原", i);
                continue;
            }
            VirtualProtect(p, L + 2, oldProt, &oldProt);
        }
        dll_log2("[PROBE] idx=%d %s @0x%08X OK (hookLen=%d)", i, g_probes[i].name,
                 g_probes[i].target, L);
        ok++;
    }
    g_installed = 1;
    dll_log2("[PROBE] installed %d/%d", ok, PROBE_COUNT);
    return ok;
}

void probe_uninstall(void)
{
    int i;
    if (!g_installed) return;
    for (i = 0; i < PROBE_COUNT; i++) {
        if (g_targets[i]) {
            BYTE *p = (BYTE *)g_targets[i];
            DWORD old;
            int L = g_origLen[i];
            if (L > 0 && VirtualProtect(p, L + 2, PAGE_EXECUTE_READWRITE, &old)) {
                memcpy(p, g_orig[i], L);
                VirtualProtect(p, L + 2, old, &old);
            }
            g_targets[i] = 0;
        }
    }
    g_installed = 0;
    dll_log2("[PROBE] uninstalled");
}

/* collector 每 ~12ms 调一次: 有增量的探针打一条 [P] 日志。
 * ★P4(取伤害) 已实机确认 495 次/场 ≈ 每次伤害计算一次 → 转成命中事件。 */
void probe_flush(void)
{
    int i;
    extern void vib_collect(int type, DWORD strength, DWORD tick, DWORD count);
    extern int  collector_emit_enabled(void);
    for (i = 0; i < PROBE_COUNT; i++) {
        LONG v = InterlockedExchange(&g_pcnt[i], 0);
        if (v > 0) {
            dll_log2("[P] idx=%d %s n=%ld", i, g_probes[i].name, (long)v);
            if (i == PROBE_IDX_DMG && collector_emit_enabled())
                vib_collect(VEV_FONT_TYPE, FONT_FLAG_HIT, GetTickCount(), (DWORD)v);
        }
    }
}

int probe_installed(void) { return (int)g_installed; }
