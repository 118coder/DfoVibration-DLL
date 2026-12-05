/* ============================================================
 * 90 系新版 (90CNX / 95CN) hook 引擎 + 事件分发
 * 通道：
 *   0 FONT        伤害飘字创建  -> VEV_FONT (strength = a6 类型标志位)
 *   1 SHAKE_CONV  相机震动汇聚  -> VEV_CRIT_SHAKE (强度 0-100, 时长 ms)
 *   2 DIE_MONSTER 通知 0x26     -> VEV_TARGET_DIE
 *   3 USER_POS    通知 0x16     -> VEV_MOVE (100=移动中, 静止后由轮询补 0)
 * 安全：insn_len 完整版 + 未知 opcode 拒绝 + VirtualProtect 写还原
 * ============================================================ */
#include <windows.h>
#include <stdio.h>
#include <string.h>
#include <math.h>
#include "hooks_90x.h"
#include "vib_90x_addrs.h"
#include "vib_protocol.h"

extern void vib_stub_0(void);
extern void vib_stub_1(void);
extern void vib_stub_2(void);
extern void vib_stub_3(void);

void *vib_tramp_0, *vib_tramp_1, *vib_tramp_2, *vib_tramp_3;

extern void vib_collect(int type, DWORD strength, DWORD tick, DWORD count);
extern volatile int g_ringReady;
extern void dll_log2(const char *fmt, ...);

/* ---------------- 防御式读 ---------------- */
static int mem_readable(DWORD addr, DWORD size)
{
    MEMORY_BASIC_INFORMATION mbi;
    if (VirtualQuery((LPCVOID)addr, &mbi, sizeof(mbi)) == 0) return 0;
    if (mbi.State != MEM_COMMIT) return 0;
    if (mbi.Protect & (PAGE_NOACCESS | PAGE_GUARD)) return 0;
    if ((DWORD)((BYTE *)mbi.BaseAddress + mbi.RegionSize - addr) < size) return 0;
    return 1;
}

static int in_text(DWORD addr)
{
    return addr >= VX_TEXT_LO && addr < VX_TEXT_HI;
}

static DWORD try_read_dword(DWORD addr);

