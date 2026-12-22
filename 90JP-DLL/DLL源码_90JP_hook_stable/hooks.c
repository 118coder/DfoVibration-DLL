/* ============================================================
 * 90JP (ARAD.exe "终末之光：前") 震动采集 - x86 inline hook 引擎 + 采集
 * ============================================================
 * 架构承自 90US hooks.c; 但地址、序言(sig)、hookLen 全部换成 90JP 实测值:
 *   - 每个探针装前 memcmp 序言; 不符则 REFUSE(不装) —— 防版本错配跳飞。
 *   - hookLen 落在 x86 指令边界(已用 capstone 离线审计, 见 report/audit 输出)。
 *   - 裸调游戏函数(rank_dmg/rank_level/slot_score)前有门禁:
 *       序言校验 + 评分对象/vtable 链校验 + 目标在主模块内 + 目标字节非填充。
 *   - 轻 hook / 重轮询 / 聚合冲刷: hook 回调只做原子计数, 采集线程 6ms 冲刷。
 * ============================================================ */
#include <windows.h>
#include <tlhelp32.h>
#include "hooks.h"
#include "common/vib_protocol.h"

/* 汇编 stub 符号(C 侧无下划线, 汇编侧带) */
extern void vib_stub_0(void);
extern void vib_stub_1(void);
extern void vib_stub_2(void);
extern void vib_stub_3(void);
extern void vib_stub_4(void);
extern void vib_stub_5(void);
extern void vib_stub_6(void);

void *vib_tramp_0, *vib_tramp_1, *vib_tramp_2, *vib_tramp_3,
     *vib_tramp_4, *vib_tramp_5, *vib_tramp_6;

/* 采集输出(由 dfovib.c 提供) */
extern void dll_log2(const char *fmt, ...);
extern void vib_collect(int type, DWORD strength, DWORD tick, DWORD count);
extern volatile LONG g_ringReady;

volatile LONG g_emitKill = 0;       /* VEV_KILL(21)  赛季震屏 */
volatile LONG g_emitTgtDie = 0;     /* VEV_TARGET_DIE(2)  怪物死亡 */
volatile LONG g_emitFinalKill = 0;  /* VEV_FINAL_KILL(17) BOSS 击杀 */

/* ============================================================
 * 探针描述表: 目标地址 / hookLen / 序言 sig / 名称
 * 每个 hookLen 均已对 ARAD.exe 反汇编确认落在指令边界。
 * ============================================================ */
#define PROBE_HOOKLEN_MAX 12

typedef struct {
    DWORD target;
    int   hookLen;
    BYTE  sig[PROBE_HOOKLEN_MAX];
    const char *name;
    int   ordinal;      /* stub 索引(与 g_stubs 对应) */
} ProbeDesc;

static const ProbeDesc g_probes[HOOK_COUNT] = {
    /* idx0 飘字创建入口(cdecl 9 参)。序言 55 8B EC 6A FF 68 <SEH imm32> → hookLen 10 */
    { JP_FN_FONT_CREATE, 10,
      { 0x55,0x8B,0xEC,0x6A,0xFF,0x68,0x36,0xA6,0x4B,0x03 }, "fontCreate", 0 },
    /* idx1 怪物死亡上报(thiscall)。序言 55 8B EC 6A FF 68 <SEH imm32> → hookLen 10 */
    { JP_FN_MONSTER_DIE, 10,
      { 0x55,0x8B,0xEC,0x6A,0xFF,0x68,0x9C,0xB6,0x4A,0x03 }, "monsterDeath", 1 },
    /* idx2 BOSS 击杀震屏(thiscall)。序言 .. 56 8B F1 FF 15 <imm32>
     * ⚠ hookLen 必须 12(call [imm32] 是 6 字节, 10 会切在中间 → 崩溃) */
    { JP_FN_BOSS_KILL, 12,
      { 0x55,0x8B,0xEC,0x56,0x8B,0xF1,0xFF,0x15,0xDC,0x11,0x76,0x03 }, "bossKillShake", 2 },
    /* idx3 赛季震屏 setter【体内】(见 vib_protocol.h JP_FN_SEASON_BODY)。
     * 官方 AradSeasonShake.dll 20B 补丁恰好覆盖入口..0x01EC95F3, 函数体
     * 不碰不校验 ⇒ 体内 hook 与其永不重叠(2026-10-27 官方 .rdata 描述表
     * 逐字节实证)。sig = mov [esi+0x118],edi, hookLen 6。 */
    { JP_FN_SEASON_BODY, 6,
      { 0x89,0xBE,0x18,0x01,0x00,0x00 }, "seasonShakeBody", 3 },
    /* idx4 震屏核心(thiscall)。序言 .. 8A 45 24 56 8B F1 84 C0 → hookLen 11(切在 75 前) */
    { JP_FN_SHAKE_CORE, 11,
      { 0x55,0x8B,0xEC,0x8A,0x45,0x24,0x56,0x8B,0xF1,0x84,0xC0 }, "shakeCore", 4 },
    /* idx5 震屏收口(thiscall)。序言 55 8B EC 8B 45 2C → hookLen 6 */
    { JP_FN_SHAKE_SCREEN, 6,
      { 0x55,0x8B,0xEC,0x8B,0x45,0x2C }, "shakeScreen", 5 },
    /* idx6 相机写 setter(thiscall)。序言 55 8B EC 51 8A 45 08 56 8B F1 → hookLen 10 */
    { JP_FN_CAM_SETTER, 10,
      { 0x55,0x8B,0xEC,0x51,0x8A,0x45,0x08,0x56,0x8B,0xF1 }, "camSetter", 6 },
};

/* ---- v1: 发布版只装"会真正发事件"的探针 ----
 *   0 fontCreate    → FONT 六位(手感绝对主力)
 *   1 monsterDeath  → VEV_TARGET_DIE(2)
 *   2 bossKillShake → VEV_FINAL_KILL(17)
 *   3 seasonShake   → VEV_KILL(21)  (JP 用户既定: 震屏走 KILL 通道)
 * 4/5/6 (shakeCore/shakeScreen/camSetter) 发布版零发射 → 默认不装(省三次游戏线程往返)。
 * 需要标定时把 g_keep[idx] 置 1 即可恢复 hook 与日志。 */
/* v3.0.0 稳定性收敛:
 *   0 fontCreate    -> FONT 命中/受击/暴击等
 *   1 monsterDeath  -> VEV_TARGET_DIE
 *   2 bossKillShake -> 锚点保留但默认关闭：BOSS 也走 monsterDeath，无需重复发 FINAL_KILL
 *   3 seasonShakeBody -> VEV_KILL(21)
 * 4/5/6 仍为诊断保留，默认关闭。 */
