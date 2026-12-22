/* ============================================================
 * hooks.c —— inline hook 引擎 + 事件源  (S4A21 R2)
 * ------------------------------------------------------------
 * 设计约束(改代码前先读):
 *   1. 本文件的回调跑在【游戏线程】。只许: 定长运算 + 一两次内存读 + 一次环写入。
 *      禁止: Sleep / 文件 I/O / 锁 / 分配 / 调游戏函数(除 trampoline 外)。
 *   2. 事件在回调里【直接入环】, 不攒 pending、不靠轮询冲刷。
 *      旧版用 g_pend_* + 6ms 轮询, 会把 6ms 内的多次命中合并成一次,
 *      并且时间戳变成"轮询时刻"而不是"事件时刻" —— 手感就毁在这里。
 *   3. 地址全在 s4a21_addrs.h, 本文件不写裸地址。
 *   4. 命中点必须落在完整指令边界; 每条锚点在表里显式写明钩长与需重定位的相对位移。
 * ============================================================ */
#include <windows.h>
#include <string.h>
#include "hooks.h"
#include "common/vib_protocol.h"

/* ---- 探针序号必须与 hooks_asm.s 里写死的数字一致 ---- */
_Static_assert(PB_HIT == 0 && PB_BACK == 1 && PB_DIE == 2 && PB_RANK == 3 &&
               PB_HP == 4 && PB_MOVE == 5 && PB_STARTMAP == 6 &&
               PB_SHAKE == 7 && PB_DSTR == 8 && PB_FONT == 9,
               "探针序号变了: 必须同步修改 hooks_asm.s 里的索引常量");

/* ---- 汇编桩(定义在 hooks_asm.s) ---- */
extern void vib_pstub_hit(void);
extern void vib_pstub_back(void);
extern void vib_pstub_die(void);
extern void vib_pstub_rank(void);
extern void vib_pstub_hp(void);
extern void vib_pstub_move(void);
extern void vib_pstub_startmap(void);
extern void vib_pstub_shake(void);
extern void vib_pstub_dstr(void);
extern void vib_pstub_font(void);

/* ---- 每个探针的原函数副本入口(trampoline), asm 侧按下标取用 ---- */
void *g_tramp[PB_COUNT];

/* ============================================================
 * 运行时状态(全部集中在这里, 不散落)
 * ============================================================ */
static DWORD  g_base = 0;                 /* 客户端模块基址 */

typedef struct {
    DWORD  target;                        /* 运行期地址 */
    BYTE   len;                           /* 钩长 */
    BYTE   orig[16];                       /* 原字节 */
    int    installed;
} HookSlot;

static HookSlot g_slot[PB_COUNT];

/* 计数器: 只给心跳日志用 */
static volatile LONG g_cnt_hit, g_cnt_hit_self, g_cnt_back, g_cnt_die,
                     g_cnt_rank, g_cnt_hp, g_cnt_move, g_cnt_shake, g_cnt_dstr,
                     g_cnt_font;
static volatile LONG g_emitted;

/* 本机角色名缓存(用于判定"这一下是不是我打的") */
static wchar_t g_self_name[40];
static DWORD   g_self_name_from = 0;

/* 掉血/移动的基线 */
static DWORD   g_hp_last = 0;
static DWORD   g_hp_actor_unknown_logged = 0;
static int     g_mv_x = 0, g_mv_y = 0;
static DWORD   g_mv_tick = 0;
static DWORD   g_mv_actor_unknown_logged = 0;

/* ============================================================
 * 底层工具
 * ============================================================ */
static int mem_readable(const void *p, DWORD n)
{
    MEMORY_BASIC_INFORMATION mbi;
    if (!p || !n) return 0;
    if (!VirtualQuery(p, &mbi, sizeof(mbi))) return 0;
    if (mbi.State != MEM_COMMIT) return 0;
    if (mbi.Protect & (PAGE_NOACCESS | PAGE_GUARD)) return 0;
    return ((DWORD)(DWORD_PTR)mbi.BaseAddress + (DWORD)mbi.RegionSize) >=
           ((DWORD)(DWORD_PTR)p + n);
}

DWORD s4_client_addr(DWORD preferredVa)
{
    if (!g_base) {
        HMODULE h = GetModuleHandleW(NULL);
        g_base = (DWORD)(DWORD_PTR)h;
    }
    if (!g_base) return preferredVa;
    return preferredVa - S4A21_IMAGE_BASE + g_base;
}

/* ============================================================
 * 客户端身份校验
 * ------------------------------------------------------------
 * 只认字节签名, 不认 PE 头(运行期模块头来自加壳 DNF.exe, SizeOfImage 与
 * 脱壳镜像不同属正常)。校验点: 入口头 + 体内固定偏移 + SEH 表 + cookie 引用
 * + 函数尾的 ret 0x10 常量。任何一条不过就整体拒绝装钩。
 * ============================================================ */
/* ============================================================
 * 客户端身份校验
 * ------------------------------------------------------------
 * 老做法(已废弃): 只认 S4_DMG_AGGREGATOR 一个入口的 5 字节。
 *   2026-12-09 实机踩到: 该入口已被别的插件改成 `E9 rel32`(接力钩),
 *   于是校验永远不过 -> 永不装钩 -> 宿主/用户看到"没反应"。
 *
 * 新做法(两段式):
 *   1) 模块身份: SizeOfImage + TimeDateStamp 必须精确等于标定值 —— 挡错客户端;
 *   2) 锚点投票: 10 个锚点里命中 >= S4A21_ANCHOR_MIN 即认。
 *      不把"某个入口被别人改过"当成版本不符。
 * ============================================================ */
typedef struct { DWORD va; const BYTE *sig; BYTE len; const char *name; } AnchorDef;

static int anchor_score(void)
{
    static const BYTE sig_agg[]  = S4_DMG_AGG_SIG;
    static const BYTE sig_back[] = S4_FN_IS_BACK_ATTACK_SIG;
    static const BYTE sig_die[]  = S4_DIE_MONSTER_SIG;
    static const BYTE sig_rank[] = S4_PLAY_RESULT_SIG;
    static const BYTE sig_hp[]   = S4_CHANGE_HP_SIG;
    static const BYTE sig_move[] = S4_USER_POSITION_SIG;
    static const BYTE sig_smap[] = S4_START_MAP_SIG;
    static const BYTE sig_shake[]  = S4_SHAKE_CAM_SIG;
    static const BYTE sig_dstr[] = S4_DSTR_SIG;
    static const BYTE sig_tail[] = {0x8B,0xE5,0x5D,0xC2,0x10,0x00,0xCC,0xCC};

    static const AnchorDef kAnchor[] = {
        { S4_DMG_AGGREGATOR,    sig_agg,  5, "dmg_agg" },
        { S4_DMG_AGG_TAIL,      sig_tail, 8, "dmg_tail" },
        { S4_FN_IS_BACK_ATTACK, sig_back, 4, "back" },
        { S4_DIE_MONSTER,       sig_die,  5, "die" },
        { S4_PLAY_RESULT,       sig_rank, 5, "rank" },
        { S4_CHANGE_HP,         sig_hp,   6, "hp" },
        { S4_USER_POSITION,     sig_move, 6, "move" },
        { S4_START_MAP,         sig_smap, 6, "startmap" },
        { S4_SHAKE_CAM,        sig_shake, S4_SHAKE_CAM_SIG_LEN, "shake" },
        { S4_DSTR_UNWRAP,       sig_dstr, 6, "dstr" },
    };
    int i, hit = 0, n = (int)(sizeof(kAnchor) / sizeof(kAnchor[0]));

    for (i = 0; i < n; i++) {
        const AnchorDef *a = &kAnchor[i];
        DWORD va = s4_client_addr(a->va);
        int readable = mem_readable((const void *)va, a->len);
        int ok = readable && memcmp((const void *)va, a->sig, a->len) == 0;
        if (ok) hit++;
        if (!ok && g_cfg_loglevel >= LOG_DIAG) {
            if (!readable) {
                /* 避免验签失败时为打印差异而解引用不可读地址。 */
                vib_log(LOG_DIAG, "[IDENT] 锚点 %-9s UNREADABLE @%08X len=%u",
                        a->name, va, (unsigned)a->len);
            } else {
                BYTE b[5] = {0,0,0,0,0};
                DWORD show = (a->len < sizeof b) ? a->len : (DWORD)sizeof b;
                memcpy(b, (const void *)va, show);
                vib_log(LOG_DIAG, "[IDENT] 锚点 %-9s DIFF @%08X 实际=%02X %02X %02X %02X %02X%s",
                        a->name, va, b[0], b[1], b[2], b[3], b[4],
                        (b[0] == 0xE9) ? " (E9: 已被别的插件接力钩住)" : "");
            }
        }
    }
    return hit;
}