/* ---------------- insn_len（90CN 四轮实测版，含 SIB 修复） ---------------- */
static int insn_len(BYTE *p)
{
    BYTE op = p[0];
    switch (op) {
    case 0x90: case 0xC3: case 0xCC: case 0xF4:
    case 0xF5: case 0xF8: case 0xF9: case 0xFA: case 0xFB:
        return 1;
    case 0xC2: return 3;
    case 0x50: case 0x51: case 0x52: case 0x53: case 0x54:
    case 0x55: case 0x56: case 0x57:
    case 0x58: case 0x59: case 0x5A: case 0x5B: case 0x5C:
    case 0x5D: case 0x5E: case 0x5F:
    case 0x40: case 0x41: case 0x42: case 0x43: case 0x44:
    case 0x45: case 0x46: case 0x47: case 0x48: case 0x49:
    case 0x4A: case 0x4B: case 0x4C: case 0x4D: case 0x4E: case 0x4F:
        return 1;
    case 0x6A: return 2;
    case 0x68: return 5;
    case 0xE9: case 0xE8: return 5;
    case 0xEB: return 2;
    case 0x0F:
        return (p[1] & 0xF0) == 0x80 ? 6 : 2;
    case 0x66: case 0x67: case 0xF3: case 0xF2: case 0x2E:
    case 0x36: case 0x3E: case 0x26: case 0x64: case 0x65:
        return 1 + insn_len(p + 1);
    case 0xB0: case 0xB1: case 0xB2: case 0xB3: case 0xB4:
    case 0xB5: case 0xB6: case 0xB7: return 2;
    case 0xB8: case 0xB9: case 0xBA: case 0xBB: case 0xBC:
    case 0xBD: case 0xBE: case 0xBF: return 5;
    case 0xC7: {
        BYTE modrm = p[1];
        if ((modrm & 0xC0) == 0xC0) return 6;
        if ((modrm & 0x07) == 0x05) return 10;
        if ((modrm & 0xC0) == 0x40) return 7;
        if ((modrm & 0xC0) == 0x80) return 10;
        if ((modrm & 0x07) == 0x04) return 7;
        return 6;
    }
    case 0x83: {
        BYTE modrm = p[1];
        if ((modrm & 0xC0) == 0xC0) return 3;
        if ((modrm & 0x07) == 0x05) return 7;
        if ((modrm & 0xC0) == 0x40) return 4;
        if ((modrm & 0xC0) == 0x80) return 7;
        return 3;
    }
    case 0x81: {
        BYTE modrm = p[1];
        if ((modrm & 0xC0) == 0xC0) return 6;
        if ((modrm & 0x07) == 0x05) return 10;
        if ((modrm & 0xC0) == 0x40) return 7;
        if ((modrm & 0xC0) == 0x80) return 10;
        return 6;
    }
    case 0x8B: case 0x89: case 0x8A: case 0x88:
    case 0x3B: case 0x39: case 0x3A: case 0x38:
    case 0x03: case 0x01:
    case 0x85: case 0x84: case 0x87: case 0x86:
    case 0x33: case 0x31: case 0x2B: case 0x29:
    case 0xD1: case 0xD3: case 0xC1: case 0xFF:
    case 0x8D: case 0x69: case 0x6B:
    case 0xF7: case 0xF6: {
        BYTE modrm = p[1];
        if ((modrm & 0xC0) == 0xC0) return 2;
        if ((modrm & 0x07) == 0x04) {
            BYTE sib = p[2];
            if ((modrm & 0xC0) == 0x00 && (sib & 0x07) == 0x05) return 7;
            if ((modrm & 0xC0) == 0x40) return 4;
            if ((modrm & 0xC0) == 0x80) return 7;
            return 3;
        }
        if ((modrm & 0x07) == 0x05) return 6;
        if ((modrm & 0xC0) == 0x40) return 3;
        if ((modrm & 0xC0) == 0x80) return 6;
        return 2;
    }
    case 0xA1: case 0xA3: return 5;
    case 0x70: case 0x71: case 0x72: case 0x73: case 0x74:
    case 0x75: case 0x76: case 0x77: case 0x78: case 0x79:
    case 0x7A: case 0x7B: case 0x7C: case 0x7D: case 0x7E: case 0x7F:
        return 2;
    case 0xE1: case 0xE2: case 0xE3: return 2;
    case 0x80: {
        BYTE modrm = p[1];
        if ((modrm & 0xC0) == 0xC0) return 3;
        if ((modrm & 0x07) == 0x05) return 7;
        if ((modrm & 0xC0) == 0x40) return 4;
        if ((modrm & 0xC0) == 0x80) return 7;
        return 3;
    }
    default:
        return -1;
    }
}

static int calc_hook_len(DWORD ea)
{
    int len = 0;
    while (len < 5) {
        int l = insn_len((BYTE *)(ea + len));
        if (l <= 0) return -1;
        len += l;
    }
    return len;
}

/* ---------------- 安装 / 卸载 ---------------- */
typedef struct {
    DWORD target;
    BYTE  original[16];
    int   hookLen;
    int   installed;
} HookCtx;

static HookCtx g_hooks[VIB_MAX_HOOKS];
static int g_hookCount = 0;
static int g_installed = 0;
static BYTE *g_trampPage = NULL;

static void *const s_stubs[VIB_MAX_HOOKS] = {
    (void *)vib_stub_0, (void *)vib_stub_1, (void *)vib_stub_2, (void *)vib_stub_3
};
static void **const s_trampVars[VIB_MAX_HOOKS] = {
    &vib_tramp_0, &vib_tramp_1, &vib_tramp_2, &vib_tramp_3
};