static const BYTE g_keep[HOOK_COUNT] = { 1, 1, 0, 1, 0, 0, 0 };
static int probe_should_skip(int idx);

/* ---- 与官方 DLL 的 hook 冲突表(2026-10-27 修订) ----
 * 官方"全局震动调节" AradSeasonShake.dll 的 .rdata 内嵌 hook 描述表
 * (每项 = 目标VA + 原始字节 + hookLen + 类别), 共 4 个目标:
 *     类1 赛季额外命中   0x01EC95E0 (L=20)   ← 函数入口
 *     类2 普通技能       0x01EC9660 (L=19)
 *     类3 地图/动画脚本  0x01EC9890 (L=9)
 *     类4 横纵分离震屏   0x019543B0 (L=12)
 * 其中只有 0x01EC95E0 与我们原探针3重叠。v1.9.7 的做法是检测到官方
 * 模块就让位(VEV_KILL 停发); v1.9.8 起探针3 移到函数体内 0x01EC95F4,
 * 与官方入口补丁不重叠, 双方共存 ⇒ 本表清空, 让位机制保留给未来冲突。
 * 铁律(用户 2026-10-27): 本 DLL 绝不能影响其他 mod —— 冲突的永远让
 * 的是我们, 且优先改 hook 点而不是停发数据。 */
typedef struct { const char *dll; int probe; const char *why; } HookConflict;
static const HookConflict g_hookConflicts[] = {
    /* 2026-10-27 起为空: 探针3 已移入函数体, 与官方入口补丁不重叠。 */
};
static DWORD g_yieldMask;              /* 运行期算出的让位掩码(位=探针序号) */

/* 在 hooks_install 前调用: 检测同进程的官方 DLL, 生成让位掩码。
 * 时机: collector 线程在 bootstrap Sleep(250ms) 之后, 此时 bridge 已把
 * 全部用户 DLL LoadLibrary 完毕(实测间隔 ~130ms), GetModuleHandle 可靠。 */
static DWORD hooks_compute_yield_mask(void)
{
    DWORD m = 0;
    int i;
    for (i = 0; i < (int)(sizeof(g_hookConflicts)/sizeof(g_hookConflicts[0])); i++) {
        if (GetModuleHandleA(g_hookConflicts[i].dll)) {
            m |= (1u << g_hookConflicts[i].probe);
            dll_log2("[CONFLICT] %s present -> yield probe %d (%s)",
                     g_hookConflicts[i].dll, g_hookConflicts[i].probe, g_hookConflicts[i].why);
        }
    }
    return m;
}

/* ============================================================
 * 内存读工具势(全部先 VirtualQuery 预检, 不触页)
 * ============================================================ */
static int mem_ok(DWORD a)
{
    MEMORY_BASIC_INFORMATION mbi;
    if (!a) return 0;
    if (VirtualQuery((LPCVOID)a, &mbi, sizeof(mbi)) == 0) return 0;
    if (mbi.State != MEM_COMMIT) return 0;
    if (mbi.Protect & (PAGE_NOACCESS | PAGE_GUARD)) return 0;
    return 1;
}
static DWORD rd(DWORD a) { return mem_ok(a) ? *(volatile DWORD *)a : 0; }

/* ============================================================
 * 事件采集(font 六位主分类 + 聚合冲刷)
 * ============================================================ */
/* FONT 位计数桶(序与 90US 一致: DOT>SPC>STATE>FX>HIT>HURT) */
static volatile LONG g_fnt[6];
static const DWORD FONT_BITS[6] = { 0x20, 0x10, 0x08, 0x04, 0x01, 0x02 };

/* 玩家自身状态流(城镇 4~5 条/秒恒定, 与战斗无关) → 整条丢弃 */
#define FONT_RET_SELFSTATE 0x01E72AADu

/* 飘字创建入口分发: 与 90US vib_dispatch_common_hit 同构 —— 单一主分类,
 * else-if 优先级链(一次事件只计优先级最高的一支), 完全不判 host。
 * 第 5 参 = 返回地址(retaddr), 用于过滤"玩家自身状态流"。
 * ⚠ 参数顺序/个数必须与 hooks_asm.s 的 _vib_stub_0 压栈一致。
 *
 * ★ 2026-10-21 重验证(复核报告_20261021.md §4.2) —— 以下两条【尚未实施】:
 *   1) a6 是位掩码，但游戏自己用 `test byte [ebp+0x18], N`，只测低字节。
 *      按 DWORD 分类会把高 24 位垃圾计入，使取值种类虚增("52 种取值"的来源)。
 *      ⇒ 应改为 `a6 &= 0xFF;`
 *   2) 位 0x40 走完全独立的"带自定义文本"路径(0xD8391D 置位 -> call 0x2D6BE00
 *      dstr_unwrap -> 格式化)，★ 不进入 0xD827F0..0xD829D8 的类型索引链 ★。
 *      ⇒ 应先 `if (a6 & 0x40) return;` 再走 6 位链，否则"文本类飘字"会混进伤害统计。
 *   未实施原因: 当前源码与已部署产物(md5 5c14c2af)必须保持一致，改动需重新构建+实机验证。 */
void __cdecl vib_dispatch_common_hit(void *obj, DWORD a2, DWORD a3, DWORD a6, DWORD retaddr)
{
    int i;
    (void)obj; (void)a2; (void)a3;   /* 与 90US 一致: 不判 host */
    if (retaddr == FONT_RET_SELFSTATE) return;   /* 自身状态流(城镇 4~5 条/秒)丢弃 */
    /* v3.0.0 采用 2026-10-21 复核结论: 只按低字节分类，0x40 是独立文本路径。 */
    a6 &= 0xFFu;
    if (a6 & 0x40u) return;
    for (i = 0; i < 6; i++) {
        if (a6 & FONT_BITS[i]) { InterlockedIncrement(&g_fnt[i]); return; }
    }
}

/* 采集线程每 6ms 冲刷: 取各桶增量并发送 count=真实累计(手感与 90US 对齐) */
void vib_flush_counts(void)
{
    int i;
    DWORD now = GetTickCount();
    for (i = 0; i < 6; i++) {
        LONG n = InterlockedExchange(&g_fnt[i], 0);
        if (n > 0) vib_collect(VEV_FONT, FONT_BITS[i], now, (DWORD)n);
    }
}

/* ============================================================
 * 震屏采集(stub4/5): 90US 侧技能震动/镜头震动全部搁置, JP 同样不发事件,
 * 仅保留采集点与诊断日志(发布版零发射)。赛季震屏 idx3 走 KILL(21)。
 * ============================================================ */