int s4_validate_client(void)
{
    HMODULE base = GetModuleHandleW(NULL);
    IMAGE_DOS_HEADER *dos = (IMAGE_DOS_HEADER *)base;
    IMAGE_NT_HEADERS32 *nt;
    DWORD sz = 0, ts = 0;
    int score, need, id_ok;

    if (dos && dos->e_magic == IMAGE_DOS_SIGNATURE && dos->e_lfanew > 0) {
        nt = (IMAGE_NT_HEADERS32 *)((BYTE *)base + dos->e_lfanew);
        if (nt->Signature == IMAGE_NT_SIGNATURE) {
            sz = nt->OptionalHeader.SizeOfImage;
            ts = nt->FileHeader.TimeDateStamp;
        }
    }
    id_ok = (sz == S4A21_IMAGE_SIZE && ts == S4A21_IMAGE_TIMESTAMP);

    score = anchor_score();

    /* 身份对上 -> 只要求 7/10(个别入口被别的插件改过是常态);
     * 身份对不上 -> 要求 9/10, 等于"锚点几乎全对才认", 用来挡错客户端。 */
    need = id_ok ? (int)S4A21_ANCHOR_MIN : 9;

    if (score < need) {
        static DWORD last_warn = 0;
        DWORD now = GetTickCount();
        if (!last_warn || now - last_warn >= 5000) {
            last_warn = now;
            vib_log(LOG_ERR, "[IDENT] ★验签未过: 锚点 %d/10 (门槛 %d), "
                             "身份%s SizeOfImage=%08X ts=%08X",
                    score, need, id_ok ? "相符" : "不符", sz, ts);
        }
        return 0;
    }
    if (!id_ok)
        vib_log(LOG_ERR, "[IDENT] 身份字段不符但锚点 %d/10 —— 按同构建处理(测试/魔改客户端)", score);
    return 1;
}

/* ============================================================
 * 解壳完成判定(2026-12-13 冷启动首次崩溃修复)
 * ------------------------------------------------------------
 * 加壳的 DNF.exe 代码段在运行时才解码。冷启动首次注入时, 大多数锚点先
 * 解码, 但"镜头震动 + 评分/槽"这几处高地址区域最后才解码 —— 实测日志
 * 里那次签名全是 00, 而 7/10 投票已经够了, 于是过早装钩, 5 秒后游戏
 * 写 0xED 崩溃。后续启动页缓存热、解壳快, 一次通过故无此问题。
 *
 * 本函数检查这几处"最后解码"区域的签名是否都已出现, 作为解壳完成的
 * 强信号; wait_client_ready() 要求它与验签同时连续稳定, 才放行装钩。
 * 这几处都是只读签名比对, 不改任何内存。
 * ============================================================ */
int s4_client_unpacked_ready(void)
{
    static const BYTE sig_shake[] = S4_SHAKE_CAM_SIG;
    static const BYTE sig_rdmg[]  = S4_SCORE_RANK_DMG_SIG;
    static const BYTE sig_rlvl[]  = S4_SCORE_RANK_LEVEL_SIG;
    static const BYTE sig_slot[]  = S4_SCORE_SLOT_SIG;
    const BYTE *p;

    p = (const BYTE *)s4_client_addr(S4_SHAKE_CAM);
    if (!mem_readable(p, sizeof sig_shake) || memcmp(p, sig_shake, sizeof sig_shake)) return 0;
    p = (const BYTE *)s4_client_addr(S4_SCORE_RANK_DMG);
    if (!mem_readable(p, sizeof sig_rdmg) || memcmp(p, sig_rdmg, sizeof sig_rdmg)) return 0;
    p = (const BYTE *)s4_client_addr(S4_SCORE_RANK_LEVEL);
    if (!mem_readable(p, sizeof sig_rlvl) || memcmp(p, sig_rlvl, sizeof sig_rlvl)) return 0;
    p = (const BYTE *)s4_client_addr(S4_SCORE_SLOT);
    if (!mem_readable(p, sizeof sig_slot) || memcmp(p, sig_slot, sizeof sig_slot)) return 0;
    return 1;
}

/* ============================================================
 * 探针表(唯一真源)
 * ------------------------------------------------------------
 * reloc: 被复制进 trampoline 的那几个字节里, 如果有 call/jmp rel32,
 *        位置(location)变了就必须重算相对位移 —— 这是旧版用
 *        `if (idx == PROBE_BACK_ATTACK)` 硬编码一处的正解。
 * ============================================================ */
typedef struct {
    const char *name;
    DWORD       va;
    BYTE        hook_len;
    BYTE        sig_len;
    const BYTE *sig;
    BYTE        level;          /* EV_* */
    BYTE        nreloc;
    BYTE        reloc_off[2];   /* 相对位移指令在钩区内的字节偏移 */
    BYTE        reloc_size[2];  /* 4 = rel32 */
    void       *stub;
    int         emit_type;      /* 对应的 VEV_*, -1 = 只记日志 */
} ProbeDef;

static const BYTE sig_back[]   = S4_FN_IS_BACK_ATTACK_SIG;
static const BYTE sig_die[]    = S4_DIE_MONSTER_SIG;
static const BYTE sig_rank[]   = S4_PLAY_RESULT_SIG;
static const BYTE sig_hp[]     = S4_CHANGE_HP_SIG;
static const BYTE sig_move[]   = S4_USER_POSITION_SIG;
static const BYTE sig_smap[]   = S4_START_MAP_SIG;
static const BYTE sig_shake[]    = S4_SHAKE_CAM_SIG;
#if S4_ENABLE_DSTR
static const BYTE sig_dstr[]   = S4_DSTR_SIG;
#endif
static const BYTE sig_font[]   = S4_FONT_INIT_SIG;

static const ProbeDef kProbe[PB_COUNT] = {
    /* name        va                  hook  sig           level   rl  off  sz  stub             emit */
    { "hit",      S4_DMG_AGGREGATOR,   S4_DMG_AGG_HOOK_LEN, 5, NULL,
      EV_SDK, 0, {0,0}, {0,0}, (void *)&vib_pstub_hit,      VEV_ATTACK },

    { "back",     S4_FN_IS_BACK_ATTACK, S4_FN_IS_BACK_ATTACK_HOOK_LEN, 4, sig_back,
      EV_RE,  1, {S4_FN_IS_BACK_ATTACK_RELOC_OFF,0}, {4,0},
      (void *)&vib_pstub_back,                              VEV_BACK },

    { "die",      S4_DIE_MONSTER,      S4_DIE_MONSTER_HOOK_LEN, 5, sig_die,
      EV_SRV, 0, {0,0}, {0,0}, (void *)&vib_pstub_die,      VEV_TARGET_DIE },

    { "rank",     S4_PLAY_RESULT,      S4_PLAY_RESULT_HOOK_LEN, 5, sig_rank,
      EV_SRV, 0, {0,0}, {0,0}, (void *)&vib_pstub_rank,     VEV_RANKING },

    { "hp",       S4_CHANGE_HP,        S4_CHANGE_HP_HOOK_LEN, 6, sig_hp,
      EV_SRV, 0, {0,0}, {0,0}, (void *)&vib_pstub_hp,       VEV_HP_LOST },

    { "move",     S4_USER_POSITION,    S4_USER_POSITION_HOOK_LEN, 6, sig_move,
      EV_SRV, 0, {0,0}, {0,0}, (void *)&vib_pstub_move,     VEV_MOVE },

    { "startmap", S4_START_MAP,        S4_START_MAP_HOOK_LEN, 6, sig_smap,
      EV_SRV, 0, {0,0}, {0,0}, (void *)&vib_pstub_startmap, -1 },

    { "shake",   S4_SHAKE_CAM,         S4_SHAKE_CAM_HOOK_LEN, S4_SHAKE_CAM_SIG_LEN, sig_shake,
      EV_RE,  0, {0,0}, {0,0}, (void *)&vib_pstub_shake,     VEV_SHAKE_SCREEN },

    /* 候选源: 诊断用(解出的字符串), 不发事件。2026-12-09 因其参数压反崩过一次,
     * 已修复并补了实参断言; 默认掩码 bit8 关闭, 需要诊断时才开。 */
#if S4_ENABLE_DSTR
    { "dstr",    S4_DSTR_UNWRAP,       S4_DSTR_HOOK_LEN, S4_DSTR_SIG_LEN, sig_dstr,
      EV_CAND, 0, {0,0}, {0,0}, (void *)&vib_pstub_dstr,     -1 },
#else
    /* dstr 已禁用: va=0 -> 安装循环直接跳过。代码/桩/签名都还在,
     * 需要时把 s4a21_addrs.h 的 S4_ENABLE_DSTR 改 1 重新编译即可。 */
    { "dstr",    0,                    0, 0, NULL,
      EV_CAND, 0, {0,0}, {0,0}, NULL,                        -1 },
#endif

    /* 飘字类型: cdecl 8 参, a5 = 类型标志位 -> VEV_FONT(10)
     * 等级 EV_RE: 六位分类是 90JP/90US 的成熟语义, 直接发。 */
    { "font",    S4_FONT_INIT,         S4_FONT_INIT_HOOK_LEN, S4_FONT_INIT_SIG_LEN, sig_font,
      EV_RE,  0, {0,0}, {0,0}, (void *)&vib_pstub_font,      VEV_FONT },

};