int hooks_install(const DWORD *targets, int count)
{
    int i, ok = 0;
    int base = g_hookCount;

    if (base + count > VIB_MAX_HOOKS) count = VIB_MAX_HOOKS - base;
    if (count <= 0) return 0;

    for (i = 0; i < count; i++) {
        HookCtx *h = &g_hooks[base + i];
        DWORD target = targets[i];
        BYTE b0;
        int len;

        h->target = 0;
        h->installed = 0;
        if (!in_text(target)) {
            dll_log2("HOOK [%d] 0x%08X 不在代码段, 拒绝", base + i, target);
            continue;
        }
        if (!mem_readable(target, 16)) {
            dll_log2("HOOK [%d] 0x%08X 不可读, 拒绝", base + i, target);
            continue;
        }
        b0 = *(BYTE *)target;
        if (b0 == 0xE9 || b0 == 0xE8 || b0 == 0xEB || b0 == 0xC3 || b0 == 0xC2) {
            dll_log2("HOOK [%d] 0x%08X 首指令为跳转/返回, 拒绝", base + i, target);
            continue;
        }
        if (b0 == 0x90) {
            /* 已被别的插件 hook 过（或已卸载未还原），跳过避免叠加 */
            dll_log2("HOOK [%d] 0x%08X 已存在跳转补丁, 跳过", base + i, target);
            continue;
        }
        len = calc_hook_len(target);
        if (len < 5 || len > 16) {
            dll_log2("HOOK [%d] 0x%08X hookLen=%d 异常, 拒绝", base + i, target, len);
            continue;
        }
        if (!g_trampPage) {
            g_trampPage = (BYTE *)VirtualAlloc(NULL, VIB_MAX_HOOKS * 32,
                                               MEM_COMMIT | MEM_RESERVE,
                                               PAGE_EXECUTE_READWRITE);
            if (!g_trampPage) {
                dll_log2("HOOK: trampoline 页分配失败");
                return ok;
            }
        }
        h->target = target;
        h->hookLen = len;
        memcpy(h->original, (void *)target, len);
        {
            BYTE *t = g_trampPage + (base + i) * 32;
            DWORD stubAddr = (DWORD)(ULONG_PTR)s_stubs[base + i];
            memcpy(t, h->original, len);
            t[len] = 0xE9;
            *(DWORD *)(t + len + 1) = target + len - (DWORD)(ULONG_PTR)(t + len + 5);
            *s_trampVars[base + i] = t;
            {
                DWORD oldProt = 0;
                BYTE *p = (BYTE *)target;
                int j;
                if (!VirtualProtect(p, len, PAGE_EXECUTE_READWRITE, &oldProt)) {
                    dll_log2("HOOK [%d] 0x%08X VirtualProtect 失败 err=%lu, 拒绝",
                             base + i, target, GetLastError());
                    h->target = 0;
                    continue;
                }
                p[0] = 0xE9;
                *(DWORD *)(p + 1) = stubAddr - target - 5;
                for (j = 5; j < len; j++) p[j] = 0x90;
                VirtualProtect(p, len, oldProt, &oldProt);
                FlushInstructionCache(GetCurrentProcess(), p, len);
            }
        }
        h->installed = 1;
        ok++;
        dll_log2("HOOK [%d] @0x%08X 安装成功 (len=%d)", base + i, target, len);
    }
    if (base + count > g_hookCount) g_hookCount = base + count;
    if (ok > 0) g_installed = 1;
    return ok;
}

void hooks_uninstall(void)
{
    int i;
    for (i = 0; i < g_hookCount; i++) {
        HookCtx *h = &g_hooks[i];
        if (h->installed && h->target) {
            DWORD oldProt = 0;
            if (VirtualProtect((void *)h->target, h->hookLen,
                               PAGE_EXECUTE_READWRITE, &oldProt)) {
                memcpy((void *)h->target, h->original, h->hookLen);
                VirtualProtect((void *)h->target, h->hookLen, oldProt, &oldProt);
                FlushInstructionCache(GetCurrentProcess(), (void *)h->target, h->hookLen);
            }
            h->installed = 0;
        }
    }
    g_installed = 0;
}

int hooks_active(void) { return g_installed; }
int hooks_count(void)  { return g_hookCount; }

/* ---------------- 分发 ---------------- */
static volatile LONG s_cntFont = 0, s_cntShake = 0, s_cntDie = 0, s_cntWalk = 0;