void __cdecl vib_dispatch_shake(int idx, DWORD str_bits, DWORD time_ms, DWORD retaddr)
{
    /* 【已搁置】与 90US 一致: SKILL_HIT(24)/SHAKE_SCREEN(22) 不发。
     * 采集点保留, 将来放开 vib_collect 即可恢复。 */
    (void)idx; (void)str_bits; (void)time_ms; (void)retaddr;
}

/* 赛季震屏 setter【体内观测】(idx3): 原生振幅 ~4 / 时长 750ms → VEV_KILL(21)。
 * 按用户既定决策, 震屏统一走 KILL(21)(「释放技能」滑块)。
 *
 * 参数来源(hooks_asm.s _vib_stub_3): 在 0x01EC95F4 处,
 *   obj = ESI(this=场景), amp = EDI(入口 arg1), dur = EAX(入口 arg2)。
 * 0x01EC95E0 是 2 参整数 setter(ret 8), 函数体:
 *   mov [esi+0x118],arg1 ; mov [esi+0x11C],arg1 ; mov [esi+0x120],arg2
 * 全镜像 348 个调用点(几乎每个技能/动作都调)。
 * 语义备注(复核报告_20261021.md §2.2): 每次调用即打一发"释放技能",
 * 高频技能会连续触发 —— 与宿主既定映射一致, 保持不变。 */
void __cdecl vib_dispatch_season(void *obj, DWORD amp, DWORD dur)
{
    (void)obj; (void)dur;
    if (amp > 0) {
        vib_collect(VEV_KILL, 1, GetTickCount(), 1);
        g_emitKill++;
    }
}

/* 相机写 setter(idx6): 词条震屏, 诊断保留, 零发射 */
void __cdecl vib_dispatch_camsetter(void *obj, DWORD flag, DWORD str_bits)
{
    (void)obj; (void)flag; (void)str_bits;
}

/* BOSS 击杀震屏(idx2) → VEV_FINAL_KILL(17)
 *
 * ★★ 2026-10-21 重验证: 这个锚点的语义判定是【错的】★★
 *   实测 0x01ECC6A0 是一个 3 参整数 setter (ret 0xC), 函数体只做:
 *       mov [esi+0x7EC], GetTickCount()          ; +0x7EC = 当前 tick
 *       add eax, arg1
 *       mov [esi+0x7F0], eax                     ; +0x7F0 = tick + arg1 (时长)
 *       mov [esi+0x7F4], arg2                    ; +0x7F4 = arg2
 *       ... 3 次 call 0x2DB2FC0 ; arg3 当 bool ...
 *   全镜像仅 6 个调用点, 全部同形: push (isSelf?1:0) ; push 30 ; push 6000。
 *   它更像"给对象设置一个 30s/6000 单位的时间窗口", 不是击杀事件。
 *   ⇒ 现状问题: 参数里带"是不是玩家自己", 玩家自身触发时也会打 FINAL_KILL。
 *   ⇒ 建议: 摘掉该探针。证据: 复核报告_20261021.md §2.2 */
void __cdecl vib_dispatch_bosskill(void *obj, DWORD is_self, DWORD retaddr)
{
    (void)obj;
    /* v3.0.1: 0x01ECC6A0 全镜像有 6 个调用点，不能见到调用就发 FINAL_KILL。
     * 只有 BOSS 击杀判定链 0x026E46A0 内的调用点（call 后返回 0x026E472D）
     * 才是最终击杀；其它 5 个普通演出/自身触发调用点全部忽略。 */
    if (retaddr != 0x026E472DU) return;
    (void)is_self;
    vib_collect(VEV_FINAL_KILL, 100, GetTickCount(), 1);
    g_emitFinalKill++;
}

/* ============================================================
 * 怪物死亡采集(idx1): 门禁 (this != 玩家) && ([this+0x258] == 0)
 * +0x258 = 死亡上报标记, 首次上报时为 0; 建筑不走此上报路径。
 * ============================================================ */
static volatile DWORD g_playerCache = 0;

void __cdecl vib_dispatch_targetdie(void *obj)
{
    DWORD pl;
    if (!obj) return;
    /* v3.0.0: 每次读取当前玩家全局，避免换角色/重建对象后旧缓存误判。 */
    pl = rd(JP_PLAYER_OBJ);
    if (pl) g_playerCache = pl;
    if (pl && (DWORD)obj == pl) return;                 /* 玩家自身死亡: 忽略 */
    if (!mem_ok((DWORD)obj + JP_OFF_DIED_FLAG)) return;
    if (*(volatile BYTE *)((DWORD)obj + JP_OFF_DIED_FLAG) != 0) return;  /* 已上报: 跳过 */
    vib_collect(VEV_TARGET_DIE, 100, GetTickCount(), 1);
    g_emitTgtDie++;
}

/* 评分等级写入分发(接口保留; 轮询侧直接发事件, 此处不装 hook) */
void __cdecl vib_dispatch_rank(void *obj, DWORD level)
{
    (void)obj; (void)level;
}

/* ============================================================
 * hook 安装 (sig 校验 + 指令边界 hookLen + trampoline)
 * ============================================================ */
typedef struct {
    DWORD target;
    BYTE  original[PROBE_HOOKLEN_MAX];
    int   hookLen;
    void *stub;
    void **trampVar;
    int   installed;
    int   probeIdx;
} HookCtx;

static HookCtx   g_hooks[HOOK_COUNT];
static int       g_installed = 0;
static BYTE     *g_page = NULL;

static void *_g_stubs[HOOK_COUNT] = {
    (void *)vib_stub_0, (void *)vib_stub_1, (void *)vib_stub_2,
    (void *)vib_stub_3, (void *)vib_stub_4, (void *)vib_stub_5,
    (void *)vib_stub_6,
};
static void **const g_trampVars[HOOK_COUNT] = {
    &vib_tramp_0, &vib_tramp_1, &vib_tramp_2, &vib_tramp_3,
    &vib_tramp_4, &vib_tramp_5, &vib_tramp_6,
};

/* targets 参数: 传入 g_hookTargets(或子集)。安装时按 target 值反查探针描述,
 * 页面/序言/长度均以探针表为准(调用方只需给地址)。 */
/* ------------------------------------------------------------
 * v3.0.0 安全写代码页:
 *   1) 暂停本进程其它线程；
 *   2) 检查所有线程 EIP 不在 [target, target+len) 内（避免暂停在
 *      被覆盖指令中间，恢复后执行残片）；
 *   3) 写入补丁并 FlushInstructionCache，回读校验；
 *   4) 恢复线程。
 * 返回 1=成功, 0=失败, -2=有线程正在目标区间（调用方可重试）。
 * ------------------------------------------------------------ */
