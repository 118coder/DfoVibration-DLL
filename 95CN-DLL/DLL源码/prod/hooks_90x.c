/* ============================================================
 * 90 系新版 (90CNX / 95CN) hook 引擎 + 事件分发
 *                     —— 90JP 对标修补版 (v1.0-jpalign)
 * 通道（以 90JP 最终实现为黄金标准）:
 *   0 FONT        飘字 initializer -> 6 位单一主分类 -> 6ms 冲刷 -> VEV_FONT(10)
 *   1 SHAKE_CONV  相机震动汇聚     -> Camera.Event 选择镜头输出
 *   2 DIE_MONSTER 通知 0x26        -> VEV_TARGET_DIE(2) 每次通知一次
 *   3 USER_POS    通知 0x16        -> VEV_MOVE(23)
 *   4 SEASON      赛季额外震屏     -> VEV_KILL(21) (振幅*25 截断 100)
 *   5 SHAKE_SCREEN [shake screen]  -> 90JP 零发射, 仅日志
 *   6 CAM_SETTER  相机直接写       -> 90JP 发布版不装, 仅诊断日志
 * 安全: 字节签名门禁 + hookLen 指令边界 + rel32 序言拒绝 + 四跳裸调守卫
 * ============================================================ */
#include <windows.h>
#include <stdio.h>
#include <string.h>
#include <math.h>
#include "hooks_90x.h"
#include "vib_90x_addrs.h"
#include "vib_protocol.h"

extern void vib_stub_0(void), vib_stub_1(void), vib_stub_2(void), vib_stub_3(void),
             vib_stub_4(void), vib_stub_5(void), vib_stub_6(void);

void *vib_tramp_0, *vib_tramp_1, *vib_tramp_2, *vib_tramp_3,
     *vib_tramp_4, *vib_tramp_5, *vib_tramp_6;

extern void vib_collect(int type, DWORD strength, DWORD tick, DWORD count);
extern volatile int g_ringReady;
extern void dll_log2(const char *fmt, ...);

/* ---- 90JP 对标配置开关（默认 = 90JP 发布版行为）---- */
int g_cameraEvent = 22;
int  g_vxDiag = 0;
int  g_vxLegacyShake = 0;
int  g_vxFinalKill = 0;      /* BOSS 信号默认不接（用户决策） */
int  g_vxAerial = 0;         /* 90JP 停发 VEV_AERIAL */
int  g_vxSelfStateFilt = 0;  /* retaddr 等价未定位，默认不启用 */
DWORD g_vxSelfStateRet = 0;
volatile DWORD g_vibFontRet = 0;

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

/* 是否落在主模块映射内且可读（用于虚调用目标守卫） */
static int in_module(DWORD addr)
{
    MEMORY_BASIC_INFORMATION mbi;
    DWORD base = (DWORD)GetModuleHandleA(NULL);
    if (!addr || !base) return 0;
    if (VirtualQuery((const void *)addr, &mbi, sizeof(mbi)) == 0) return 0;
    if (mbi.State != MEM_COMMIT) return 0;
    if (mbi.Protect & (PAGE_NOACCESS | PAGE_GUARD)) return 0;
    return (DWORD)mbi.AllocationBase == base;
}

static DWORD try_read_dword(DWORD addr)
{
    if (!mem_readable(addr, 4)) return 0;
    return *(volatile DWORD *)addr;
}

/* 90JP v1.9.1 jp_func_entry_ok 同款: 直接看首字节, "页可执行"判据无效
 * (镜像几乎整段 X, CC 填充也在 X 段内)。 */
static int func_entry_ok(DWORD fn)
{
    DWORD w;
    BYTE b0, b1, b2;
    if (!fn || fn == 0xFFFFFFFFu || (fn & 3u)) return 0;
    if (!mem_readable(fn, 4)) return 0;
    w = *(volatile DWORD *)fn;
    b0 = (BYTE)w; b1 = (BYTE)(w >> 8); b2 = (BYTE)(w >> 16);
    if (b0 == 0xCC || b0 == 0x00 || b0 == 0x90) return 0;   /* CC 填充 = 崩溃签名 */
    if (b0 == b1 && b1 == b2) return 0;                     /* 连续三字节同值 */
    if (b0 == 0x55 && b1 == 0x8B && b2 == 0xEC) return 1;
    if (b0 == 0x8B && b1 == 0xFF) return 1;
    switch (b0) {
    case 0x56: case 0x57: case 0x53: case 0x51:
    case 0x6A: case 0x68: case 0x83: case 0x81:
    case 0x8B: case 0x8D: case 0x8A:
    case 0xB8: case 0xB9: case 0xBA: case 0xBB:
    case 0x33: case 0x0F: case 0xE9: case 0xFF:
        return 1;
    default: return 0;
    }
}