void __cdecl vib_dispatch_font_hit(void *obj, DWORD a2, DWORD a3, DWORD a4,
                                   DWORD a5, DWORD a6, int type)
{
    (void)obj; (void)a2; (void)a3; (void)a4; (void)a5; (void)type;
    InterlockedIncrement(&s_cntFont);
    if (!g_ringReady) return;
    /* a6 位: 0x01 命中 / 0x02 受击 / 0x04 特效 / 0x08 状态 / 0x10 特殊 / 0x20 DOT
     * 与 90CN/90US 完全一致的语义，宿主侧滑块按位解释 */
    vib_collect(VEV_FONT, a6 & 0xFF, GetTickCount(), 1);
}

void __cdecl vib_dispatch_shake(void *obj, DWORD strength_bits, DWORD time_ms,
                                DWORD retaddr, int type)
{
    float f;
    int   s;
    (void)obj; (void)retaddr; (void)type;
    InterlockedIncrement(&s_cntShake);
    if (!g_ringReady) return;
    memcpy(&f, &strength_bits, 4);
    if (!(f > 0.0f)) return;              /* 0 / NaN / 负数一律不发 */
    if (f > 100.0f) f = 100.0f;
    s = (int)(f * 100.0f + 0.5f);         /* 参数恒为 1.5f 量级 -> 150 -> 截到 100 */
    if (s > 100) s = 100;
    if (s < 10) s = 10;
    if (time_ms == 0 || time_ms > 2000) time_ms = 150;
    vib_collect(VEV_CRIT_SHAKE, (DWORD)s, GetTickCount(), time_ms);
}

void __cdecl vib_dispatch_die(void *obj, int type)
{
    (void)obj; (void)type;
    InterlockedIncrement(&s_cntDie);
    if (!g_ringReady) return;
    vib_collect(VEV_TARGET_DIE, 1, GetTickCount(), 1);
}

void __cdecl vib_dispatch_walk(void *obj, int type)
{
    (void)obj; (void)type;
    /* 位置包只做计数：真正的移动判定改由坐标轮询（vib_poll_move）负责，
     * 避免单机版收不到自己的位置包时 walk 恒为 0 */
    InterlockedIncrement(&s_cntWalk);
}

/* ============================================================
 * 移动轮询（对标 90CN 的 n2500+0xD0 / 90US 的 poll_move）
 * 玩家对象由游戏自己的访问器给出，比自选全局更稳（内部两个全局兜底）。
 * 每 10ms 采样一次，66ms 汇总发一次事件；停 300ms 补一个 strength=0。
 * ============================================================ */
typedef DWORD (__attribute__((cdecl)) *FnPlayerAcc)(void);

static DWORD vib_get_player(void)
{
    DWORD pl;
    FnPlayerAcc acc = (FnPlayerAcc)VX_PLAYER_ACC;
    pl = acc();
    if (!pl) return 0;
    if (!mem_readable(pl + VX_PL_XOFF, 8)) return 0;
    return pl;
}

void vib_poll_move(void)
{
    DWORD pl, now = GetTickCount();
    float x, y, dx, dy, d2;
    static float lx = 0.0f, ly = 0.0f;
    static int   have = 0, moving = 0;
    static DWORD lastMove = 0, lastEmit = 0;

    if (!g_ringReady) return;
    pl = vib_get_player();
    if (!pl) return;

    memcpy(&x, (void *)(pl + VX_PL_XOFF), 4);
    memcpy(&y, (void *)(pl + VX_PL_YOFF), 4);
    if (!(x == x) || !(y == y)) return;          /* NaN 保护 */
    if (x < -100000.0f || x > 100000.0f) return; /* 非法坐标（进图瞬间/读条） */
    if (y < -100000.0f || y > 100000.0f) return;

    if (!have) { lx = x; ly = y; have = 1; return; }

    dx = x - lx; dy = y - ly;
    lx = x; ly = y;
    d2 = dx * dx + dy * dy;

    if (d2 > 1e-6f && d2 < 250000.0f) {          /* 有位移且不是传送 */
        lastMove = now;
        if (now - lastEmit >= 66) {              /* 15Hz，避免刷环 */
            int s;
            float d = sqrtf(d2);
            s = 40 + (int)(d * 220.0f);          /* 0.27 格/66ms 约满速 */
            if (s > 100) s = 100;
            if (s < 30) s = 30;
            lastEmit = now;
            vib_collect(VEV_MOVE, (DWORD)s, now, 1);
        }
        moving = 1;
    } else if (moving && now - lastMove > 300) {
        moving = 0;
        vib_collect(VEV_MOVE, 0, now, 0);        /* 停止 */
    }
}