#define VIB_SUSP_MAX 256
static int safe_patch_bytes(DWORD tgt, const BYTE *bytes, const BYTE *revert, int len)
{
    HANDLE hs[VIB_SUSP_MAX];
    int n = 0, i, aborted = 0, conflict = 0, done = 0;
    DWORD mypid = GetCurrentProcessId();
    DWORD mytid = GetCurrentThreadId();
    HANDLE snap;
    THREADENTRY32 te;
    DWORD oldProt = 0;

    snap = CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD, 0);
    if (snap == INVALID_HANDLE_VALUE) return 0;
    te.dwSize = sizeof(te);
    if (Thread32First(snap, &te)) {
        do {
            HANDLE th;
            if (te.th32OwnerProcessID != mypid || te.th32ThreadID == mytid) continue;
            if (n >= VIB_SUSP_MAX) { aborted = 1; break; }
            th = OpenThread(THREAD_SUSPEND_RESUME | THREAD_GET_CONTEXT | THREAD_QUERY_INFORMATION,
                            FALSE, te.th32ThreadID);
            if (!th) { aborted = 1; break; }
            if (SuspendThread(th) == (DWORD)-1) { CloseHandle(th); aborted = 1; break; }
            hs[n++] = th;
        } while (Thread32Next(snap, &te));
    }
    CloseHandle(snap);

    if (!aborted) {
        for (i = 0; i < n; i++) {
            CONTEXT ctx;
            ctx.ContextFlags = CONTEXT_CONTROL;
            if (GetThreadContext(hs[i], &ctx)) {
                if (ctx.Eip >= tgt && ctx.Eip < tgt + (DWORD)len) { conflict = 1; break; }
            }
        }
        if (!conflict) {
            if (VirtualProtect((LPVOID)(UINT_PTR)tgt, (SIZE_T)len,
                               PAGE_EXECUTE_READWRITE, &oldProt)) {
                int j;
                for (j = 0; j < len; j++) ((volatile BYTE *)(UINT_PTR)tgt)[j] = bytes[j];
                FlushInstructionCache(GetCurrentProcess(), (LPCVOID)(UINT_PTR)tgt, (SIZE_T)len);
                if (memcmp((const void *)(UINT_PTR)tgt, bytes, (size_t)len) == 0) {
                    done = 1;
                } else if (revert) {
                    for (j = 0; j < len; j++) ((volatile BYTE *)(UINT_PTR)tgt)[j] = revert[j];
                    FlushInstructionCache(GetCurrentProcess(), (LPCVOID)(UINT_PTR)tgt, (SIZE_T)len);
                }
                VirtualProtect((LPVOID)(UINT_PTR)tgt, (SIZE_T)len, oldProt, &oldProt);
            }
        }
    }
    for (i = n - 1; i >= 0; i--) {
        ResumeThread(hs[i]);
        CloseHandle(hs[i]);
    }
    if (aborted) return 0;
    if (conflict) return -2;
    return done;
}

