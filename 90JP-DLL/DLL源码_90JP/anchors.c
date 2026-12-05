/* ============================================================
 * 90JP 锚点解析 + 运行期标定 (anchors.c)
 * ============================================================
 * 目的: 把"90US 候选地址 → 90JP 实际地址"这一步做成【可观测】的。
 *       所有猜测都先试、都打日志；测不出来的项留给 probe 扫描，
 *       扫描结果由人工(或下一轮)回填到 anchors.h 后重编译。
 *
 * 日志前缀: [ANCHOR] / [PROBE] / [SCAN]
 * ============================================================ */
#include <windows.h>
#include <string.h>
#include "anchors.h"

VibAnchors g_anchors;

extern void dll_log2(const char *fmt, ...);

/* ---------------- 内存读工具(全部走 VirtualQuery 预检) ---------------- */

static int mem_committed(DWORD addr, DWORD size)
{
    MEMORY_BASIC_INFORMATION mbi;
    if (VirtualQuery((LPCVOID)addr, &mbi, sizeof(mbi)) == 0) return 0;
    if (mbi.State != MEM_COMMIT) return 0;
    if (mbi.Protect & (PAGE_NOACCESS | PAGE_GUARD)) return 0;
    return 1;
}

static DWORD try_dword(DWORD addr)
{
    if (!mem_committed(addr, 4)) return 0;
    return *(volatile DWORD *)addr;
}

int anchors_is_code(DWORD addr)
{
    MEMORY_BASIC_INFORMATION mbi;
    if (!mem_committed(addr, 1)) return 0;
    if (VirtualQuery((LPCVOID)addr, &mbi, sizeof(mbi)) == 0) return 0;
    if (!(mbi.Protect & (PAGE_EXECUTE | PAGE_EXECUTE_READ |
                         PAGE_EXECUTE_READWRITE | PAGE_EXECUTE_WRITECOPY)))
        return 0;
    /* 函数入口不应以 int3/nop 填充开头 */
    if (*(BYTE *)addr == 0xCC) return 0;
    /* ★v0.8 强化: 必须是 MSVC 真序言(push ebp; mov ebp,esp 或其变体)。
     * 旧版"可执行页即 OK"是弱检查 —— 90JP 整段都可执行, 曾造成 9/9 假 OK。 */
    {
        BYTE b0 = *(BYTE *)addr, b1 = *(BYTE *)(addr + 1), b2 = *(BYTE *)(addr + 2);
        if (b0 == 0x55 && b1 == 0x8B && b2 == 0xEC) return 1;   /* push ebp; mov ebp,esp */
        if (b0 == 0x8B && b1 == 0xFF) return 1;                 /* mov edi,edi (hotpatch) */
        return 0;
    }
}

/* 一个全局指针槽"看起来像对象": 值落在堆/模块区且可读 */
static int looks_like_ptr(DWORD v)
{
    if (v < 0x00010000u || v > 0x7FFFFFFFu) return 0;
    if (v & 3) return 0;              /* 对象指针 4 字节对齐 */
    return mem_committed(v, 16);
}

/* ---------------- 锚点表 ---------------- */