void vib_poll_walk_stop(void)
{
    vib_poll_move();
}

/* ============================================================
 * v0.3 移植 90CN 生产版的三条字段通道（不依赖 hook，纯轮询只读）
 *   ① 释放技能   pl + 0x5DA0 上升沿        -> VEV_KILL(21)       【释放技能】滑块
 *   ② 评分点     score + 0xC0C 上升沿      -> VEV_KILLPOINT(12)
 *   ③ 破甲/凌空  vt[0xC54](pl) 取槽号, 再用 FN_SLOT_SCORE 取权重和
 *                                            -> VEV_ARMOR_BREAK(19) / VEV_AERIAL(18)
 * 语义与 90CN 完全一致（见 DfoVibration_90CN/DLL源码/prod/hooks_90cn.c）。
 * ============================================================ */
typedef int    (__attribute__((thiscall)) *FnVtSlot)(int thisptr);
typedef double (__attribute__((thiscall)) *FnGetSlot)(int thisptr, float slot, unsigned int idx);

static float slot_bits(int n)
{
    union { int i; float f; } u;
    u.i = n;
    return u.f;
}

static volatile LONG g_cntSkill = 0, g_cntKp = 0, g_cntArmor = 0, g_cntAerial = 0;
static DWORD g_skillLast = 0, g_kpLast = 0, g_kpTick = 0;
static LONG  g_armorLast = 0, g_aerialLast = 0;
static DWORD g_aaTick = 0;

void vib_poll_skill(void)
{
    DWORD pl, v, now;
    if (!g_ringReady) return;
    pl = vib_get_player();
    if (!pl) { g_skillLast = 0; return; }
    if (!mem_readable(pl + VX_PL_KILL_OFF, 4)) return;
    v = *(volatile DWORD *)(pl + VX_PL_KILL_OFF);
    if (v >= 0x7FFFFFFFu) return;                 /* 垃圾值 */
    if (v != g_skillLast) {
        if (v > g_skillLast) {                    /* 只认上升沿 = 一次施放 */
            now = GetTickCount();
            InterlockedIncrement(&g_cntSkill);
            vib_collect(VEV_KILL, 100, now, 1);
        }
        g_skillLast = v;
    }
}

void vib_poll_killpoint(void)
{
    DWORD score, now = GetTickCount(), v;
    if (!g_ringReady) return;
    if (now - g_kpTick < 100) return;             /* 慢变量，10Hz 足够 */
    g_kpTick = now;
    score = try_read_dword(VX_SCORE_PTR);
    if (!score || !mem_readable(score + VX_SCORE_KILLPOINT, 4)) { g_kpLast = 0; return; }
    v = *(volatile DWORD *)(score + VX_SCORE_KILLPOINT);
    if (v >= 100000000u) { g_kpLast = 0; return; }
    if (v != g_kpLast) {
        if (v > g_kpLast && g_kpLast != 0) {      /* 首帧只记基准 */
            InterlockedIncrement(&g_cntKp);
            vib_collect(VEV_KILLPOINT, v - g_kpLast, now, 1);
        }
        g_kpLast = v;
    }
}