/* ============================================================
 * 事件上报总闸
 * ------------------------------------------------------------
 * ★ 候选源(lvl < EV_RE)在这里被硬拦: 无论 ini 怎么配都不会发事件。
 *   想让它发, 只能去 s4a21_addrs.h 把等级改成 EV_RE 并提交 ——
 *   升级动作因此一定会留在 git 历史里, 而不是某次手滑改个开关。
 * ============================================================ */
static void emit_event(BYTE lvl, int type, DWORD strength, DWORD count,
                       const char *tag, const char *detail)
{
    if (lvl < EV_RE) {
        if (g_cfg_loglevel >= LOG_DIAG)
            vib_log(LOG_DIAG, "[CAND] %s 未发事件(等级不足) %s", tag, detail ? detail : "");
        return;
    }
    if (!g_cfg_emit) return;
    if (strength > 100) strength = 100;
    vib_emit(type, strength, count);
    InterlockedIncrement(&g_emitted);

    /* 每个事件都留痕(同类型 300ms 一条), 否则"震了但日志没有"无从对账 */
    if (g_cfg_loglevel >= LOG_DIAG && type >= 0 && type < 32) {
        static DWORD lt[32];
        DWORD now = GetTickCount();
        if (now - lt[type] >= 300) {
            lt[type] = now;
            vib_log(LOG_DIAG, "[EV] type=%d str=%lu cnt=%lu %s",
                    type, (unsigned long)strength, (unsigned long)count, tag);
        }
    }
}

/* ============================================================
 * 装钩 / 卸钩
 * ============================================================ */