void anchors_init(void)
{
    static const struct { DWORD us; DWORD *dst; DWORD bit; const char *name; } g[] = {
        { US_N2500_PTR,    &g_anchors.n2500_ptr,   AV_N2500,       "n2500_ptr" },
        { US_SCORE_PTR,    &g_anchors.score_ptr,   AV_SCORE,       "score_ptr" },
        { US_UI_MGR_PTR,   &g_anchors.ui_mgr_ptr,  AV_UI_MGR,      "ui_mgr_ptr" },
        { US_DAMAGE_FONT,  &g_anchors.damage_font, AV_FONT_GLOBAL, "damage_font" },
        { US_POS_OBJ,      &g_anchors.pos_obj,     AV_POS,         "pos_obj" },
        { US_CAM_OBJ,      &g_anchors.cam_obj,     AV_CAM,         "cam_obj" },
        { US_DECODE_TBL,   &g_anchors.decode_tbl,  AV_DECODE,      "decode_tbl" },
    };
    static const struct { DWORD us; DWORD *dst; DWORD bit; const char *name; } f[] = {
        { US_FN_FONT_INIT,    &g_anchors.fn_font_init,    AV_FN_FONT_INIT, "fn_font_init" },
        { US_FN_MONSTER_DIE,  &g_anchors.fn_monster_die,  AV_FN_DIE,       "fn_monster_die" },
        { US_FN_SHAKE_MERGE,  &g_anchors.fn_shake_merge,  AV_FN_SHAKES,    "fn_shake_merge" },
        { US_FN_SHAKE_SCREEN, &g_anchors.fn_shake_screen, AV_FN_SHAKES,    "fn_shake_screen" },
        { US_FN_SHAKE_READ,   &g_anchors.fn_shake_read,   AV_FN_SHAKES,    "fn_shake_read" },
        { US_FN_SHAKE_DIRECT, &g_anchors.fn_shake_direct, AV_FN_SHAKES,    "fn_shake_direct" },
        { US_FN_RANK_DMG,     &g_anchors.fn_rank_dmg,     AV_SCORE,        "fn_rank_dmg" },
        { US_FN_RANK_LEVEL,   &g_anchors.fn_rank_level,   AV_SCORE,        "fn_rank_level" },
        { US_FN_SLOT_SCORE,   &g_anchors.fn_slot_score,   AV_SCORE,        "fn_slot_score" },
    };
    static const DWORD us_hooks[7] = {
        US_HOOK_ON_ATTACK, US_HOOK_ON_DAMAGE, US_HOOK_ON_START_BATTLE,
        US_HOOK_ON_RESET_COMBO, US_HOOK_ON_ACTION_END, US_HOOK_ON_TARGET_DIE,
        US_HOOK_ON_SHAKE_INPUT,
    };
    int i, ok;
    DWORD mask = 0;

    /* 1. 全局指针槽: 地址本身可读 且 指向合法对象 */
    for (i = 0; i < (int)(sizeof(g) / sizeof(g[0])); i++) {
        DWORD v = try_dword(g[i].us);
        *g[i].dst = g[i].us;
        ok = 0;
        if (v && looks_like_ptr(v)) {
            mask |= g[i].bit;
            ok = 1;
        }
        dll_log2("[ANCHOR] %-13s slot=0x%08X -> obj=0x%08X %s",
                 g[i].name, g[i].us, v, ok ? "OK" : "*** INVALID (90JP 地址不同) ***");
    }

    /* 2. 函数锚点: 地址必须落在代码段且确实是可执行页 */
    for (i = 0; i < (int)(sizeof(f) / sizeof(f[0])); i++) {
        *f[i].dst = f[i].us;
        ok = anchors_is_code(f[i].us);
        if (ok) mask |= f[i].bit;
        dll_log2("[ANCHOR] %-15s @0x%08X %s", f[i].name, f[i].us,
                 ok ? "OK" : "*** NOT CODE (90JP 地址不同) ***");
    }

    /* 3. 行为 hook 表 */
    ok = 1;
    for (i = 0; i < 7; i++) {
        g_anchors.hook_targets[i] = us_hooks[i];
        if (!anchors_is_code(us_hooks[i])) ok = 0;
    }
    if (ok) mask |= AV_HOOKTBL;

    g_anchors.valid_mask = mask;
    dll_log2("[ANCHOR] valid_mask=0x%08X (0=全不匹配/需重新定位)", mask);
}

void anchors_dump(void)
{
    dll_log2("[ANCHOR] dump n2500=0x%08X score=0x%08X fontg=0x%08X pos=0x%08X cam=0x%08X decode=0x%08X mask=0x%08X",
             g_anchors.n2500_ptr, g_anchors.score_ptr, g_anchors.damage_font,
             g_anchors.pos_obj, g_anchors.cam_obj, g_anchors.decode_tbl,
             g_anchors.valid_mask);
}