int hooks_install(const DWORD *targets, int count)
{
    int i, k, ok = 0, pending = 0;
    g_yieldMask = hooks_compute_yield_mask();
    if (!g_page) {
        g_page = (BYTE *)VirtualAlloc(NULL, HOOK_COUNT * 32,
                                      MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
        if (!g_page) { dll_log2("hooks: VirtualAlloc failed"); return 0; }
    } else {
        DWORD oldp = 0;
        VirtualProtect(g_page, HOOK_COUNT * 32, PAGE_READWRITE, &oldp);
    }
    /* 第一遍: 校验目标/签名并写好全部 trampoline（此时页面仍是 RW） */
    for (i = 0; i < count; i++) {
        DWORD tgt = targets[i];
        const ProbeDesc *pd = NULL;
        HookCtx *h;
        MEMORY_BASIC_INFORMATION mbi;
        BYTE *p;
        int L;
        for (k = 0; k < HOOK_COUNT; k++)
            if (g_probes[k].target == tgt) { pd = &g_probes[k]; break; }
        if (!pd) continue;
        if (probe_should_skip(pd->ordinal)) continue;
        h = &g_hooks[pd->ordinal];
        if (h->installed) continue;
        p = (BYTE *)(UINT_PTR)tgt;
        L = pd->hookLen;
        if (VirtualQuery((LPCVOID)(UINT_PTR)tgt, &mbi, sizeof(mbi)) == 0 ||
            mbi.State != MEM_COMMIT ||
            !(mbi.Protect & (PAGE_EXECUTE | PAGE_EXECUTE_READ |
                             PAGE_EXECUTE_READWRITE | PAGE_EXECUTE_WRITECOPY))) {
            dll_log2("[HOOK] %s @0x%08X -> page not exec, skip", pd->name, tgt);
            continue;
        }
        if (p[0] == 0xE9 || p[0] == 0xEB) {
            dll_log2("[HOOK] %s @0x%08X -> already hooked (opcode %02X), skip",
                     pd->name, tgt, p[0]);
            continue;
        }
        if (memcmp(p, pd->sig, (size_t)L) != 0) {
            dll_log2("[HOOK] %s @0x%08X -> sig mismatch REFUSE", pd->name, tgt);
            continue;
        }
        memcpy(h->original, p, (size_t)L);
        h->target = tgt;
        h->hookLen = L;
        h->stub = _g_stubs[pd->ordinal];
        h->trampVar = g_trampVars[pd->ordinal];
        h->probeIdx = pd->ordinal;
        {
            BYTE *t = g_page + pd->ordinal * 32;
            memcpy(t, h->original, (size_t)L);
            t[L] = 0xE9;
            *(DWORD *)(t + L + 1) = (tgt + (DWORD)L) - (DWORD)(UINT_PTR)(t + L + 5);
            *h->trampVar = t;
        }
        h->installed = 2;   /* pending: trampoline 已写，尚未 patch 目标 */
        pending++;
    }
    if (pending > 0) {
        DWORD oldp = 0;
        if (!VirtualProtect(g_page, HOOK_COUNT * 32, PAGE_EXECUTE_READ, &oldp)) {
            dll_log2("hooks: trampoline page protect failed %lu", (unsigned long)GetLastError());
            for (i = 0; i < HOOK_COUNT; i++) if (g_hooks[i].installed == 2) g_hooks[i].installed = 0;
            return 0;
        }
    }
    /* 第二遍: 逐个安全 patch 目标函数 */
    for (i = 0; i < HOOK_COUNT; i++) {
        HookCtx *h = &g_hooks[i];
        BYTE patch[PROBE_HOOKLEN_MAX];
        DWORD rel;
        int j, r = -1, tries;
        if (h->installed != 2) continue;
        for (j = 0; j < PROBE_HOOKLEN_MAX; j++) patch[j] = 0x90;
        patch[0] = 0xE9;
        rel = (DWORD)(UINT_PTR)h->stub - h->target - 5;
        patch[1] = (BYTE)(rel & 0xFF);
        patch[2] = (BYTE)((rel >> 8) & 0xFF);
        patch[3] = (BYTE)((rel >> 16) & 0xFF);
        patch[4] = (BYTE)((rel >> 24) & 0xFF);
        for (tries = 0; tries < 50; tries++) {
            r = safe_patch_bytes(h->target, patch, h->original, h->hookLen);
            if (r == -2) { Sleep(2); continue; }
            break;
        }
        if (r == 1) {
            h->installed = 1;
            ok++;
            dll_log2("[HOOK] %s @0x%08X OK (hookLen=%d)", g_probes[h->probeIdx].name,
                     h->target, h->hookLen);
        } else {
            h->installed = 0;
            dll_log2("[HOOK] %s @0x%08X patch failed (%d)", g_probes[h->probeIdx].name,
                     h->target, r);
        }
    }
    g_installed = (ok > 0) ? 1 : 0;
    return ok;
}

void hooks_uninstall(void)
{
    int i;
    for (i = 0; i < HOOK_COUNT; i++) {
        HookCtx *h = &g_hooks[i];
        if (h->installed == 1 && h->target) {
            int r = -1, tries;
            for (tries = 0; tries < 50; tries++) {
                r = safe_patch_bytes(h->target, h->original, h->original, h->hookLen);
                if (r == -2) { Sleep(2); continue; }
                break;
            }
            if (r == 1) {
                dll_log2("[HOOK] %s @0x%08X restored", g_probes[h->probeIdx].name, h->target);
                h->installed = 0;
            } else {
                dll_log2("[HOOK] %s @0x%08X restore failed (%d)", g_probes[h->probeIdx].name,
                         h->target, r);
            }
        } else if (h->installed == 2) {
            h->installed = 0;
        }
    }
    g_installed = 0;
}

int hooks_active(void) { return g_installed; }

/* 供校验: 返回某 hook 的目标地址(未装则 0) */
DWORD hooks_target(int index)
{
    if (index < 0 || index >= HOOK_COUNT) return 0;
    return g_hooks[index].installed ? g_hooks[index].target : 0;
}

/* 若该探针应被跳过(发布版零发射探针), 返回 1 */
static int probe_should_skip(int idx)
{
    if (!g_keep[idx]) return 1;
    if (g_yieldMask & (1u << idx)) return 1;    /* 官方 DLL 占用, 让位 */
    return 0;
}
int hooks_keep_mask(void)
{
    int i, m = 0;
    for (i = 0; i < HOOK_COUNT; i++) if (g_keep[i]) m |= (1 << i);
    return m;
}
int hooks_probe_skip(int idx)
{
    if (idx < 0 || idx >= HOOK_COUNT) return 1;
    return probe_should_skip(idx);
}

/* ============================================================
 * 评分采集(内存轮询, 零 hook)
 * ------------------------------------------------------------
 * ★裸调游戏函数前的门禁(v1.8.2 实机崩溃定案):
 *   rank_dmg(0x01E797E0) 内部有一条**无条件虚调用**:
 *       mov ecx,[0x043F7050]   ; 玩家对象全局
 *       test ecx,ecx ; jne ok  ; ← ★ 已有空指针保护(2026-10-21 重验证)
 *       mov eax,[ecx]          ; vtable
 *       mov edx,[eax+0xC08]    ; 槽
 *       call edx               ; ← vtable 里是垃圾时会跳飞
 *   故调用前校验三跳: 对象可读 / vtable 可读且 +0xC08 可读 / 目标在主模块内
 *   且**首字节不是 CC/00/90 且非连续三字节同值**(本客户端几乎整个镜像在一个
 *   巨大可执行段里, "页可执行"判据无效, 必须看字节)。
 * ============================================================ */
static int rank_gate_ok;          /* 0 未校验 1 通过 -1 永久禁用 */
static volatile LONG s_rankLast = -1;
static volatile LONG s_kpLast = 0;

typedef int (__attribute__((thiscall)) *FnGetDmg)(int thisptr);
typedef int (__attribute__((thiscall)) *FnGetRank)(int thisptr, int dmg);

static int rank_verify_prologue(void)
{
    static const BYTE sigDmg[10] = { 0x56,0x8B,0xF1,0x8B,0x0D,0x50,0x70,0x3F,0x04,0x85 };
    static const BYTE sigLvl[10] = { 0x55,0x8B,0xEC,0x8B,0x81,0xE8,0x0B,0x00,0x00,0x85 };
    if (!mem_ok(JP_FN_RANK_DMG) || !mem_ok(JP_FN_RANK_LEVEL)) return -1;
    if (memcmp((void *)JP_FN_RANK_DMG, sigDmg, 10) != 0) return -1;
    if (memcmp((void *)JP_FN_RANK_LEVEL, sigLvl, 10) != 0) return -1;
    return 1;
}

/* 目标是否落在主模块(ARAD.exe)映射内 */
static int in_module(DWORD a)
{
    MEMORY_BASIC_INFORMATION mbi;
    DWORD base = (DWORD)GetModuleHandleA(NULL);
    if (!a || !base) return 0;
    if (VirtualQuery((LPCVOID)a, &mbi, sizeof(mbi)) == 0) return 0;
    if (mbi.State != MEM_COMMIT) return 0;
    if (mbi.Protect & (PAGE_NOACCESS | PAGE_GUARD)) return 0;
    return (DWORD)mbi.AllocationBase == base;
}

/* 目标是否像真函数入口(关键是拦住"跳进 CC 填充区"那次崩溃) */
static int func_entry_ok(DWORD fn)
{
    DWORD w; BYTE b0, b1, b2;
    if (!fn || fn == 0xFFFFFFFFu) return 0;
    if (fn & 3u) return 0;
    if (!mem_ok(fn)) return 0;
    w = *(volatile DWORD *)fn;
    b0 = (BYTE)w; b1 = (BYTE)(w >> 8); b2 = (BYTE)(w >> 16);
    if (b0 == 0xCC || b0 == 0x00 || b0 == 0x90) return 0;   /* 填充/空洞 */
    if (b0 == b1 && b1 == b2) return 0;                     /* 连续同值 */
    if (b0 == 0x55 && b1 == 0x8B && b2 == 0xEC) return 1;   /* push ebp;mov ebp,esp */
    if (b0 == 0x8B && b1 == 0xFF) return 1;                 /* mov edi,edi (hotpatch) */
    switch (b0) {
    case 0x56: case 0x57: case 0x53: case 0x51:
    case 0x6A: case 0x68: case 0x83: case 0x81:
    case 0x8B: case 0x8D: case 0x8A:
    case 0xB8: case 0xB9: case 0xBA: case 0xBB:
    case 0x33: case 0x0F: case 0xE9: case 0xFF:
        return 1;
    default:
        return 0;
    }
}

/* 安全版 rank_dmg: 三跳全过才真正调用 */
static int rank_dmg_safe(int obj, int *out)
{
    FnGetDmg fnDmg = (FnGetDmg)JP_FN_RANK_DMG;
    DWORD pl, vt, fn;
    if (out) *out = 0;
    pl = rd(JP_PLAYER_OBJ);
    if (!pl) return 0;
    vt = rd(pl);
    if (!vt) return 0;
    fn = rd(vt + JP_RANKDMG_VSLOT);
    if (!fn) return 0;
    if (!(pl && !(pl & 3u) && mem_ok(pl))) return 0;         /* ① 对象可读 */
    if (!vt || (vt & 3u) || !mem_ok(vt + JP_RANKDMG_VSLOT)) return 0;  /* ② vtable */
    if (!func_entry_ok(rd(vt))) return 0;                    /* ②b vtable 首槽像函数 */
    if (!in_module(fn)) return 0;                            /* ③ 目标在主模块内 */
    if (!func_entry_ok(fn)) return 0;                        /* ③b 目标非填充区 */
    if (out) *out = fnDmg(obj);
    return 1;
}

void vib_flush_rank(void)
{
    DWORD obj, now;
    LONG lvl, prev;
    int dmg, r;
    if (rank_gate_ok < 0) return;
    if (!rank_gate_ok) {
        rank_gate_ok = rank_verify_prologue();
        if (rank_gate_ok < 0) { dll_log2("[RANK] gate FAIL (prologue), disabled"); return; }
    }
    obj = rd(JP_SCORE_OBJ);
    if (!obj || obj == 0xFFFFFFFFu) return;
    if (!mem_ok(obj + JP_OFF_RANK_DMG) || !mem_ok(obj + JP_OFF_RANK_PT)) return;
    if (!rank_dmg_safe((int)obj, &dmg)) return;
    r = ((FnGetRank)JP_FN_RANK_LEVEL)((int)obj, dmg);
    if (r < 0 || r > 8) return;
    lvl = (LONG)r;
    now = GetTickCount();
    prev = InterlockedCompareExchange(&s_rankLast, 0, 0);
    if (prev == lvl) return;
    if (InterlockedCompareExchange(&s_rankLast, lvl, prev) != prev) return;
    /* 宿主 UI 语义: 数字越大越好; 原生 0=SSS..8=F → 反序投影到 2..8 */
    {
        DWORD disp = (lvl >= 6) ? 2u : (DWORD)(8 - lvl);
        vib_collect(VEV_RANKING, disp, now, 1);
    }
}

/* ---------------- 评分点累加器 + 槽评分 ----------------
 * 评分点 += [score+0xC0C](US = +3084 同语义: 每次命中累加、读后清零的小值)。
 *
 * ★ 2026-10-21 重验证(通道定位_评分命中_20261021.md §2):
 *   slot_score(0x01E78380) 的真实签名 = thiscall(obj, slot, idx)，返回 float。
 *     slot(对象槽位号): -1 或 0..0x10     越界 -> 0xC0000417 终止
 *     idx (命中类别):   -1 或 0..7        越界 -> 0xC0000417 终止
 *   内部取值地址 = obj + idx*0x124 + slot*8 + 0x88 (两组独立实证)。
 *   ⇒ 原注释"槽4+5 / 槽10+14"把 slot 与 idx 混为一谈，已修正。
 *
 *   idx 是动态的：游戏用  mov ecx,[0x43F7050]; mov edx,[ecx]; call [edx+0xC08]
 *   取"当前命中类别"(0..7)。我们按同一方式取值（只读虚调用，带门禁）。
 *
 *   ⚠ 参数类型：slot 与 idx 都是**整数**（实测 cmp edx,-1 / cmp eax,8），
 *     不是 float 位模式。原代码用 slot_bits_of() 传 float 属于误解 ——
 *     因为寄存器传参对 int/float 位模式一致，所以恰好没出错。现已改为整数接口。 */
typedef float (__attribute__((thiscall)) *FnGetSlot)(int thisptr, int slot, int idx);

/* 游戏自身用来读"命中第一击"两个对象槽的编号(0x1342679 / 0x13426DE 实证) */
#define JP_SLOT_ARMOR_0 5
#define JP_SLOT_ARMOR_1 4
static const unsigned JP_SLOT_ARMOR[2] = { JP_SLOT_ARMOR_0, JP_SLOT_ARMOR_1 };

static volatile LONG s_armorLast = -1;

/* 取"当前命中类别 idx"(0..7)，取不到返回 -1。
 *
 * ★ 风险说明: 这是**非 hook 上下文**(主循环线程)调用游戏虚函数。
 *   游戏自己在 hook 上下文/主线程调用它时，对象状态是自洽的；
 *   我们从 6ms 轮询线程调用，存在读到"半更新"对象的窗口。
 *   因此除三层门禁外，额外要求:
 *     - 目标地址在主模块内且像函数入口(拦 CC 填充/垃圾)
 *     - 返回值必须落在 0..7(否则视为无效，丢弃本次采样)
 *   即使这样，仍不能 100% 排除崩溃。若实机出现 0xC0000005，
 *   首选处置 = 把本函数改为「只读静态槽」或整体 diag 关闭(见 g_keep)。 */
static LONG player_current_idx(void)
{
    DWORD pl, vt, fn;
    static volatile LONG s_fail;   /* 连续失败计数: 失败多次后本进程内永久停用 */
    int r;
    if (s_fail > 8) return -1;
    pl = rd(JP_PLAYER_OBJ);
    if (!pl || (pl & 3u) || !mem_ok(pl)) { s_fail++; return -1; }
    vt = rd(pl);
    if (!vt || (vt & 3u) || !mem_ok(vt + JP_IDX_VSLOT)) { s_fail++; return -1; }
    fn = rd(vt + JP_IDX_VSLOT);
    if (!in_module(fn) || !func_entry_ok(fn)) { s_fail++; return -1; }
    r = ((int (__attribute__((thiscall)) *)(int))fn)((int)pl);
    if (r < 0 || r > 7) { s_fail++; return -1; }
    s_fail = 0;
    return (LONG)r;
}

/* ============================================================
 * 凌空追击判据 —— 照抄游戏的 IsBounce (sub_C5DD70 @0x00C5DD70)
 * ------------------------------------------------------------
 * 游戏实现(IDA 反编译, 逐指令核对):
 *     p = sub_C60400(dword_42C3D48)          ; AI 上下文
 *     p = sub_C53750(p)
 *     s = dynamic_cast<Obj*>(p)
 *     s = s->vf(4)()                          ; 取单位
 *     t = sub_1EC26A0(s) = *(s + 0x58)        ; ★ 攻击目标
 *     return t && t->vf(0x03C)()              ; 目标有效
 *         && t->vf(0x0E4)() == 4              ; ★ 状态 == 4 (空中/弹跳)
 *         && t->vf(0x8E4)() == 1;
 *
 * 我们只做"目标 -> 状态"这一段，跳过 AI 上下文(vf(4)/dynamic_cast)，
 * 因为采集线程没有 AI 上下文。其余判据与游戏完全一致。
 *
 * ★ 安全: 三次虚调用 + 门禁。连续失败 8 次后永久停用。
 * ============================================================ */
static LONG target_is_bounce(void)
{
    DWORD pl, tgt, vt, fn;
    static volatile LONG s_fail;
    int st;

    if (s_fail > 8) return 0;

    pl = rd(JP_PLAYER_OBJ);
    if (!pl || (pl & 3u) || !mem_ok(pl + JP_OFF_TARGET)) { s_fail++; return 0; }
    tgt = rd(pl + JP_OFF_TARGET);           /* [player + 0x58] = 攻击目标 */
    if (!tgt || (tgt & 3u) || !mem_ok(tgt)) { s_fail++; return 0; }

    vt = rd(tgt);
    if (!vt || (vt & 3u) || !mem_ok(vt + JP_VF_VALID)) { s_fail++; return 0; }

    /* ① 目标有效 */
    fn = rd(vt + JP_VF_VALID);
    if (!in_module(fn) || !func_entry_ok(fn)) { s_fail++; return 0; }
    if (((int (__attribute__((thiscall)) *)(int))fn)((int)tgt) == 0) { s_fail = 0; return 0; }

    /* ② 状态 == 4 (空中/弹跳) */
    vt = rd(tgt);
    if (!vt || (vt & 3u) || !mem_ok(vt + JP_VF_STATE)) { s_fail++; return 0; }
    fn = rd(vt + JP_VF_STATE);
    if (!in_module(fn) || !func_entry_ok(fn)) { s_fail++; return 0; }
    st = ((int (__attribute__((thiscall)) *)(int))fn)((int)tgt);
    if (st != JP_STATE_AIR) { s_fail = 0; return 0; }

    /* ③ 附加判据 vf(0x8E4)() == 1 */
    vt = rd(tgt);
    if (!vt || (vt & 3u) || !mem_ok(vt + JP_VF_AIRCNT)) { s_fail++; return 0; }
    fn = rd(vt + JP_VF_AIRCNT);
    if (!in_module(fn) || !func_entry_ok(fn)) { s_fail++; return 0; }
    s_fail = 0;
    return (((int (__attribute__((thiscall)) *)(int))fn)((int)tgt) == 1) ? 1 : 0;
}

void vib_flush_rank_extra(void)
{
    DWORD now = GetTickCount();
    DWORD obj = rd(JP_SCORE_OBJ);
    if (obj && obj != 0xFFFFFFFFu && mem_ok(obj + JP_OFF_RANK_PT)) {
        DWORD fk = rd(obj + JP_OFF_RANK_PT);
        if (fk < 100000000u) {
            DWORD last = (DWORD)InterlockedCompareExchange(&s_kpLast, 0, 0);
            if (fk != last) {
                InterlockedExchange(&s_kpLast, (LONG)fk);
                if (fk > last && fk > 0) vib_collect(VEV_KILLPOINT, fk - last, now, 1);
            }
        }
    }
    /* 槽评分: 命中第一击 → VEV_ARMOR_BREAK(19, 宿主"命中第一击"滑块)
     *
     * ★★ 2026-10-21 重验证 —— 原实现把 slot 与 idx 用反了（见 通道定位_评分命中_20261021.md §2）
     *   实测签名: slot_score(this, slot, idx)
     *     arg1 = slot : 对象槽位号，安全域 -1 或 0..0x10
     *     arg2 = idx  : 命中类别，  安全域 -1 或 0..7
     *   原代码传 slot_bits_of(4)/slot_bits_of(5) 且 idx 恒 0 ⇒
     *     "第 4/第 5 个对象槽" 的 idx=0 类值，而不是"槽 4、槽 5"。
     *   游戏自身用法(0x134267B / 0x13426DF)是:
     *     slot_score(obj, slot=5|4, idx=[0x43F7050]->vf(0xC08))
     *   即 slot 固定 4 或 5，idx 来自玩家对象虚调用(动态 0..7)。
     *
     *   本版先按"不改行为、只修语义"处理：保持读同样两个槽，但把 idx 从硬编码 0
     *   改为玩家虚调用结果，并在其为 -1 时跳过（-1 是合法哨兵，返回 0.0f）。
     *   ⚠ 这仍然不是"破甲"的权威来源；真正的命中分类在 0x1E7BC80 的 hitType 参数，
     *     需要 hook 才能拿到。见文档 §T4。 */
    if (obj && obj != 0xFFFFFFFFu && mem_ok(obj + JP_OFF_RANK_PT)) {
        static DWORD s_slotTick = 0;
        int j;
        if (!s_slotTick || now - s_slotTick >= 100) {
            s_slotTick = now;
            /* 参数门禁: idx>=8 或 slot>=0x11 会 call CRT 非法参数处理器(终止进程) */
            for (j = 0; j < 2; j++) if (JP_SLOT_ARMOR[j] >= 0x11u) break;
            if (j == 2) {
                FnGetSlot fnSlot = (FnGetSlot)JP_FN_SLOT_SCORE;
                LONG curIdx = (LONG)player_current_idx();
                if (curIdx >= 0 && curIdx <= 7) {
                    LONG armor, prev;
                    /* slot 4 与 5 是两个独立对象槽的计数器，不是"相加即破甲"；
                     * 游戏按条件类型码 8/9 分别读 5/4。这里保留求和以维持原强度曲线，
                     * 但语义已从"槽4+槽5"改为"槽4与槽5 在同一 idx 下的合计"。 */
                    armor = (LONG)(fnSlot((int)obj, (int)JP_SLOT_ARMOR[0], (int)curIdx)
                                 + fnSlot((int)obj, (int)JP_SLOT_ARMOR[1], (int)curIdx));
                    prev = InterlockedCompareExchange(&s_armorLast, 0, 0);
                    if (prev < 0) InterlockedExchange(&s_armorLast, armor);
                    else if (armor > prev) {
                        InterlockedExchange(&s_armorLast, armor);
                        vib_collect(VEV_ARMOR_BREAK, (DWORD)(armor - prev), now, 1);
                    } else if (armor != prev) InterlockedExchange(&s_armorLast, armor);
                }
            }
        }
    }
    /* 凌空追击 —— 权威实现已定位(IDA 反编译 sub_C5DD70 "IsBounce")：
     *   s = 目标对象
     *   s->vf(0x03C)() != 0                         // 目标有效
     *   s->vf(0x0E4)() == 4                         // ★ 状态 == 4 (= 空中/弹跳)
     *   s->vf(0x8E4)() == 1
     *   => IsBounce(target)
     * 目标取自 sub_1EC26A0(player) = [player + 0x58]。
     * 与评分槽无关，所以原来用 slot 10/14 永远是错的。 */
    {
        static volatile LONG s_airLast = 0;
        LONG air = target_is_bounce();
        LONG prevAir = InterlockedCompareExchange(&s_airLast, 0, 0);
        if (air != prevAir) {
            InterlockedExchange(&s_airLast, air);
            if (air > 0) vib_collect(VEV_AERIAL, 1, now, 1);   /* 进入空中状态: 发一次 */
        }
    }
}

/* ============================================================
 * 评分槽诊断快照(只读, 默认关闭)
 * ------------------------------------------------------------
 * 目的: 通道语义在静态层面只到"C 级推测"。唯一可靠的定案方式是实机对照。
 * 本函数把 8 类 × 17 槽(=136 个 float)当快照写进日志，供离线比对:
 *   打一次"普通命中" vs 打一次"破甲/凌空/暴击"，比较两份快照的差异槽，
 *   变化的那 (idx, slot) 就是该通道的真实来源。
 *
 * 开关: 编译期 JP_SLOT_DIAG=1 启用；运行时由 ini 键 [diag] slot=1 也可开。
 * 代价: 每 SNAPSHOT 周期调 136 次 slot_score(每次两跳 vtable)，约 0.1~0.3ms。
 *       默认 1000ms 一次，可以忽略；仅诊断时开启。
 * ⚠ 绝不 hook 内调用 —— 只在采集线程里跑。
 * ============================================================ */
#ifndef JP_SLOT_DIAG
#define JP_SLOT_DIAG 0
#endif
#define JP_SLOT_DIAG_MS 1000

#if JP_SLOT_DIAG
void vib_diag_slot_snapshot(void)
{
    static DWORD s_tick = 0;
    DWORD now = GetTickCount();
    DWORD obj;
    int idx, slot;
    FnGetSlot fnSlot = (FnGetSlot)JP_FN_SLOT_SCORE;

    if (s_tick && now - s_tick < JP_SLOT_DIAG_MS) return;
    s_tick = now;

    obj = rd(JP_SCORE_OBJ);
    if (!obj || obj == 0xFFFFFFFFu || !mem_ok(obj + JP_OFF_RANK_PT)) return;

    for (idx = 0; idx < 8; idx++) {
        dll_log2("[SLOT] idx=%d", idx);
        for (slot = 0; slot < 0x11; slot++) {
            float v;
            union { float f; DWORD d; } u;
            /* 门禁: slot<0x11 且 idx<8 已由循环保证 */
            v = fnSlot((int)obj, slot, idx);
            u.f = v;
            if (u.d != 0)                       /* 只打非零槽，减少日志噪声 */
                dll_log2("   [%d][%d] = %.3f (0x%08X)", idx, slot, v, u.d);
        }
    }
    dll_log2("[SLOT] snapshot done @tick=%lu", (unsigned long)now);
}
#else
void vib_diag_slot_snapshot(void) { }   /* no-op when diag disabled */
#endif

/* ---------------- 移动采集(明文坐标差分) ----------------
 * 0x042F32D0 = 全局坐标对象基址: +4 = x(float), +8 = y(float), +0xC = z(float)。
 * US 走解码表求速度; JP 改用坐标差分: 沿检测 dist>=1.0 视为移动。
 * 输出 VEV_MOVE(strength=40, 停止发 0)。
 *
 * ★★ 2026-10-21 重验证: 语义存疑, 见 复核报告_20261021.md §5 ★★
 *   实测 0x042F32D0 不是"直接坐标存储", 而是一个带 vtable(0x3E2B95C) 与
 *   构造器(0x2D67A60) 的全局对象:
 *     - 全镜像没有任何 [0x042F32D0+disp] 形式的绝对解引用, 只以地址常量出现 7 次;
 *     - getter 0x117D7B0 = `lea eax,[ecx+4]; ret` (返回 obj+4);
 *     - 写入者 0x1EE2860..0x1EE28B5 从 [esi+0x94] 的虚函数 [edx+0x16C] 取出三个
 *       整数位置, cvtdq2ps 后写进 getter 结果的 +0/+4/+8;
 *     - 写入者对象由 0x1EE0B50 构造(push 0xA0C, vtable 0x3AED2B0), 两个构造点
 *       都在场景/相机初始化路径 (0x1300A96 / 0x1307231)。
 *   ⇒ 该向量高度疑似【相机/场景位置】而非玩家角色位置。
 *     若如此, 则镜头平移/过图/运镜都会被判成"玩家在移动"。
 *   读法本身(+4/+8 两个连续 float)没有问题, 但"它代表玩家位置"这个前提未获证实。 */
#define MOVE_STOP_MS 300
static float s_mvx, s_mvy;
static int   s_mvInit, s_mvMoving;
static DWORD s_mvMoveTick;

void vib_poll_move(void)
{
    DWORD now = GetTickCount(), px, py;
    float x, y, dx, dy, dist;
    if (!mem_ok(JP_POS_GLOBAL + 4) || !mem_ok(JP_POS_GLOBAL + 8)) return;
    px = *(volatile DWORD *)(JP_POS_GLOBAL + 4);
    py = *(volatile DWORD *)(JP_POS_GLOBAL + 8);
    x = *(float *)&px;
    y = *(float *)&py;
    if (!s_mvInit) { s_mvx = x; s_mvy = y; s_mvInit = 1; return; }
    dx = x - s_mvx; dy = y - s_mvy;
    s_mvx = x; s_mvy = y;
    if (dx < 0) dx = -dx;
    if (dy < 0) dy = -dy;
    dist = dx + dy;
    if (dist >= 1.0f) {
        s_mvMoveTick = now;
        s_mvMoving = 1;
        vib_collect(VEV_MOVE, 40, now, 0);
    } else if (s_mvMoving && now - s_mvMoveTick > MOVE_STOP_MS) {
        s_mvMoving = 0;
        vib_collect(VEV_MOVE, 0, now, 0);
    }
}