static int install_one(int i)
{
    const ProbeDef *p = &kProbe[i];
    DWORD t = s4_client_addr(p->va);
    BYTE *gate;
    DWORD old = 0, ignored = 0;
    int k;

    if (!mem_readable((const void *)t, p->hook_len)) {
        vib_log(LOG_ERR, "[HOOK] %-8s REFUSE: %08X 不可读", p->name, t);
        return 0;
    }
    if (p->sig && (p->sig_len > p->hook_len || memcmp((const void *)t, p->sig, p->sig_len) != 0)) {
        BYTE b[6] = {0};
        memcpy(b, (const void *)t, p->hook_len < sizeof b ? p->hook_len : sizeof b);
        vib_log(LOG_ERR, "[HOOK] %-8s REFUSE: 签名不符 @%08X 实际=%02X %02X %02X %02X %02X %02X",
                p->name, t, b[0], b[1], b[2], b[3], b[4], b[5]);
        return 0;
    }

    gate = (BYTE *)VirtualAlloc(NULL, 64, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
    if (!gate) {
        vib_log(LOG_ERR, "[HOOK] %-8s REFUSE: trampoline 分配失败", p->name);
        return 0;
    }
    memcpy(gate, (const void *)t, p->hook_len);

    /* 重定位: 钩区内每条 rel32 指令, 让它在 gate 里仍指向原来的绝对目标
     * off 指向指令首字节(如 E8), 位移在 off+1, 指令总长 5 字节 */
    for (k = 0; k < p->nreloc; k++) {
        DWORD off = p->reloc_off[k];
        DWORD ins_end_src = t + off + 5;
        DWORD target = ins_end_src + *(const int *)(gate + off + 1);
        *(int *)(gate + off + 1) = (int)(target - ((DWORD)(DWORD_PTR)gate + off + 5));
    }

    /* 接力钩: 钩区首字节已是 E9/E8 且正好 5 字节整指令, 说明这个位置
     * 已被别的插件先占了(实测 01054030 就是被改成 E9 跳去 0x78542BF0)。
     * 这时必须把这条 rel32 同样重定位, 否则 trampoline 里的 jmp 会飞掉。
     * 判据用"首字节 + 钩长 5"足够精确: E9 rel32 恒为 5 字节整指令。 */
    if (p->nreloc == 0 && p->hook_len == 5) {
        BYTE b0 = *(const BYTE *)t;
        if (b0 == 0xE9 || b0 == 0xE8) {
            DWORD target = t + 5 + *(const int *)(gate + 1);
            *(int *)(gate + 1) = (int)(target - ((DWORD)(DWORD_PTR)gate + 5));
            vib_log(LOG_INFO, "[HOOK] %-8s 接力: 该处原为 %s -> %08X, 已并入 trampoline",
                    p->name, (b0 == 0xE9) ? "jmp" : "call", target);
        }
    }

    /* 回跳: gate 末尾 jmp 回原函数 hook_len 之后 */
    gate[p->hook_len] = 0xE9;
    *(int *)(gate + p->hook_len + 1) =
        (int)((t + p->hook_len) - ((DWORD)(DWORD_PTR)gate + p->hook_len + 5));

    memcpy(g_slot[i].orig, (const void *)t, p->hook_len);
    g_slot[i].target = t;
    g_slot[i].len = p->hook_len;

    if (!VirtualProtect((void *)t, p->hook_len, PAGE_EXECUTE_READWRITE, &old)) {
        vib_log(LOG_ERR, "[HOOK] %-8s REFUSE: VirtualProtect 失败 %lu", p->name, GetLastError());
        VirtualFree(gate, 0, MEM_RELEASE);
        return 0;
    }
    *(BYTE *)t = 0xE9;
    *(int *)(t + 1) = (int)((DWORD)(DWORD_PTR)p->stub - (t + 5));
    FlushInstructionCache(GetCurrentProcess(), (void *)t, p->hook_len);
    VirtualProtect((void *)t, p->hook_len, old, &ignored);

    g_tramp[i] = gate;
    g_slot[i].installed = 1;
    vib_log(LOG_INFO, "[HOOK] %-8s OK  target=%08X len=%u tramp=%08X lvl=%u",
            p->name, t, (unsigned)p->hook_len, (DWORD)(DWORD_PTR)gate, (unsigned)p->level);
    return 1;
}

static void uninstall_one(int i)
{
    DWORD old = 0, ignored = 0;
    if (!g_slot[i].installed) return;
    if (VirtualProtect((void *)g_slot[i].target, g_slot[i].len,
                       PAGE_EXECUTE_READWRITE, &old)) {
        memcpy((void *)g_slot[i].target, g_slot[i].orig, g_slot[i].len);
        FlushInstructionCache(GetCurrentProcess(), (void *)g_slot[i].target, g_slot[i].len);
        VirtualProtect((void *)g_slot[i].target, g_slot[i].len, old, &ignored);
    }
    g_slot[i].installed = 0;
    /* trampoline 不释放也不置空: 可能还有游戏线程停在上面, 交给进程退出回收 */
}

int hooks_install(void)
{
    int i, ok = 0;
    for (i = 0; i < PB_COUNT; i++) {
        if (!kProbe[i].va) {                 /* 已禁用(如 dstr), 不装也不报错 */
            vib_log(LOG_INFO, "[HOOK] %-8s 跳过(已禁用)", kProbe[i].name);
            continue;
        }
        /* 候选源在 LogLevel<DIAG 时不装: 它们不发事件, 装在热路径上纯属浪费 */
        if (!(g_cfg_probe_mask & (1u << i))) {
            vib_log(LOG_INFO, "[HOOK] %-8s 跳过(Probes 掩码未开 bit%d)", kProbe[i].name, i);
            continue;
        }
        if (kProbe[i].level < EV_RE && g_cfg_loglevel < LOG_DIAG) {
            vib_log(LOG_INFO, "[HOOK] %-8s 跳过(候选源, 需要 LogLevel=3 才装)",
                    kProbe[i].name);
            continue;
        }
        ok += install_one(i);
    }
    vib_log(LOG_INFO, "[HOOK] 安装 %d/%d", ok, (int)PB_COUNT);
    return ok;
}

/* 诊断用: 把某个探针的 trampoline 地址交出去(测试宿主 dump 字节用) */
__declspec(dllexport) void *vib_dbg_gate(int i)
{
    if (i < 0 || i >= PB_COUNT) return NULL;
    return g_tramp[i];
}

void hooks_uninstall(void)
{
    int i;
    for (i = PB_COUNT - 1; i >= 0; i--) uninstall_one(i);
    vib_log(LOG_INFO, "[HOOK] 已全部还原");
}

/* ============================================================
 * 名字读取(客户端 28 字节字符串)
 * ------------------------------------------------------------
 * 布局: +0x14 = len, +0x18 = cap; cap < 8 时数据内联在 +0x04,
 *       否则 *(wchar_t**)(+0x04) 才是字符数据。
 * ============================================================ */
static int read_client_name(DWORD obj, wchar_t *out, int cap)
{
    DWORD len, cpac, buf;
    const wchar_t *src;
    int i, extra;

    if (!cap) return 0;
    out[0] = 0;
    if (!obj || !mem_readable((const void *)obj, 28)) return 0;

    len  = *(const DWORD *)(obj + S4_NAME_OBJ_LEN_OFF);
    cpac = *(const DWORD *)(obj + S4_NAME_OBJ_CAP_OFF);
    if (len == 0 || len > 32) return 0;

    if (cpac < S4_NAME_INLINE_MAX) {
        src = (const wchar_t *)(obj + S4_NAME_OBJ_BUF_OFF);
        extra = 8;                       /* 内联区最多 8 个 wchar */
    } else {
        buf = *(const DWORD *)(obj + S4_NAME_OBJ_BUF_OFF);
        if (!buf || !mem_readable((const void *)buf, (len + 1) * 2)) return 0;
        src = (const wchar_t *)buf;
        extra = (int)len;
    }
    if ((int)len > extra) return 0;
    if (!mem_readable(src, (DWORD)(len * 2))) return 0;

    for (i = 0; i < (int)len && i < cap - 1; i++) out[i] = src[i];
    out[i] = 0;
    return i > 0;
}

/* 取本机角色名: 走 *S4_CHAR_GLOBAL -> [+0x374] (客户端自己的 getter 就是这一句) */
static const wchar_t *self_name(void)
{
    DWORD g = s4_client_addr(S4_CHAR_GLOBAL);
    DWORD ch, p;

    if (!mem_readable((const void *)g, 4)) return NULL;
    ch = *(const DWORD *)g;
    if (!ch || ch == g_self_name_from) return g_self_name[0] ? g_self_name : NULL;
    if (!mem_readable((const void *)ch, S4_CHAR_NAME_PTR_OFF + 4)) return NULL;
    p = *(const DWORD *)(ch + S4_CHAR_NAME_PTR_OFF);
    if (!p || !mem_readable((const void *)p, 80)) return NULL;

    {
        int i;
        for (i = 0; i < 39; i++) {
            g_self_name[i] = ((const wchar_t *)p)[i];
            if (!g_self_name[i]) break;
        }
        g_self_name[39] = 0;
    }
    g_self_name_from = ch;
    if (g_self_name[0])
        vib_log(LOG_INFO, "[SELF] 本机角色名已取得 char=%08X", ch);
    return g_self_name[0] ? g_self_name : NULL;
}

/* ============================================================
 * 事件源: 命中
 * ------------------------------------------------------------
 * thiscall(ecx=record, [esp+4]=nameObj, [esp+8]=damage 低, [esp+0xC]=高, [esp+0x10]=ts)
 * 归属判定: 聚合器记录的是"谁打出的伤害"的名字。只有名字等于本机角色名
 *          才算"我的命中", 否则是队友/宠物/怪物互殴 —— 不该震我。
 * 强度归一化: 伤害跨好几个数量级, 用分段曲线压到 0..100。
 *           曲线的具体手感由宿主再缩放, 这里只保证单调、稳定、可预测。
 * ============================================================ */
static DWORD dmg_to_strength(LONGLONG d)
{
    if (d <= 0)          return 0;
    if (d < 200)         return 25;
    if (d < 2000)        return 40;
    if (d < 20000)       return 55;
    if (d < 200000)      return 70;
    if (d < 2000000)     return 85;
    return 100;
}

void __cdecl vib_dispatch_hit(DWORD rec, DWORD nameObj, DWORD dmgLo, DWORD dmgHi, DWORD ts)
{
    vib_dbg_probe(PB_HIT);   /* 崩溃取证: 记录最后进入的探针 */
    LONGLONG dmg = ((LONGLONG)(LONG)dmgHi << 32) | (DWORD)dmgLo;
    wchar_t nm[40];
    const wchar_t *me;
    int is_me = 0;

    (void)rec; (void)ts;
    InterlockedIncrement(&g_cnt_hit);
    if (dmg <= 0) return;

    if (read_client_name(nameObj, nm, 40)) {
        me = self_name();
        if (me && lstrcmpW(nm, me) == 0) is_me = 1;
    }
    if (!is_me) {
        if (g_cfg_loglevel >= LOG_DIAG) {
            static DWORD last = 0;
            DWORD now = GetTickCount();
            if (now - last >= 500) {
                char u8[96];
                int i, o = 0;
                for (i = 0; nm[i] && o < 90; i++)
                    u8[o++] = (nm[i] < 0x80) ? (char)nm[i] : '?';
                u8[o] = 0;
                last = now;
                vib_log(LOG_DIAG, "[HIT] 非本机来源 name=%s dmg=%lld", u8, dmg);
            }
        }
        return;
    }

    InterlockedIncrement(&g_cnt_hit_self);
    emit_event(kProbe[PB_HIT].level, kProbe[PB_HIT].emit_type,
               dmg_to_strength(dmg), (DWORD)(dmg > 0x7FFFFFFF ? 0x7FFFFFFF : dmg),
               "hit", NULL);
}

/* ============================================================
 * 事件源: 背击
 * ------------------------------------------------------------
 * 这是"整函数替换"桩: 桩先经 trampoline 跑完原函数拿到 al, 才回调这里。
 * 所以 hit != 0 才是真的背击 —— 旧版把"函数被调用"当成"背击成立"(语义错),
 * 这里不看调用次数, 只看原函数返回的真假。
 * ============================================================ */
/* 背击判定(PEEK): 原函数返回 bool, 但桩里不替它执行(见 hooks_asm.s 注释),
 * 所以这里只按"判定被调用 + 参数可读"记录, 与成功基线 round2/round3 的做法一致。
 * 100ms 去重: 一次攻击链路会多次调用，避免一次攻击发多条 BACK。 */
void __cdecl vib_dispatch_back(DWORD actor)
{
    static DWORD last = 0;
    DWORD now = GetTickCount();

    vib_dbg_probe(PB_BACK);
    InterlockedIncrement(&g_cnt_back);
    if (now - last < 100) return;
    last = now;
    if (actor && !mem_readable((const void *)actor, 4)) {
        vib_log(LOG_DIAG, "[BACK] actor=%08X 不可读, 跳过", actor);
        return;
    }
    emit_event(kProbe[PB_BACK].level, kProbe[PB_BACK].emit_type, 100, 1, "back", NULL);
}

void __cdecl vib_dispatch_die(void)
{
    vib_dbg_probe(PB_DIE);   /* 崩溃取证: 记录最后进入的探针 */
    InterlockedIncrement(&g_cnt_die);
    emit_event(kProbe[PB_DIE].level, kProbe[PB_DIE].emit_type, 100, 1, "die", NULL);
}

/* ============================================================
 * 事件源: 结算评分/评级 (NOTI 0x22 PLAY_RESULT)
 * ------------------------------------------------------------
 * 包体结构 —— 由 handler 自身的读取序列反推(逐个 ReadU8/U16/U32 调用):
 *     01149D04 ReadU8  -> [ebp-6]      <- rankIndex
 *     01149D0D ReadU32 -> [ebp-0x18]   <- clearTimeMs
 *     01149D17 ReadU8  -> [ebp-5]
 *     01149D21 ReadU8  -> [ebp-4]
 *     01149D2B ReadU8  -> [ebp-3]
 *     01149D35 ReadU8  -> [ebp-1]      <- 槽数量(后续 `cmp esi,8; jge`)
 *     01149D5D 起循环: ReadU16 + ReadU32 + ReadU8   x N  (8 槽场景表)
 * 挂钩点在函数入口, 此时包游标仍停在包体首字节, 因此 [cursor+0] 就是 rankIndex。
 * 宿主 VEV_RANKING.strength 期望 1..8, 客户端 rankIndex 从 0 起 => 发 +1。
 * ============================================================ */
void __cdecl vib_dispatch_rank(void)
{
    vib_dbg_probe(PB_RANK);   /* 崩溃取证: 记录最后进入的探针 */
    DWORD cur, p, clear_ms = 0;
    BYTE rank = 0;

    InterlockedIncrement(&g_cnt_rank);
    cur = s4_client_addr(S4_PKT_CURSOR);
    if (!mem_readable((const void *)cur, 4)) return;

    p = *(const DWORD *)cur;
    if (!p || !mem_readable((const void *)p, 16)) return;

    rank     = *(const BYTE *)(p + S4_PKT_RANK_OFF);
    clear_ms = *(const DWORD *)(p + 1);          /* 紧跟 u8 之后 */

    if (rank > 7) {
        /* 越界说明包体假设错了, 把原始字节打出来标定, 不要瞎发 */
        const BYTE *b = (const BYTE *)p;
        vib_log(LOG_ERR, "[RANK] rankIndex=%u 越界(>7), 原始包 %02X %02X %02X %02X %02X %02X %02X %02X",
                rank, b[0], b[1], b[2], b[3], b[4], b[5], b[6], b[7]);
        return;
    }

    vib_log(LOG_INFO, "[RANK] rankIndex=%u -> strength=%u clearTime=%lu ms",
            rank, (unsigned)rank + 1, (unsigned long)clear_ms);
    emit_event(kProbe[PB_RANK].level, kProbe[PB_RANK].emit_type,
               (DWORD)rank + 1, 1, "rank", NULL);
}

/* ============================================================
 * 事件源: 受击掉血 (NOTI 0x88)
 * ------------------------------------------------------------
 * 包体: u16 actorId + u32 value。
 * ★ 只有 actorId == 本机才上报。本机 actorId 由 ini 的 LocalActorId 指定。
 *   LocalActorId=0 时一律只记日志 —— 宁可没有这条通道, 也不能让队友掉血震我。
 * ============================================================ */
void __cdecl vib_dispatch_hp(void)
{
    vib_dbg_probe(PB_HP);   /* 崩溃取证: 记录最后进入的探针 */
    DWORD cur, p, actor, value;

    InterlockedIncrement(&g_cnt_hp);
    cur = s4_client_addr(S4_PKT_CURSOR);
    if (!mem_readable((const void *)cur, 4)) return;
    p = *(const DWORD *)cur;
    if (!p || !mem_readable((const void *)p, 6)) return;

    actor = *(const WORD *)p;
    value = *(const DWORD *)(p + 2);

    if (g_cfg_loglevel >= LOG_DIAG) {
        static DWORD last = 0;
        DWORD now = GetTickCount();
        if (now - last >= 300) {
            last = now;
            vib_log(LOG_DIAG, "[HP] actor=%u value=%u prev=%u local=%u",
                    actor, value, g_hp_last, g_cfg_local_actor);
        }
    }

    if (g_cfg_local_actor == 0) {
        if (!g_hp_actor_unknown_logged) {
            g_hp_actor_unknown_logged = 1;
            vib_log(LOG_INFO, "[HP] LocalActorId 未配置: 本条通道只记日志"
                              " (日志里 actor=%u 就是候选值)", actor);
        }
        g_hp_last = value;
        return;
    }
    if (actor != g_cfg_local_actor) { g_hp_last = value; return; }

    if (g_hp_last != 0 && value < g_hp_last)
        emit_event(kProbe[PB_HP].level, kProbe[PB_HP].emit_type, 100, 1, "hp", NULL);
    g_hp_last = value;
}

/* ============================================================
 * 事件源: 移动 (NOTI 0x16)
 * ------------------------------------------------------------
 * 包体: u16 actorId | i16 x | i16 y | u8 dir | u16 speed。
 * 同样只认本机 actorId。强度 = 本次位移量映射到 0..100(持续型)。
 * ============================================================ */
void __cdecl vib_dispatch_move(void)
{
    vib_dbg_probe(PB_MOVE);   /* 崩溃取证: 记录最后进入的探针 */
    DWORD cur, p, actor, now;
    int x, y, dx, dy, d2, step = 0;

    InterlockedIncrement(&g_cnt_move);
    cur = s4_client_addr(S4_PKT_CURSOR);
    if (!mem_readable((const void *)cur, 4)) return;
    p = *(const DWORD *)cur;
    if (!p || !mem_readable((const void *)p, 7)) return;

    actor = *(const WORD *)p;
    x = *(const SHORT *)(p + 2);
    y = *(const SHORT *)(p + 4);
    now = GetTickCount();

    if (g_cfg_local_actor == 0) {
        if (!g_mv_actor_unknown_logged) {
            g_mv_actor_unknown_logged = 1;
            vib_log(LOG_INFO, "[POS] LocalActorId 未配置: 本条通道只记日志"
                              " (日志里 actor=%u 就是候选值)", actor);
        }
        g_mv_x = x; g_mv_y = y; g_mv_tick = now;
        return;
    }
    if (actor != g_cfg_local_actor) { g_mv_x = x; g_mv_y = y; g_mv_tick = now; return; }

    if (g_mv_tick && now - g_mv_tick < 2000) {
        dx = x - g_mv_x; dy = y - g_mv_y;
        d2 = dx * dx + dy * dy;
        if (d2 > 0) step = (d2 > 4096) ? 100 : (d2 > 256) ? 55 : (d2 > 16) ? 30 : 15;
    }
    g_mv_x = x; g_mv_y = y; g_mv_tick = now;

    if (step > 0)
        emit_event(kProbe[PB_MOVE].level, kProbe[PB_MOVE].emit_type, (DWORD)step, 1, "move", NULL);
}

/* ============================================================
 * 事件源: 进图/换房间 (NOTI 0x1D)
 * 只用来复位基线, 不发事件。
 * ============================================================ */
void __cdecl vib_dispatch_startmap(void)
{
    vib_dbg_probe(PB_STARTMAP);   /* 崩溃取证: 记录最后进入的探针 */
    g_hp_last = 0;
    g_mv_x = g_mv_y = 0;
    g_mv_tick = 0;
    vib_log(LOG_INFO, "[MAP] START_MAP: 基线已复位");
}

/* ============================================================
 * 事件源: 战斗中评分等级 (D/C/B/A/S/SS/SSS) —— 零 hook 轮询
 * ------------------------------------------------------------
 * 规律照 90JP 的成功实现: 不 hook(UI 写入点在热路径会白屏/卡死),
 * 只在采集线程里裸调两个只读函数:
 *     dmg = rank_dmg(obj)          @0x01941A90
 *     lvl = rank_level(obj, dmg)   @0x0193F010   -> 0=最高(SSS) .. 8=无目标
 * 120ms 一次, 只在等级变化时发 VEV_RANKING。
 * 任一前置条件不满足就"本帧跳过", 不做永久禁用(旧版就是被一次性门禁判死)。
 * ============================================================ */
#define S4_PLAYER_VT_IDX_LOCAL 0xB68u    /* rank_dmg 内部取场景号用的虚表槽 */

typedef int (__attribute__((thiscall)) *FnRankDmg)(void *self);
typedef int (__attribute__((thiscall)) *FnRankLvl)(void *self, int dmg);

static int   g_rp_state = 0;      /* 0=未校验 1=可用 -1=不可用 */
static int   g_rp_last  = -1;
static DWORD g_rp_tick  = 0;
static DWORD g_rp_dbg   = 0;

void hooks_poll_rank(void)
{
    DWORD now = GetTickCount(), obj, pl, vt;
    int dmg, lvl;

    if (g_rp_state == 0) {
        static const BYTE s1[] = S4_SCORE_RANK_DMG_SIG;
        static const BYTE s2[] = S4_SCORE_RANK_LEVEL_SIG;
        const BYTE *p1 = (const BYTE *)s4_client_addr(S4_SCORE_RANK_DMG);
        const BYTE *p2 = (const BYTE *)s4_client_addr(S4_SCORE_RANK_LEVEL);

        if (!mem_readable(p1, sizeof s1) || !mem_readable(p2, sizeof s2) ||
            memcmp(p1, s1, sizeof s1) != 0 || memcmp(p2, s2, sizeof s2) != 0) {
            g_rp_state = -1;
            vib_log(LOG_ERR, "[RANKP] 评分函数签名不符, 该通道停用(其它通道不受影响)");
            return;
        }
        g_rp_state = 1;
        vib_log(LOG_INFO, "[RANKP] 评分轮询启用 dmg=%08X lvl=%08X obj=%08X",
                (unsigned)S4_SCORE_RANK_DMG, (unsigned)S4_SCORE_RANK_LEVEL,
                (unsigned)S4_SCORE_OBJ_GLOBAL);
    }
    if (g_rp_state < 0) return;
    if (now - g_rp_tick < 120) return;
    g_rp_tick = now;

    obj = *(volatile DWORD *)s4_client_addr(S4_SCORE_OBJ_GLOBAL);
    if (!obj || !mem_readable((const void *)obj, S4_SCORE_FIELD_TOTAL + 4)) return;

    /* rank_dmg 内部会解引用角色全局 -> 虚表 -> +0xB68, 先把这条链确认可读 */
    pl = *(volatile DWORD *)s4_client_addr(S4_CHAR_GLOBAL);
    if (!pl || !mem_readable((const void *)pl, 4)) return;
    vt = *(const DWORD *)pl;
    if (!vt || !mem_readable((const void *)(vt + S4_PLAYER_VT_IDX_LOCAL), 4)) return;

    vib_dbg_probe(PB_RANK);   /* 崩溃取证: 若崩在这两个裸调里, 日志会写"最后探针=rank" */
    dmg = ((FnRankDmg)(DWORD_PTR)s4_client_addr(S4_SCORE_RANK_DMG))((void *)obj);
    lvl = ((FnRankLvl)(DWORD_PTR)s4_client_addr(S4_SCORE_RANK_LEVEL))((void *)obj, dmg);

    if (lvl < 0 || lvl > 8) return;
    if (lvl == g_rp_last) return;
    g_rp_last = lvl;

    if (g_cfg_loglevel >= LOG_DIAG && now - g_rp_dbg >= 200) {
        g_rp_dbg = now;
        vib_log(LOG_DIAG, "[RANKP] lvl=%d dmg=%d total=%d", lvl, dmg,
                (int)(*(const DWORD *)(obj + S4_SCORE_FIELD_TOTAL)));
    }

    /* 8 = 无目标/占比<10% (刚进图或空房间), 不单独震; 记下当前值以便下次变化能发 */
    if (lvl == S4_SCORE_LEVEL_NONE) return;

    InterlockedIncrement(&g_cnt_rank);
    /* 映射: 客户端 0=SSS(最高)..6, 8=无目标。
     * 宿主 UI: rl>=8 -> "等级 8(特殊动作)", rl>=2 -> "等级 N", 否则"暂无评分事件"。
     * 直接把 0 发过去会掉进"暂无", 所以统一发 8-等级: 0->8(SSS) 1->7(SS) ... 6->2(D)。 */
    emit_event(EV_SRV, VEV_RANKING, (DWORD)(8 - lvl), 1, "rankpoll", NULL);
}

/* ============================================================
 * 事件源: 屏幕震动 (真镜头震动, 0x0198F580)
 * ------------------------------------------------------------
 * 0x0198F580 是游戏"每发震动"的唯一收口(40 个调用点), 参数就是
 * 游戏自己算好的:
 *   a1  float 强度       a2 int 时长 ms      a3 int 优先级
 *   a7  byte  叠加模式   a8 byte 使能(0=关闭) a10 float 幅度系数
 * 0x0198F770 是它的简化版(camera, enable, strength), 只有 3 个调用点
 *   (一处是"关震屏", 一处每帧从设置对象取倍率), 把倍率写进 cam+0x7E0、
 *   把 cam+0x7B0 置 1。所以不需要再钩 770: 每发直接读 cam+0x7E0 就拿到
 *   游戏当前的震屏强度倍率, 乘上去即可跟随游戏设置缩放。
 *
 * 90JP 的排查手法: 同一个"震屏收口"被很多系统共用, 靠【调用者返回地址】
 *   分类(技能震屏 vs 暴击/击杀特写 vs 场景), 所以这里把 retaddr 也带出来,
 *   每个新来源只在日志里记一次 [SHKSRC], 一次实机跑完就能得到来源表。
 *
 * ★ 2026-12-09 修正: 旧版把 a3 当"时长"发出去(150), 实际时长是 a2(100);
 *   a3 是优先级。宿主收到的持续时间一直是错的, 本轮按函数体 [cam+0x79C]=a2
 *   与 770 里 [cam+0x79C]=200 的写法改正。
 * ============================================================ */
void __cdecl vib_dispatch_shake(DWORD str_bits, DWORD dur_ms, DWORD prio,
                                DWORD enable, DWORD fscale_bits,
                                DWORD retaddr, DWORD cam, DWORD layer)
{
    static volatile LONG last_tick;
    static volatile LONG srcSeen[16];
    float f, amp = 1.0f, scale = 1.0f;
    DWORD now, dur;
    int s, i;

    vib_dbg_probe(PB_SHAKE);   /* 崩溃取证: 记录最后进入的探针 */
    InterlockedIncrement(&g_cnt_shake);

    memcpy(&f, &str_bits, 4);
    memcpy(&amp, &fscale_bits, 4);
    now = GetTickCount();

    /* 游戏自身的震屏强度倍率(相机 +0x7E0, 由 0x0198F770 写入)。
     * 只接受合理区间, 读不到/异常就按 1.0, 绝不用 0 把正常震动掐掉。 */
    if (cam && mem_readable((const void *)(cam + S4_SHAKE_CAM_STR_OFF), 4)) {
        memcpy(&scale, (const void *)(cam + S4_SHAKE_CAM_STR_OFF), 4);
        if (!(scale > 0.05f && scale < 4.0f)) scale = 1.0f;
    }

    /* 第一次见到某个调用者 -> 记一条, 用于还原"震屏来源表" */
    for (i=0; retaddr && i<16; ++i) {
        DWORD seen = (DWORD)InterlockedCompareExchange(&srcSeen[i], (LONG)retaddr, 0);
        if (seen == retaddr) break;
        if (!seen) {
            vib_log(LOG_INFO, "[SHKSRC] ret=%08X cam=%08X str=%.3f dur=%lu prio=%lu amp=%.3f scale=%.3f",
                    retaddr, cam, f, dur_ms, prio, amp, scale);
            break;
        }
    }

    if (g_cfg_loglevel >= LOG_DIAG) {
        static DWORD last_log = 0;
        if (now - last_log >= 200) {
            last_log = now;
            vib_log(LOG_DIAG, "[SHK] str=%.3f dur=%lu prio=%lu en=%lu(真实 a8, 0 路径不直接发) amp=%.3f scale=%.3f ret=%08X",
                    f, dur_ms, prio, enable, amp, scale, retaddr);
        }
    }

    /* a8 是真实的开关/路径参数，不是栈残：
     *   a8=0 且 cam+0x7B0 非 0 -> 原函数直接早退，本次没有新震屏；
     *   a8=0 且 cam+0x7B0 为 0 -> 原函数转入默认 helper(0x0198EE20)，
     *       helper 会递归调用本入口并传 a8=1；真正生效的默认参数在内层；
     *   a8=1 -> 正常震屏/优先级仲裁路径。
     * stub 在 trampoline 前采集，因此外层 a8=0 不是已生效事件；只接 a8=1。
     * 默认震屏内层调用仍会命中并保留用户设置的强度/时长。 */
    if (!g_cameraEvent || !cam || !(BYTE)enable) return;
    if ((BYTE)layer && !(BYTE)fscale_bits) {
        DWORD mode, addr = cam + S4_SHAKE_CAM_MODE_OFF;
        if (addr < cam || !mem_readable((const void *)addr, 4)) return;
        memcpy(&mode, (const void *)addr, 4);
        if (mode) return; /* 本次只仲裁，不写新的强度和时长 */
    }
    if (!(f > 0.0f)) return;
    if (f > 16.0f) return;   /* 明显不是强度(指针/整数被误当 float) */

    dur = dur_ms;
    if (!dur || dur > 3000) return;   /* 实测 a2=100; 异常值兜底 */

    s = (int)(f * scale * (100.0f / S4_SHAKE_STRENGTH_REF) + 0.5f);
    if (s < 5)   s = 5;
    if (s > 100) s = 100;

    LONG previous = InterlockedCompareExchange(&last_tick, 0, 0);
    if ((previous && now - (DWORD)previous < 60) ||
        InterlockedCompareExchange(&last_tick, (LONG)now, previous) != previous) return;

    if (g_cameraEvent == 21) emit_event(kProbe[PB_SHAKE].level, VEV_KILL, 1, 1, "shake", NULL);
    else emit_event(kProbe[PB_SHAKE].level, VEV_SHAKE_SCREEN, (DWORD)s, dur, "shake", NULL);
}

/* ============================================================
 * 事件源: 伤害飘字类型 (0x0087F8C0 fontCreate initializer)
 * ------------------------------------------------------------
 * 这是 90JP idx4 fontCreate 在 S4A21 的同构落点。飘字对象的类型标志位在
 * 第 5 个栈参(a5=[ebp+0x18]), 六位分类与 90JP/90US 完全一致:
 *   0x20 / 0x10 / 0x08 / 0x04 / 0x01 / 0x02
 * 一次飘字只计一支(优先级序), 0x40 是 dstr 文本位不参与。
 *
 * 与其它事件不同, FONT 天然需要"聚合": 同一次命中可能连续创建多条飘字,
 * 90JP/90US 都是 6~12ms 冲刷成一条 `VEV_FONT(strength=位, count=条数)`。
 * 本实现按 R2 的采集线程节拍(50ms)冲刷, 时间戳最多晚 50ms, 只影响 FONT,
 * 其它事件仍然是回调内直接入环。 */
static const DWORD kFontBits[6] = { 0x20, 0x10, 0x08, 0x04, 0x01, 0x02 };
static volatile LONG g_fontCnt[6];

#define FONT_RET_SLOTS 16
static DWORD g_fontRet[FONT_RET_SLOTS];
static DWORD g_fontRetCnt[FONT_RET_SLOTS];
static DWORD g_fontRetBits[FONT_RET_SLOTS];

void __cdecl vib_dispatch_font(DWORD bits, DWORD retaddr)
{
    static volatile LONG first = 0;
    int i, freeSlot = -1;

    vib_dbg_probe(PB_FONT);
    InterlockedIncrement(&g_cnt_font);
    bits &= 0xFFu;

    for (i = 0; i < FONT_RET_SLOTS; i++) {
        if (g_fontRet[i] == retaddr) {
            g_fontRetCnt[i]++;
            g_fontRetBits[i] |= bits;
            break;
        }
        if (!g_fontRet[i] && freeSlot < 0) freeSlot = i;
    }
    if (i == FONT_RET_SLOTS && freeSlot >= 0) {
        g_fontRet[freeSlot] = retaddr;
        g_fontRetCnt[freeSlot] = 1;
        g_fontRetBits[freeSlot] = bits;
    }

    if (InterlockedCompareExchange(&first, 1, 0) == 0)
        vib_log(LOG_INFO, "[FONT] first call bits=%02lX ret=%08lX",
                (unsigned long)bits, (unsigned long)retaddr);

    bits &= ~0x40u;                 /* dstr 文本位不参与伤害分类 */
    for (i = 0; i < 6; i++) {
        if (bits & kFontBits[i]) {
            InterlockedIncrement(&g_fontCnt[i]);
            return;                 /* 单一主分类, 与 90JP 手感一致 */
        }
    }
}

/* 由 hooks_tick(50ms) 调用: 把累计的六路计数冲刷成 VEV_FONT 事件。
 * 每 30s 打一次来源直方图, 供标定"自身状态流"(城镇里恒定增长的 ret)。 */
static void flush_font_counts(DWORD now)
{
    static DWORD lastDump = 0;
    int i;

    for (i = 0; i < 6; i++) {
        LONG n = InterlockedExchange(&g_fontCnt[i], 0);
        if (n > 0)
            emit_event(kProbe[PB_FONT].level, kProbe[PB_FONT].emit_type,
                       kFontBits[i], (DWORD)n, "font", NULL);
    }

    if (!lastDump) { lastDump = now; return; }
    if (now - lastDump < 30000) return;
    lastDump = now;
    if (g_cfg_loglevel < LOG_DIAG) return;
    for (i = 0; i < FONT_RET_SLOTS; i++) {
        if (g_fontRet[i])
            vib_log(LOG_DIAG, "[FNTRET] ret=%08lX cnt=%lu bits=%02lX",
                    (unsigned long)g_fontRet[i], (unsigned long)g_fontRetCnt[i],
                    (unsigned long)g_fontRetBits[i]);
    }
}

/* ============================================================
 * 事件源: 字符串解码 (诊断用, 不发事件)
 * ------------------------------------------------------------
 * 这是"整函数替换"桩: 桩把 (enc, charset) 原样交给 C, C 经 trampoline
 * 跑原函数并把返回值原样返回。只看前 16 字节 hex, 不解引用未验证的指针。
 * 2026-12-09 修: 桩曾把两个 cdecl 参数压反 -> read 0x3 崩溃; 现已有实参断言。
 * ============================================================ */
void *__cdecl vib_dispatch_dstr(const char *enc, int charset)
{
    typedef void *(__cdecl *FnDstr)(const char *, int);
    FnDstr orig = (FnDstr)g_tramp[PB_DSTR];
    void *ret;

    vib_dbg_probe(PB_DSTR);
    InterlockedIncrement(&g_cnt_dstr);
    if (!orig) return NULL;
    ret = orig(enc, charset);

    if (g_cfg_loglevel >= LOG_DIAG && ret && mem_readable(ret, 16)) {
        static DWORD last = 0;
        DWORD now = GetTickCount();
        if (now - last >= 200) {
            const unsigned char *b = (const unsigned char *)ret;
            last = now;
            vib_log(LOG_DIAG, "[STR] cs=%d ret=%08X  %02X %02X %02X %02X %02X %02X %02X %02X",
                    charset, (unsigned)(DWORD_PTR)ret,
                    b[0], b[1], b[2], b[3], b[4], b[5], b[6], b[7]);
        }
    }
    return ret;
}

/* ============================================================
 * 采集线程周期任务: 只做保活与统计, 绝不在这里补发事件
 * ============================================================ */
static DWORD last_probe_age(void)
{
    int i;
    DWORD best = 0xFFFFFFFFu, a;
    for (i = 0; i < (int)PB_COUNT; i++) {
        a = vib_dbg_probe_age(i);
        if (a < best) best = a;
    }
    return best;
}

/* ============================================================
 * 钩子自检: 目标处的那条 E9 还在不在?
 * ------------------------------------------------------------
 * 真机上 01054030 原本已被别的插件钩住, 我们是"接力"上去的。
 * 这类插件如果周期性校验并恢复自己的钩子, 我们的 E9 就会被盖掉 ——
 * 表现是"游戏正常但完全没震动"。这里每秒自检一次, 发现被盖就记日志并重装。
 * ============================================================ */
static DWORD g_reinstall_last[PB_COUNT];

static void hooks_verify(DWORD now)
{
    int i;

    for (i = 0; i < PB_COUNT; i++) {
        DWORD t, exp;
        const BYTE *b;

        if (!g_slot[i].installed) continue;
        t = g_slot[i].target;
        exp = (DWORD)(DWORD_PTR)kProbe[i].stub - (t + 5);
        if (!mem_readable((const void *)t, 5)) continue;
        b = (const BYTE *)t;
        if (b[0] == 0xE9 && *(const int *)(b + 1) == (int)exp) continue;   /* 正常 */

        if (g_reinstall_last[i] && now - g_reinstall_last[i] < 5000) continue;
        g_reinstall_last[i] = now;

        vib_log(LOG_ERR, "[HOOK] %-8s 被覆盖! 现值=%02X %02X %02X %02X %02X -> 重装",
                kProbe[i].name, b[0], b[1], b[2], b[3], b[4]);
        {
            DWORD old = 0, ign = 0;
            if (VirtualProtect((void *)t, 5, PAGE_EXECUTE_READWRITE, &old)) {
                *(BYTE *)t = 0xE9;
                *(int *)(t + 1) = (int)exp;
                FlushInstructionCache(GetCurrentProcess(), (void *)t, 5);
                VirtualProtect((void *)t, 5, old, &ign);
            }
        }
    }
}

/* ============================================================
 * 槽评分轮询: 命中第一击/破甲(槽4+5) 与 浮空(槽10+14)
 * ------------------------------------------------------------
 * 90JP collector.c::poll_slots_jp 同构。槽函数 0x01940800 对
 * slot>=0x11 或 idx>=8 会走 CRT 非法参数处理器(0xC0000417 直接杀进程),
 * 所以调用前自己门禁, 槽号/idx 全是常量。
 *   破甲/命中第一击: (槽4+槽5) 正增量 -> VEV_ARMOR_BREAK(19)
 *   浮空追击:        (槽10+槽14) 正增量 -> 只打日志; ini Aerial=1 才发
 *                     VEV_AERIAL(18) —— 90JP 实测该槽每次释放技能都增量, 已停发。
 * ============================================================ */
typedef DWORD (__attribute__((thiscall)) *FnSlotIdx)(DWORD pl);
typedef float (__attribute__((thiscall)) *FnSlotVal)(DWORD obj, DWORD slot, DWORD idx);

static LONG  s_armorLast = -1, s_aerialLast = -1;
static DWORD s_slotTick = 0;
static int   s_slotState = 0;

void hooks_poll_slots(void)
{
    static const BYTE sig[] = S4_SCORE_SLOT_SIG;
    DWORD now = GetTickCount(), obj, pl, vt, fnp, idx;
    float v4, v5, a10, a14;
    LONG cur, d;

    if (now - s_slotTick < 100) return;
    s_slotTick = now;

    if (s_slotState == 0) {
        const void *fn = (const void *)s4_client_addr(S4_SCORE_SLOT);
        if (!mem_readable(fn, sizeof sig) || memcmp(fn, sig, sizeof sig) != 0) {
            s_slotState = -1;
            vib_log(LOG_ERR, "[SLOT] 槽评分签名不符, 该通道停用(其它通道不受影响)");
            return;
        }
        s_slotState = 1;
        vib_log(LOG_INFO, "[SLOT] 槽评分轮询启用 fn=%08X", (unsigned)S4_SCORE_SLOT);
    }
    if (s_slotState < 0) return;

    obj = *(volatile DWORD *)s4_client_addr(S4_SCORE_OBJ_GLOBAL);
    if (!obj || !mem_readable((const void *)obj, 0xC10)) return;
    pl = *(volatile DWORD *)s4_client_addr(S4_CHAR_GLOBAL);
    if (!pl || !mem_readable((const void *)pl, 4)) return;
    vt = *(const DWORD *)pl;
    if (!vt || !mem_readable((const void *)(vt + S4_PLAYER_VT_IDX_LOCAL), 4)) return;
    fnp = *(const DWORD *)(vt + S4_PLAYER_VT_IDX_LOCAL);
    if (!fnp || !mem_readable((const void *)fnp, 4)) return;

    vib_dbg_probe(PB_RANK);   /* 崩溃取证: 裸调游戏函数前先记一笔 */
    idx = ((FnSlotIdx)(DWORD_PTR)fnp)(pl);
    if (idx >= 8) return;

    v4  = ((FnSlotVal)(DWORD_PTR)s4_client_addr(S4_SCORE_SLOT))((DWORD)obj, S4_SCORE_SLOT_ARMOR,    idx);
    v5  = ((FnSlotVal)(DWORD_PTR)s4_client_addr(S4_SCORE_SLOT))((DWORD)obj, S4_SCORE_SLOT_BREAK,    idx);
    a10 = ((FnSlotVal)(DWORD_PTR)s4_client_addr(S4_SCORE_SLOT))((DWORD)obj, S4_SCORE_SLOT_AERIAL_A, idx);
    a14 = ((FnSlotVal)(DWORD_PTR)s4_client_addr(S4_SCORE_SLOT))((DWORD)obj, S4_SCORE_SLOT_AERIAL_B, idx);

    cur = (LONG)(v4 + v5);
    if (s_armorLast < 0) s_armorLast = cur;
    else if (cur > s_armorLast) {
        d = cur - s_armorLast;
        s_armorLast = cur;
        emit_event(EV_RE, VEV_ARMOR_BREAK, (DWORD)d, 1, "armor", NULL);
        if (g_cfg_loglevel >= LOG_DIAG)
            vib_log(LOG_DIAG, "[SLOT] 命中第一击 +%ld idx=%lu", (long)d, (unsigned long)idx);
    } else s_armorLast = cur;

    cur = (LONG)(a10 + a14);
    if (s_aerialLast < 0) s_aerialLast = cur;
    else if (cur > s_aerialLast) {
        d = cur - s_aerialLast;
        s_aerialLast = cur;
        if (g_cfg_loglevel >= LOG_DIAG)
            vib_log(LOG_DIAG, "[AERIAL] +%ld idx=%lu (Aerial=%d)",
                    (long)d, (unsigned long)idx, g_cfg_aerial);
        if (g_cfg_aerial)
            emit_event(EV_RE, VEV_AERIAL, (DWORD)d, 1, "aerial", NULL);
    } else s_aerialLast = cur;
}

void hooks_tick(DWORD now)
{
    static DWORD last_hb = 0;
    static int   hb_n = 0;
    DWORD gap;

    gap = (hb_n < 3) ? 5000u : 30000u;   /* 前 3 次 5s 一报: 越早看到存活越好定位 */
    hooks_verify(now);                    /* 每次进来都自检(7 次读内存), 发现被盖立即重装 */
    hooks_poll_rank();                    /* 评分等级轮询(内部 120ms 节流, 不依赖心跳) */
    hooks_poll_slots();                   /* 槽评分: 命中第一击/破甲(100ms 节流) */
    flush_font_counts(now);               /* 飘字计数 -> VEV_FONT(50ms 聚合冲刷) */
    if (!last_hb) { last_hb = now; return; }   /* 第一次调用只记基线, 不立刻刷心跳 */
    if (now - last_hb < gap) return;
    last_hb = now;
    hb_n++;
    vib_log(LOG_INFO, "[HB] hit=%ld(me=%ld) back=%ld die=%ld rank=%ld hp=%ld move=%ld "
                      "shk=%ld font=%ld dstr=%ld emit=%ld | 距上次探针=%ld ms",
            (long)g_cnt_hit, (long)g_cnt_hit_self, (long)g_cnt_back, (long)g_cnt_die,
            (long)g_cnt_rank, (long)g_cnt_hp, (long)g_cnt_move, (long)g_cnt_shake,
            (long)g_cnt_font, (long)g_cnt_dstr, (long)g_emitted, (long)last_probe_age());
}