/* ---------------- insn_len（90CN 四轮实测版，含 SIB 修复） ----------------
 * 只用于运行时"算到 >=5 的指令边界"。90JP 教训: 不能信它判所有 opcode,
 * 所以另由 work/audit_hooklen.py 用 capstone 离线审计本版 7 个 hookLen。 */
static int insn_len(BYTE *p)
{
    BYTE op = p[0];
    switch (op) {
    case 0x90: case 0xC3: case 0xCC: case 0xF4:
    case 0xF5: case 0xF8: case 0xF9: case 0xFA: case 0xFB: return 1;
    case 0xC2: return 3;
    case 0x50: case 0x51: case 0x52: case 0x53: case 0x54:
    case 0x55: case 0x56: case 0x57:
    case 0x58: case 0x59: case 0x5A: case 0x5B: case 0x5C:
    case 0x5D: case 0x5E: case 0x5F:
    case 0x40: case 0x41: case 0x42: case 0x43: case 0x44:
    case 0x45: case 0x46: case 0x47: case 0x48: case 0x49:
    case 0x4A: case 0x4B: case 0x4C: case 0x4D: case 0x4E: case 0x4F: return 1;
    case 0x6A: return 2;
    case 0x68: return 5;
    case 0xE9: case 0xE8: return 5;
    case 0xEB: return 2;
    case 0x0F: return (p[1] & 0xF0) == 0x80 ? 6 : 2;
    case 0x66: case 0x67: case 0xF3: case 0xF2: case 0x2E:
    case 0x36: case 0x3E: case 0x26: case 0x64: case 0x65:
        return 1 + insn_len(p + 1);
    case 0xB0: case 0xB1: case 0xB2: case 0xB3: case 0xB4:
    case 0xB5: case 0xB6: case 0xB7: return 2;
    case 0xB8: case 0xB9: case 0xBA: case 0xBB: case 0xBC:
    case 0xBD: case 0xBE: case 0xBF: return 5;
    case 0xC7: {
        BYTE m = p[1];
        if ((m & 0xC0) == 0xC0) return 6;
        if ((m & 0x07) == 0x05) return 10;
        if ((m & 0xC0) == 0x40) return 7;
        if ((m & 0xC0) == 0x80) return 10;
        if ((m & 0x07) == 0x04) return 7;
        return 6;
    }
    case 0x83: {
        BYTE m = p[1];
        if ((m & 0xC0) == 0xC0) return 3;
        if ((m & 0x07) == 0x05) return 7;
        if ((m & 0xC0) == 0x40) return 4;
        if ((m & 0xC0) == 0x80) return 7;
        return 3;
    }
    case 0x81: {
        BYTE m = p[1];
        if ((m & 0xC0) == 0xC0) return 6;
        if ((m & 0x07) == 0x05) return 10;
        if ((m & 0xC0) == 0x40) return 7;
        if ((m & 0xC0) == 0x80) return 10;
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
        BYTE m = p[1];
        if ((m & 0xC0) == 0xC0) return 2;
        if ((m & 0x07) == 0x04) {
            BYTE sib = p[2];
            if ((m & 0xC0) == 0x00 && (sib & 0x07) == 0x05) return 7;
            if ((m & 0xC0) == 0x40) return 4;
            if ((m & 0xC0) == 0x80) return 7;
            return 3;
        }
        if ((m & 0x07) == 0x05) return 6;
        if ((m & 0xC0) == 0x40) return 3;
        if ((m & 0xC0) == 0x80) return 6;
        return 2;
    }
    case 0xA1: case 0xA3: return 5;
    case 0x70: case 0x71: case 0x72: case 0x73: case 0x74:
    case 0x75: case 0x76: case 0x77: case 0x78: case 0x79:
    case 0x7A: case 0x7B: case 0x7C: case 0x7D: case 0x7E: case 0x7F:
    case 0xE1: case 0xE2: case 0xE3: return 2;
    case 0x80: {
        BYTE m = p[1];
        if ((m & 0xC0) == 0xC0) return 3;
        if ((m & 0x07) == 0x05) return 7;
        if ((m & 0xC0) == 0x40) return 4;
        if ((m & 0xC0) == 0x80) return 7;
        return 3;
    }
    default: return -1;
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

/* 序言含 rel32 分支(FF 15/call [imm32] 除外)必须在 trampoline 里重定位,
 * 本版统一拒绝——7 个 hook 的序言均无 rel32。90JP idx10 崩过一次, 宁拒勿错。 */
static int has_rel32_branch(DWORD ea, int len)
{
    int i;
    BYTE *p = (BYTE *)ea;
    for (i = 0; i < len - 1; i++) {
        if (p[i] == 0xE8 || p[i] == 0xE9 || p[i] == 0xEB) return 1;
        if (p[i] == 0x0F && i + 1 < len && (p[i+1] & 0xF0) == 0x80) return 1;
        if (p[i] == 0xFF && i + 1 < len && ((p[i+1] >> 3) & 7) == 2) {
            BYTE m = p[i+1];
            if ((m & 0xC0) != 0xC0) return 1;  /* FF /2 相对 call */
        }
    }
    return 0;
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
    (void *)vib_stub_0, (void *)vib_stub_1, (void *)vib_stub_2,
    (void *)vib_stub_3, (void *)vib_stub_4, (void *)vib_stub_5,
    (void *)vib_stub_6
};
static void **const s_trampVars[VIB_MAX_HOOKS] = {
    &vib_tramp_0, &vib_tramp_1, &vib_tramp_2, &vib_tramp_3,
    &vib_tramp_4, &vib_tramp_5, &vib_tramp_6
};

/* targets[] 用 **固定槽位** 语义: targets[i] 对应 stub i, 0 = 本槽不装。
 * ★不能压缩数组——否则跳过后继钩子会串到别的 stub(90JP v0.9k 教训)。 */
int hooks_install(const DWORD *targets, int count)
{
    int i, ok = 0;
    int base = 0;

    if (count > VIB_MAX_HOOKS) count = VIB_MAX_HOOKS;
    if (count <= 0) return 0;
    g_hookCount = VIB_MAX_HOOKS;

    for (i = 0; i < count; i++) {
        HookCtx *h = &g_hooks[i];
        DWORD target = targets[i];
        BYTE b0;
        int len;

        h->target = 0;
        h->installed = 0;
        if (!target) continue;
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
            dll_log2("HOOK [%d] 0x%08X 已存在跳转补丁, 跳过", base + i, target);
            continue;
        }
        len = calc_hook_len(target);
        if (len < 5 || len > 16) {
            dll_log2("HOOK [%d] 0x%08X hookLen=%d 异常, 拒绝", base + i, target, len);
            continue;
        }
        if (has_rel32_branch(target, len)) {
            dll_log2("HOOK [%d] 0x%08X 序言含 rel32 分支, 拒绝(需重定位)", base + i, target);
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

/* ============================================================
 * FONT —— 90JP 单一主分类 + 6ms 聚合冲刷
 * 0x40 = dstr 文本位，不参与分类；自身状态流按 retaddr 整条丢弃
 * (本版等价 retaddr 未定位, g_vxSelfStateFilt 默认 0)
 * ============================================================ */
static volatile LONG s_cntFont = 0, s_cntShake = 0, s_cntDie = 0, s_cntWalk = 0;
static volatile LONG s_cntSeason = 0, s_cntCam = 0, s_cntScreen = 0;
static volatile LONG s_fcnt[6];
static const DWORD FONT_PRIO[6] = {
    VX_FONT_BIT_DOT, VX_FONT_BIT_SPC, VX_FONT_BIT_STATE,
    VX_FONT_BIT_FX, VX_FONT_BIT_HIT, VX_FONT_BIT_HURT
};

void vib_flush_font(void)
{
    int i;
    DWORD now = GetTickCount();
    if (!g_ringReady) return;
    for (i = 0; i < 6; i++) {
        LONG n = InterlockedExchange(&s_fcnt[i], 0);
        if (n > 0)
            vib_collect(VEV_FONT, FONT_PRIO[i], now, (DWORD)n);
    }
}

void __cdecl vib_dispatch_font_hit(void *obj, DWORD a2, DWORD a3, DWORD a4,
                                   DWORD a5, DWORD a6, int type)
{
    int i;
    DWORD ret;
    (void)obj; (void)a2; (void)a3; (void)a4; (void)a5; (void)type;
    InterlockedIncrement(&s_cntFont);
    if (!g_ringReady) return;
    ret = g_vibFontRet;
    if (g_vxSelfStateFilt && g_vxSelfStateRet && ret == g_vxSelfStateRet) return;
    for (i = 0; i < 6; i++) {
        if (a6 & FONT_PRIO[i]) {          /* 单一主分类：只计优先级最高的一支 */
            InterlockedIncrement(&s_fcnt[i]);
            return;
        }
    }
}

void __cdecl vib_dispatch_shake(void *obj, DWORD strength_bits, DWORD time_ms,
                                DWORD retaddr, DWORD enable, DWORD layer, DWORD overrideFlag)
{
    DWORD mode, now, strength;
    static volatile LONG last;
    LONG previous;
    float f;
    (void)retaddr;
    InterlockedIncrement(&s_cntShake);
    if (!g_ringReady || !g_cameraEvent || !obj || !(BYTE)enable) return;
    /* 仲裁中已有模式时只更新优先级/计时器，不重新提交振幅。 */
    if ((BYTE)layer && !(BYTE)overrideFlag) {
        DWORD addr = (DWORD)obj + VX_SHAKE_FIELD_OFF + 4;
        if (addr < (DWORD)obj || !mem_readable(addr, 4)) return;
        memcpy(&mode, (void *)addr, 4);
        if (mode) return;
    }
    memcpy(&f, &strength_bits, 4);
    if (!(f > 0 && f <= 16) || !time_ms || time_ms > 3000) return;
    strength = f >= 1 ? 100 : (DWORD)(f * 100 + 0.5f);
    if (strength < 5) strength = 5;
    now = GetTickCount();
    previous = InterlockedCompareExchange(&last, 0, 0);
    if ((previous && now - (DWORD)previous < 60) ||
        InterlockedCompareExchange(&last, (LONG)now, previous) != previous) return;
    if (g_cameraEvent == 21) vib_collect(VEV_KILL, 1, now, 1);
    else vib_collect(g_cameraEvent, strength, now, time_ms);
}

void __cdecl vib_dispatch_die(void *obj, int type)
{
    (void)obj; (void)type;
    InterlockedIncrement(&s_cntDie);
    if (!g_ringReady) return;
    /* 通知 38 的接收器不是怪物对象，玩家访问器也是函数而非指针变量。
     * 按通知计数，避免拿接收器的无关字段过滤真实事件。 */
    vib_collect(VEV_TARGET_DIE, 100, GetTickCount(), 1);
}

void __cdecl vib_dispatch_walk(void *obj, int type)
{
    (void)obj; (void)type;
    InterlockedIncrement(&s_cntWalk);
}

void __cdecl vib_dispatch_season_shake(void *obj, DWORD amp, DWORD dur, DWORD retaddr)
{
    DWORD s100;
    (void)retaddr;
    InterlockedIncrement(&s_cntSeason);
    if (!g_ringReady) return;
    s100 = amp * 25;               /* 90JP: 原生振幅 4 -> 100 */
    if (s100 > 100) s100 = 100;
    if (s100 == 0) return;
    if (g_vxDiag)
        dll_log2("[SHK] season scene=%08X amp=%lu dur=%lums -> KILL(21)",
                 (unsigned long)(ULONG_PTR)obj, (unsigned long)amp, (unsigned long)dur);
    vib_collect(VEV_KILL, 1, GetTickCount(), 1);
}

void __cdecl vib_dispatch_shake_screen(void *obj, DWORD strength_bits, DWORD time_ms, DWORD retaddr)
{
    (void)obj; (void)strength_bits; (void)time_ms; (void)retaddr;
    InterlockedIncrement(&s_cntScreen);   /* 90JP 零发射, 仅计数 */
}

void __cdecl vib_dispatch_cam_setter(void *obj, DWORD flag, DWORD strength_bits)
{
    InterlockedIncrement(&s_cntCam);
    if (g_vxDiag)
        dll_log2("[SHK] i6 cam=%08X flag=%02X str=%08X (log-only)",
                 (unsigned long)(ULONG_PTR)obj, (unsigned)flag, (unsigned)strength_bits);
}

/* ============================================================
 * 移动轮询（对标 90JP poll_move: 0x042F32D0 +4/+8, 40ms 合并/300ms 停）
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
    if (!(x == x) || !(y == y)) return;
    if (x < -100000.0f || x > 100000.0f) return;
    if (y < -100000.0f || y > 100000.0f) return;
    if (!have) { lx = x; ly = y; have = 1; return; }
    dx = x - lx; dy = y - ly;
    lx = x; ly = y;
    d2 = dx * dx + dy * dy;
    if (d2 > 1e-6f && d2 < 250000.0f) {
        lastMove = now;
        if (now - lastEmit >= 40) {          /* 90JP: 40ms 合并 */
            int s;
            float d = sqrtf(d2);
            s = 40 + (int)(d * 220.0f);
            if (s > 100) s = 100;
            if (s < 30) s = 30;
            lastEmit = now;
            vib_collect(VEV_MOVE, (DWORD)s, now, 0);
        }
        moving = 1;
    } else if (moving && now - lastMove > 300) {
        moving = 0;
        vib_collect(VEV_MOVE, 0, now, 0);
    }
}
void vib_poll_walk_stop(void) { vib_poll_move(); }

/* ============================================================
 * 裸调游戏函数安全门禁 —— 90JP v1.8.2/v1.9.1 四跳方案
 * rank_dmg 内部无条件虚调用 [player]->vt->[vt+VSLOT] -> call,
 * 半初始化态会跳进 CC 填充区 = 0xC0000005。
 * ============================================================ */
#define VX_RANKVAL_TTL_MS 500
static DWORD s_valObj, s_valVt, s_valFn, s_valTick;
static DWORD s_skipReason, s_skipCount, s_badPl, s_badVt, s_badFn, s_badFnBytes;

/* 序言门禁: 每 10s 复检, 失败永久禁用（与 90JP 同） */
static int rank_verify_gates(void)
{
    static const BYTE sigDmg[10]  = VX_SCORE_DMG_SIG10;
    static const BYTE sigLvl[10]  = VX_RANK_LEVEL_SIG10;
    static const BYTE sigSlot[10] = VX_SLOT_SCORE_SIG10;
    static const BYTE sigAcc[12]  = VX_PLAYER_ACC_SIG12;
    if (memcmp((void *)VX_FN_SCORE_DMG, sigDmg, 10)  != 0) return -1;
    if (memcmp((void *)VX_FN_RANK_LEVEL, sigLvl, 10) != 0) return -1;
    if (memcmp((void *)VX_FN_SLOT_SCORE, sigSlot, 10) != 0) return -1;
    if (memcmp((void *)VX_PLAYER_ACC, sigAcc, 12)    != 0) return -1;
    return 1;
}

static int chain_ok(DWORD pl, DWORD vt, DWORD fn)
{
    if (!pl || pl == 0xFFFFFFFFu || (pl & 3u) || !mem_readable(pl, 4)) {
        s_skipReason = 1; return 0;
    }
    if (!vt || (vt & 3u) || !mem_readable(vt + VX_RANKDMG_VSLOT, 4)) {
        s_skipReason = 2; return 0;
    }
    if (!func_entry_ok(try_read_dword(vt))) {   /* ②b vtable 第 0 槽也像函数 */
        s_skipReason = 5; return 0;
    }
    if (!in_module(fn)) { s_skipReason = 3; return 0; }
    if (!func_entry_ok(fn)) { s_skipReason = 4; return 0; }
    return 1;
}

typedef int (__attribute__((thiscall)) *FnGetDmg)(int thisptr);
typedef int (__attribute__((thiscall)) *FnGetRank)(int thisptr, int dmg);
/* slot_score(this, slot, idx)：第 2 参是**整数槽号**、第 3 参是**命中类别**，
 * 返回值是 float(ST0)。签名依据（90CNX 0x028B2140 逐指令）：
 *   028B2143 mov edx,[ebp+8]      → slot 按整数读
 *   028B2165 cmp edx,0x11 / jb    → slot<0x11，否则调 0x3E738B1(CRT 非法参数)
 *   028B215B cmp eax,8  / jb      → idx<8
 *   尾 C2 08 00                   → 被调方弹 2 个栈参
 * 旧签名第 2 参写成 float，实际传进去的是 4.0f 的位模式 0x40800000，
 * 必触发非法参数处理器。 */
typedef float (__attribute__((thiscall)) *FnGetSlot)(int thisptr, int slot, unsigned idx);

static int rank_dmg_safe(int obj, int *out)
{
    FnGetDmg fnDmg = (FnGetDmg)VX_FN_SCORE_DMG;
    DWORD pl, vt, fn, now;
    if (out) *out = 0;
    pl = ((FnPlayerAcc)VX_PLAYER_ACC)();
    if (!pl) return 0;
    vt = try_read_dword(pl);
    if (!vt) return 0;
    fn = try_read_dword(vt + VX_RANKDMG_VSLOT);
    if (!fn) return 0;
    now = GetTickCount();
    if (pl != s_valObj || vt != s_valVt || fn != s_valFn ||
        now - s_valTick > VX_RANKVAL_TTL_MS) {
        if (!chain_ok(pl, vt, fn)) {
            s_skipCount++;
            s_badPl = pl; s_badVt = vt; s_badFn = fn;
            s_badFnBytes = mem_readable(fn, 4) ? *(volatile DWORD *)fn : 0;
            return 0;
        }
        s_valObj = pl; s_valVt = vt; s_valFn = fn; s_valTick = now;
    }
    if (out) *out = fnDmg(obj);
    return 1;
}

static int g_gatesVerified = 0;   /* 0=未验 1=通过 -1=永久禁用 */
static DWORD s_gateRecheck;

static int gates_ok(void)
{
    if (g_gatesVerified < 0) return 0;
    if (!g_gatesVerified) {
        g_gatesVerified = rank_verify_gates();
        if (g_gatesVerified < 0)
            dll_log2("[RANK] gate FAIL (prologue mismatch), poll disabled");
        return g_gatesVerified > 0;
    }
    if (GetTickCount() - s_gateRecheck > 10000) {
        s_gateRecheck = GetTickCount();
        if (rank_verify_gates() < 0) {
            g_gatesVerified = -1;
            dll_log2("[RANK] gate 复检 FAIL -> 永久禁用评分读取");
            return 0;
        }
    }
    return 1;
}

static volatile LONG g_rankLast = -1;
static DWORD g_rankTick = 0;
static LONG g_cntRank = 0;

void vib_poll_rank(void)
{
    DWORD now = GetTickCount(), obj;
    FnGetRank fnRank = (FnGetRank)VX_FN_RANK_LEVEL;
    int dmg = 0, r;
    static DWORD s_skipLogged;

    if (!g_ringReady || !gates_ok()) return;
    if (now - g_rankTick < 50) return;
    g_rankTick = now;

    obj = try_read_dword(VX_SCORE_PTR);
    if (!obj || obj == 0xFFFFFFFFu ||
        !mem_readable(obj + VX_SCORE_DMG_FIELD, 4) ||
        !mem_readable(obj + VX_SCORE_KILLPOINT, 4) ||
        !mem_readable(obj + VX_SCORE_FIELD_C10, 4)) return;

    if (!rank_dmg_safe((int)obj, &dmg)) {
        if (now - s_skipLogged > 5000) {
            s_skipLogged = now;
            dll_log2("[RANK] skip reason=%lu obj=%08X pl=%08X vt=%08X fn=%08X fnb=%08X n=%lu",
                     (unsigned long)s_skipReason, (unsigned)obj,
                     (unsigned)s_badPl, (unsigned)s_badVt, (unsigned)s_badFn,
                     (unsigned)s_badFnBytes, (unsigned long)s_skipCount);
        }
        return;
    }
    /* 分母没就位（进图首帧 / 空房间）时 rank_level 必返 8=**F**，这不是真实评级。
     * 直接跳过并清基线，避免"进图先白震一下 F"，也避免跨局首帧同档被 g_rankLast 吞掉。 */
    {
        volatile DWORD *pden = (volatile DWORD *)(obj + VX_SCORE_DMG_FIELD);
        if ((LONG)*pden <= 0) { g_rankLast = -1; return; }
    }

    /* ★ 2026-12-09 修正（宿主契约）：VEV_RANKING.strength = 客户端原生等级 0..8，
     *   **0 = SSS 最好，8 = F 最差**，直传、不做反序。
     *   旧版写 `disp = (r>=6)?2:(8-r)` 属 S4A21 踩过的坑：把 SSS(0) 投成 8，
     *   宿主于是把 SSS 显示成"等级 8(特殊动作)"，方向整个反过来，且 6/8 被并成 2。
     *   宿主侧证据：src/vibration/mod.rs:458 `store(ev.strength.min(8))` 原样存；
     *   UI 侧 src/gui/vibration_page/page.rs:1094 只是调试标签（rl>=8 → 特殊动作）。
     *   注意：宿主该标签把 rl<2 落到"暂无评分事件"，属**宿主显示侧**待修分支，
     *   与本 DLL 契约无关，不要为了迁就标签再去反序。 */
    r = fnRank((int)obj, dmg);             /* rank_level 纯计算, 可安全直调 */
    if (r < 0 || r > 8) return;
    if ((LONG)r == g_rankLast) return;
    g_rankLast = (LONG)r;
    g_cntRank++;
    {
        DWORD disp = (DWORD)r;             /* 0=SSS … 8=F，原样发 */
        vib_collect(VEV_RANKING, disp, now, 1);
        if (g_vxDiag)
            dll_log2("[RANK] lvl=%d disp=%lu obj=%08X", r, (unsigned long)disp, obj);
    }
}

/* ---------------- 释放技能 / 评分点 / 槽评分 ---------------- */
static volatile LONG g_cntSkill = 0, g_cntKp = 0, g_cntArmor = 0, g_cntAerial = 0;
static DWORD g_skillLast = 0, g_kpLast = 0, g_kpTick = 0;
static LONG  g_armorLast = 0, g_aerialLast = 0;
static DWORD g_aaTick = 0;

void vib_poll_skill(void)
{
    DWORD pl, v, now;
    if (!g_ringReady || !gates_ok()) return;
    pl = vib_get_player();
    if (!pl) { g_skillLast = 0; return; }
    if (!mem_readable(pl + VX_PL_KILL_OFF, 4)) return;
    v = *(volatile DWORD *)(pl + VX_PL_KILL_OFF);
    if (v >= 0x7FFFFFFFu) return;
    if (v != g_skillLast) {
        if (v > g_skillLast) {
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
    if (!g_ringReady || !gates_ok()) return;
    if (now - g_kpTick < 100) return;
    g_kpTick = now;
    score = try_read_dword(VX_SCORE_PTR);
    if (!score || !mem_readable(score + VX_SCORE_KILLPOINT, 4)) { g_kpLast = 0; return; }
    v = *(volatile DWORD *)(score + VX_SCORE_KILLPOINT);
    if (v >= 100000000u) { g_kpLast = 0; return; }
    if (v != g_kpLast) {
        if (v > g_kpLast) {          /* 90JP: 任意正增量(含从 0)都发 */
            InterlockedIncrement(&g_cntKp);
            vib_collect(VEV_KILLPOINT, v - g_kpLast, now, 1);
        }
        g_kpLast = v;
    }
}

/* ------------------------------------------------------------
 * 槽评分取参修正（2026-12-09 静态逆向实证，90CNX/95CN 同构）
 *
 * 三个错位一次性修掉：
 *   ① 第 2 参 slot：旧实现传 slot_bits(4)=4.0f 位模式 0x40800000，
 *      EXE 按整数比较 `cmp edx,0x11; jb` → 必走 CRT 非法参数
 *      (0x3E738B1 → RaiseException 0xC0000417)。必须传整数 4/5/10/14。
 *   ② 第 3 参 idx：旧实现传 VX_VT_SLOT_OFF(0xC54) 取到的"对象槽位号"，
 *      而 slot_score 的 idx 是"命中类别"，与 score_dmg 内部**同一虚槽**
 *      (90CNX 0x028B35C7 `mov eax,[edx+0xC80]`／95CN `[edx+0xD60]`)。
 *   ③ 门禁：旧代码只校验数组里的 4/5/10/14（恒真），不校验实参。
 *      现在常量编译期已定，运行期只校验 idx(0..7)，并保留越界日志。
 * ------------------------------------------------------------ */
static const unsigned s_slotConst[4] = { 4u, 5u, 10u, 14u };

/* 命中类别 getter：取 player->vt->[VX_RANKDMG_VSLOT]，四跳守卫 + 500ms 缓存。
 * 与 rank_dmg_safe() 完全同一套门禁，避免半初始化态跳进 CC 填充区。 */
static int hit_idx_safe(DWORD pl, int *out)
{
    static DWORD s_idxObj, s_idxFn, s_idxTick;
    static int   s_idxVal = -1;
    DWORD vt, fn, now = GetTickCount();
    int r;
    if (out) *out = -1;
    if (!pl || (pl & 3u) || !mem_readable(pl, 4)) return 0;
    vt = try_read_dword(pl);
    if (!vt || (vt & 3u) || !mem_readable(vt + VX_RANKDMG_VSLOT, 4)) return 0;
    fn = try_read_dword(vt + VX_RANKDMG_VSLOT);
    if (!in_module(fn) || !func_entry_ok(fn)) return 0;
    if (pl == s_idxObj && fn == s_idxFn && s_idxVal >= 0 &&
        now - s_idxTick < VX_RANKVAL_TTL_MS) {
        if (out) *out = s_idxVal;
        return 1;
    }
    r = ((int (__attribute__((thiscall)) *)(int))fn)((int)pl);
    if (r < 0 || r > 7) return 0;          /* 值域外一律丢弃，防 CRT 非法参数 */
    s_idxObj = pl; s_idxFn = fn; s_idxVal = r; s_idxTick = now;
    if (out) *out = r;
    return 1;
}

void vib_poll_armor_aerial(void)
{
    DWORD pl, score, now = GetTickCount();
    FnGetSlot fnSlot = (FnGetSlot)VX_FN_SLOT_SCORE;
    int idx = -1, k;
    LONG armor, aerial;

    if (!g_ringReady || !gates_ok()) return;
    if (now - g_aaTick < 100) return;
    g_aaTick = now;
    for (k = 0; k < 4; k++) {
        if (s_slotConst[k] >= 0x11u) {
            dll_log2("[SLOT] 常量槽位 %u 越界(须 <0x11), 跳过槽评分", s_slotConst[k]);
            return;
        }
    }
    pl = vib_get_player();
    score = try_read_dword(VX_SCORE_PTR);
    if (!pl || !score) return;
    if (!hit_idx_safe(pl, &idx)) return;

    armor  = (LONG)(fnSlot((int)score, (int)s_slotConst[0], (unsigned)idx)
                  + fnSlot((int)score, (int)s_slotConst[1], (unsigned)idx));
    aerial = (LONG)(fnSlot((int)score, (int)s_slotConst[2], (unsigned)idx)
                  + fnSlot((int)score, (int)s_slotConst[3], (unsigned)idx));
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
            /* 90JP v1.2.2 停发 VEV_AERIAL(18) —— 留档只在 ini 打开时恢复 */
            if (g_vxAerial) {
                InterlockedIncrement(&g_cntAerial);
                vib_collect(VEV_AERIAL, (DWORD)(aerial - prev), now, 1);
            }
        }
    }
}

void vib_poll_fields(void)
{
    vib_poll_skill();
    vib_poll_killpoint();
    vib_poll_armor_aerial();
}

void vib_get_counts(LONG *font, LONG *shake, LONG *die, LONG *walk)
{
    *font = s_cntFont; *shake = s_cntShake; *die = s_cntDie; *walk = s_cntWalk;
}
void vib_get_counts_ex(LONG *rank) { *rank = g_cntRank; }
void vib_get_counts_fields(LONG *skill, LONG *kp, LONG *armor, LONG *aerial)
{
    *skill = g_cntSkill; *kp = g_cntKp; *armor = g_cntArmor; *aerial = g_cntAerial;
}
void vib_get_counts_new(LONG *season, LONG *cam, LONG *screen)
{
    *season = s_cntSeason; *cam = s_cntCam; *screen = s_cntScreen;
}