void vib_poll_armor_aerial(void)
{
    DWORD pl, score, vt, fnaddr, now = GetTickCount();
    FnGetSlot fnSlot = (FnGetSlot)VX_FN_SLOT_SCORE;
    int slot;
    LONG armor, aerial;

    if (!g_ringReady) return;
    if (now - g_aaTick < 100) return;             /* 100ms：破甲/凌空是低频事件 */
    g_aaTick = now;

    pl = vib_get_player();
    score = try_read_dword(VX_SCORE_PTR);
    if (!pl || !score) return;
    if (!mem_readable(pl, 4)) return;
    vt = *(volatile DWORD *)pl;
    if (!vt || !mem_readable(vt + VX_VT_SLOT_OFF, 4)) return;
    fnaddr = *(volatile DWORD *)(vt + VX_VT_SLOT_OFF);
    if (!in_text(fnaddr)) return;                 /* 槽位不对 -> 静默跳过，不崩 */
    slot = ((FnVtSlot)fnaddr)((int)pl);
    if (slot < 0 || slot > 7) return;

    /* 权重位语义（90CN 实证）：4+5 = 破甲累积，10+14 = 凌空累积 */
    armor  = (LONG)(fnSlot((int)score, slot_bits(4),  (unsigned)slot)
                  + fnSlot((int)score, slot_bits(5),  (unsigned)slot));
    aerial = (LONG)(fnSlot((int)score, slot_bits(10), (unsigned)slot)
                  + fnSlot((int)score, slot_bits(14), (unsigned)slot));

    if (armor != g_armorLast) {
        LONG prev = g_armorLast;
        g_armorLast = armor;
        if (armor > prev && prev != 0) {
            InterlockedIncrement(&g_cntArmor);
            vib_collect(VEV_ARMOR_BREAK, (DWORD)(armor - prev), now, 1);
        }
    }
    if (aerial != g_aerialLast) {
        LONG prev = g_aerialLast;
        g_aerialLast = aerial;
        if (aerial > prev && prev != 0) {
            InterlockedIncrement(&g_cntAerial);
            vib_collect(VEV_AERIAL, (DWORD)(aerial - prev), now, 1);
        }
    }
}

void vib_poll_fields(void)
{
    vib_poll_skill();
    vib_poll_killpoint();
    vib_poll_armor_aerial();
}

/* 诊断计数 (dfovib 心跳用) */
void vib_get_counts(LONG *font, LONG *shake, LONG *die, LONG *walk)
{
    *font = s_cntFont; *shake = s_cntShake; *die = s_cntDie; *walk = s_cntWalk;
}

void vib_get_counts_fields(LONG *skill, LONG *kp, LONG *armor, LONG *aerial)
{
    *skill = g_cntSkill; *kp = g_cntKp; *armor = g_cntArmor; *aerial = g_cntAerial;
}

/* ============================================================
 * 评分等级轮询（RATING / RANKING 通道）
 * 对标 90US：US 侧最高频事件就是 VEV_RATING。90CN 生产版同款实现。
 * 链路：评分对象全局 -> FN_SCORE_DMG(score) 取当前伤害 -> FN_RANK_LEVEL(score,dmg) 取等级
 * 等级语义：0~8，越小越好（0=SSS，8=最低）。只在等级变化时发事件。
 * ============================================================ */
typedef int (__attribute__((thiscall)) *FnGetDmg)(int thisptr);
typedef int (__attribute__((thiscall)) *FnGetRank)(int thisptr, int dmg);

static volatile LONG g_rankLast = -1;
static DWORD         g_rankTick = 0;
static LONG          g_cntRank = 0;

static DWORD try_read_dword(DWORD addr)
{
    if (!mem_readable(addr, 4)) return 0;
    return *(volatile DWORD *)addr;
}

void vib_poll_rank(void)
{
    DWORD now = GetTickCount();
    DWORD obj;
    FnGetDmg fnDmg = (FnGetDmg)VX_FN_SCORE_DMG;
    FnGetRank fnRank = (FnGetRank)VX_FN_RANK_LEVEL;
    int dmg, r;

    if (!g_ringReady) return;
    if (now - g_rankTick < 50) return;       /* 50ms 节流：等级是慢变量，无需 6ms */
    g_rankTick = now;

    obj = try_read_dword(VX_SCORE_PTR);
    if (!obj || !mem_readable(obj, 0x100)) return;

    dmg = fnDmg((int)obj);
    r = fnRank((int)obj, dmg);
    if (r < 0 || r > 8) return;
    if ((LONG)r == g_rankLast) return;
    g_rankLast = (LONG)r;
    InterlockedIncrement(&g_cntRank);
    vib_collect(VEV_RANKING, (DWORD)r, now, 1);
}

void vib_get_counts_ex(LONG *rank)
{
    *rank = g_cntRank;
}
