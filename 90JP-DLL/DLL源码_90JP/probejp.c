/* ============================================================
 * v0.9k 静态推导锚点探针 (probejp.c)
 * ============================================================
 * v0.9j 4 锚点(§14.2)保留; 新增 idx4:
 *   idx4 fontCreate 0x00D84500 __cdecl(a2..a10), a6=[ebp+0x14]=类型标志位
 *       = 90US sub_E03210 同构(飘字创建入口, 30 个调用者, 90US 文档逐函数
 *         a6 语义已定案: 0x01 命中/0x02 受击/0x04 特效/0x08 状态/0x10 特殊
 *         /0x20 DOT)。hookLen=10(55 8B EC 6A FF 68 + imm32), 抓 ret 归因。
 * v0.9j 实机结论: idx0 applyDamage 0x01C81B60 只管出生设血+击杀收尾,
 *   平A/技能的常规扣血不走它 —— 90US/90 从不钩 HP 写入点, 一律钩飘字层。
 * 全静音: 只记录 + 抓现场, 不发任何事件(emit 总闸在 dfovibjp.c)。
 * ============================================================ */
#include <windows.h>
#include <string.h>
#include "probejp.h"
#include "memprims.h"
#include "common/vib_protocol.h"   /* v0.9s: VEV_* 单源(probejp.h 的 VEV_FONT_TYPE 过渡别名) */

extern void dll_log2(const char *fmt, ...);

/* ============================================================
 * ★★v1.9.0 低开销版: 标定诊断层【总开关】(默认关)
 * ------------------------------------------------------------
 * 起因(2026-10-17 用户实机: "游戏变得一卡一卡的, 是不是DLL在不停检测?")
 * 差分定案(证据链见 docs/卡顿定案_90JP_诊断层_20261017.md):
 *   参照物 = **90US DLL 本身**(用户实测 US 不卡)。两边都是 `Sleep(6)` 的
 *   6ms 轮询线程 —— 频率不是差异; 差异在**每 tick 干的事**:
 *     90US collector_thread: 读 3 个指针 + memcmp(16B) + vib_flush_counts()
 *                            (6 个 InterlockedExchange + 6 次 vib_collect)
 *     90JP collector_thread: 上述全部 **外加** 整套标定诊断层:
 *                            · probe_flush → [P]/[PA]/[EVT] 全参数转储
 *                            · dmg_dump/font_dump/shake_dump 环倾泻(每 tick 最多 56 行)
 *                            · font_bits_dump
 *                            · str_flush → 每 tick 最多 32 条 dstr 解密 +
 *                              20 关键字子串匹配 + 256 项线性去重扫描
 *                            · 每 1.2s anchors_dump
 *   实测量化(本次 v1.8.3 会话 199s, <GAME_DIR>):
 *     · 该层占本次会话日志的 **72%**(2022 行里 1460 行是 [P]/[PA]/[FNT]/[FNTB]/[DMG]/[SHK]/[EVT])
 *     · 峰值 58 行/秒 ⇒ 峰值 ~116 次 WriteFile/秒(每行 2 次)
 *     · str_flush 的 32×256 去重比较 ≈ 136 万次比较/秒
 *   且 `[SHK]` 日志是**在 hook 内**(游戏自己的线程)打的 —— 与采集线程争同一把
 *   日志临界区, 游戏线程会被另一个线程的 WriteFile 阻塞(离散卡顿)。
 *
 * ⇒ 策略: 把上述"标定用"的东西全部挂到一个总开关后面, **默认关**。
 *   功能性发射路径(VEV_* 事件 + 6ms FONT 聚合冲刷)一行不动 —— 手感零变化
 *   (冲刷节奏与 90US vib_flush_counts 同构, 见下方 vib_flush_font 注释)。
 *   需要重新标定时: 在 DLL 同目录放一个空文件 `DfoVibrationJP.diag`(见 dfovibjp.c
 *   的 init), 诊断层整体复活 —— 不必重新编译。
 * ------------------------------------------------------------
 * 回退: 把 dfovibjp.c 里 `g_jp_diag = 1;` 写死即可恢复 v1.8.3 行为。 */
int g_jp_diag = 0;

/* ★★v1.9.3: 发射计数 —— 代替"在 hook 内(游戏线程)打 [EMIT] 日志"。
 * 采集线程每 30s 把增量汇总进一行 [PERF], 既保住可观测性("这一路到底有没有发"),
 * 又让游戏线程**零 WriteFile**。递增是 locked RMW(几纳秒), 且都是低频事件
 * (击杀/死亡/BOSS), 不在热路径上。 */
volatile LONG g_emitKill = 0;       /* VEV_KILL(21)  释放技能/震屏 */
volatile LONG g_emitTgtDie = 0;     /* VEV_TARGET_DIE(2)  怪物死亡 */
volatile LONG g_emitFinalKill = 0;  /* VEV_FINAL_KILL(17) BOSS 击杀 */

#define PROBE_HOOKLEN_MAX 12   /* hookLen 最长 11(idx5 完整含 84 C0), sig/g_orig 统一容量 */
typedef struct {
    DWORD target;
    int   hookLen;
    BYTE  sig[PROBE_HOOKLEN_MAX];
    const char *name;
    BYTE  cap;          /* 1 = 用 PSTUBA 抓 this+a1..a6 */
    BYTE  capB;         /* 1 = cdecl: 用 PSTUBB 抓 retaddr+a1..a5 */
} ProbeDesc;

static const ProbeDesc g_probes[PROBE_COUNT] = {
    /* 序言 55 8B EC 8B 45 14 → hookLen 6 */
    { 0x01C81B60UL, 6, { 0x55,0x8B,0xEC,0x8B,0x45,0x14 }, "applyDamage", 1, 0 },
    /* 序言 55 8B EC 6A FF → hookLen 5 */
    { 0x01C8A9E0UL, 5, { 0x55,0x8B,0xEC,0x6A,0xFF },     "unitDeath",  1, 0 },
    /* 序言 55 8B EC 8B 45 08 → hookLen 6 */
    { 0x01C81BD0UL, 6, { 0x55,0x8B,0xEC,0x8B,0x45,0x08 }, "setMaxHP",   1, 0 },
    /* 序言 55 8B EC 6A FF → hookLen 5 */
    { 0x02316D30UL, 5, { 0x55,0x8B,0xEC,0x6A,0xFF },     "unitCtor",   1, 0 },
    /* v0.9k: 55 8B EC 6A FF 68 <SEH scope imm32> → hookLen 10 (imm32 完整)
     * cdecl 9 栈参, [esp+0x14]=arg5 ← 一直当作"类型标志位"用。
     * ★v1.4.0-DIAG: cap 0→1, 改用 PSTUBD(cdecl 全参数捕获) —— 见 probejp_asm.s
     *   顶部注释与 交接文档 §49。实测已证: arg1 是整场恒定常量(不是"宿主单位"),
     *   且 arg5 分类出的通道分布与 90US 差 10 倍 ⇒ 需全参数转储判定真标志位。
     *   发射行为不变(仍按 arg5), 只是多打 [PA] 行。 */
    { 0x00D84500UL, 10, { 0x55,0x8B,0xEC,0x6A,0xFF,0x68,0x36,0xA6,0x4B,0x03 },
                                                         "fontCreate", 1, 0 },
    /* v0.9l: 相机震动核心(90US sub_1E25540 同构) __thiscall(this, a2=强度float,...)
     * ★v0.9m 修复: hookLen 10→11。原 10 切在 "84 C0"(test al,al) 中间,
     *   trampoline 末尾把 84 与 E9 译成 84 E9 → 撞特权指令 0xC0000096 闪退
     *   (实机铁证: 异常 tick 111944468 == [SHK] i5 同毫秒, eip=08B900C2)。
     *   11 = 55 8B EC 8A 45 24 56 8B F1 84 C0, 边界落在 75 16(jne) 前。 */
    { 0x01ECBEE0UL, 11, { 0x55,0x8B,0xEC,0x8A,0x45,0x24,0x56,0x8B,0xF1,0x84,0xC0 },
                                                         "shakeCore",  0, 1 },
    /* v0.9l: [shake screen] 11 参收口(90US sub_1E268F0 同构) __cdecl 纯转发
     * 序言 55 8B EC 8B 45 2C → hookLen 6 (无 imm32 跟随, 6 字节安全) */
    { 0x01ECD270UL, 6, { 0x55,0x8B,0xEC,0x8B,0x45,0x2C }, "shakeScreen", 0, 1 },
    /* ★v1.0.9: idx7 相机直接写 setter 0x01ECC100(US sub_1E25760 同构候选)。
     * 头部反汇编实证: this=相机(ecx), a1=[ebp+8]=词条标志字节 → 写 [this+0x7E5]
     * (=2021, 与 US "技能+2021 [shake screen] 词条位" 同值存活!), a2=[ebp+0xC]=
     * 强度 float → [this+0x7E8]。词条震屏走它, 绕过 i5/i6(实测 441 条 i5 全微震,
     * i6=0)。序言 55 8B EC 51 8A 45 08 56 8B F1 → hookLen 10(完整指令边界,
     * 落在 cmp al,[esi+0x7E5] 前)。log-only: 摸清词条震屏真实参数再定 emit。 */
    { 0x01ECC100UL, 10, { 0x55,0x8B,0xEC,0x51,0x8A,0x45,0x08,0x56,0x8B,0xF1 },
                                                         "camSetter", 1, 0 },
    /* ★v1.1.0: idx8 赛季额外命中特效震屏 setter 0x01EC95E0(AradSeasonShake.dll
     * 静态证据包, JP/US 逐字节同构)。调用点 0x00B5D6E0 内 `push 750(0x2EE); push 4`
     * → 取场景对象 → call setter。thiscall(scene, 振幅=[esp+4], 时长=[esp+8]);
     * setter 内: 振幅→[scene+0x118]/[+0x11C], 时长→[scene+0x120], 计时器+0x124;
     * 0x01EC9890 用振幅生成随机正负偏移写 +0x140/0x144(真震屏输出)。
     * 这是用户实机震屏的第三条路(i5/i6/i7 都不覆盖): 振幅 4/时长 750ms 原生。
     * 序言 55 8B EC 8B 45 0C 53 56 8B F1 → hookLen 10(完整边界)。
     * 直发 VEV_SHAKE_SCREEN(22): 宿主「镜头震动」滑块 idx10(90US 语义同款)。 */
    { 0x01EC95E0UL, 10, { 0x55,0x8B,0xEC,0x8B,0x45,0x0C,0x53,0x56,0x8B,0xF1 },
                                                         "seasonShake", 1, 0 },
    /* ★v1.1.2: idx9 怪物死亡上报函数 0x01E0C570（用户提供的权威地址）。
     * 反汇编验证: 序言 55 8B EC 6A FF 68 9C B6 4A 03(SEH); thiscall(ecx=怪物对象);
     * [esi+0x258]==0 门禁(死亡上报标记, 已上报过则跳过); 随后 push 0x210E(死亡上报
     * 协议 opcode 8430) 组包上报。vtable 分发(372 槽引用) = 服务端死亡回包路径。
     * → 只在真怪物死亡上报时发 VEV_TARGET_DIE(2) —— 彻底区分"怪物"与"建筑"
     *（建筑不走死亡上报）。序言 hookLen=10(55 8B EC 6A FF 68 + imm32 完整,
     * 与 idx4 fontCreate 同款 SEH scope 模式)。 */
    { 0x01E0C570UL, 10, { 0x55,0x8B,0xEC,0x6A,0xFF,0x68,0x9C,0xB6,0x4A,0x03 },
                                                         "monsterDeath", 1, 0 },
    /* ★v1.1.5: idx10 Boss 死亡震屏 0x01ECC6A0（US sub_1E25D20(6000,30,1) 同构）。
     * 反汇编定案: 写相机 [esi+0x7EC]=强度/[+0x7F0]=时间/[+0x7F4]; 6 个调用点
     * (0x1351698/0x1C94EBE/0x1CF5376/0x1D6E213/0x1DD7D84/0x26E4728) **全部**
     * 压 `push 0x1E(30); push 0x1770(6000)`, 前置 `cmp byte [场景+0x140+0x704],0`
     * BOSS 门禁 → 是 BOSS 击杀专用演出链(普怪不走)。
     * → VEV_FINAL_KILL(17): 宿主 idx5「最终击杀」(BOSS 击杀/结算)
     *
     * ★★v1.7.0 崩溃修复(2026-10-17): hookLen 10 → **12**。
     * 原注释写「hookLen 10(含 call [imm32] 完整)」是**错的**:
     *   指令边界实际为 +0/+1/+3/+4/+6/**+12**:
     *     55            push ebp
     *     8B EC         mov  ebp, esp
     *     56            push esi
     *     8B F1         mov  esi, ecx
     *     FF 15 DC 11 76 03   call dword ptr [0x037611DC]   ← 6 字节, +6..+12
     *   hookLen=10 把这个 call **切在中间**, trampoline 只重放 10 字节 ⇒
     *   trampoline 内的 disp32 被读成 `11 E9 xx xx`(E9 是回跳首字节) ⇒
     *   `call [0xXXXXE911]` 去读一个垃圾地址 ⇒ 0xC0000005。
     *   实机铁证(2026-10-17 转储 client-36404 event4):
     *     code=0xC0000005  address=0x0E8F0146  module=unknown base=0x0E8F0000
     *     → base 就是我们的探针页(VirtualAlloc, 不在任何模块内),
     *       rva 0x146 = 326 = idx10 的 trampoline 槽(320)+6 **正是那条 FF 15 本身**;
     *     tick=9215875 与 [EMIT] FINAL_KILL(BOSS) / [PA] idx=10 同毫秒
     *     → 与"Boss 被击杀后闪退"完全吻合。
     *   为何历史会话没崩: 垃圾地址 = f(trampoline 堆地址), 每个进程不同 ——
     *     有时恰好落在已映射区(不崩但会调用野地址, 更隐蔽), 有时落空 → 崩。
     *
     * ⚠ 教训(第二次同类事故, 上次 v0.9m shakeCore 10→11): **hookLen 必须落在
     *   指令边界上**。本项目现有 hookLen 已用 capstone 全量离线审计,
     *   审计脚本 `work/audit_hooklen.py` —— **每次改探针表后必须跑它**。
     *   注意: 不能照搬 90US 的 insn_len() 做运行时校验, 它本身的 modrm 判定
     *   顺序有 bug(mod=01,rm=101 被当 disp32), 对现表 11 个探针有 6 个算错。 */
    { 0x01ECC6A0UL, 12, { 0x55,0x8B,0xEC,0x56,0x8B,0xF1,0xFF,0x15,0xDC,0x11,0x76,0x03 },
                                                         "bossKillShake", 1, 0 },
};

static volatile LONG g_pcnt[PROBE_COUNT];
static volatile LONG g_installed = 0;

void *vib_ptramp_0, *vib_ptramp_1, *vib_ptramp_2, *vib_ptramp_3, *vib_ptramp_4,
     *vib_ptramp_5, *vib_ptramp_6, *vib_ptramp_7, *vib_ptramp_8, *vib_ptramp_9,
     *vib_ptramp_10;
static void **const g_trampVars[PROBE_COUNT] = {
    &vib_ptramp_0, &vib_ptramp_1, &vib_ptramp_2, &vib_ptramp_3, &vib_ptramp_4,
    &vib_ptramp_5, &vib_ptramp_6, &vib_ptramp_7, &vib_ptramp_8, &vib_ptramp_9,
    &vib_ptramp_10,
};
static BYTE  *g_page = NULL;
static BYTE   g_orig[PROBE_COUNT][PROBE_HOOKLEN_MAX];  /* ★v0.9s: 原[10]越界, idx5 hookLen=11 写坏卸载还原字节 */
static int    g_origLen[PROBE_COUNT];
static DWORD  g_targets[PROBE_COUNT];

typedef struct {
    volatile LONG n;
    DWORD thi, a1, a2, a3, a4, a5, a6;
} ProbeArgs;
static ProbeArgs g_pargs[PROBE_COUNT];

/* ---- applyDamage 事件环(idx0): 每条 = 一次 HP 变更 ----
 * stub 时刻读旧HP(函数体还没跑), a1/a2 = 新HP(寄存器参数外的栈参)。
 * 游戏主线程单线写; 冲刷线程读, 竞态无害(best-effort 日志)。 */
#define JP_PLAYER_OBJ 0x043F7050UL
#define DMG_RING 32

typedef struct {
    DWORD obj;          /* this */
    DWORD old_lo, old_hi;
    DWORD new_lo, new_hi;
    DWORD pl;           /* 当时 [0x043F7050] */
    DWORD tick;
} DmgEvt;

static struct {
    volatile LONG w;
    DmgEvt e[DMG_RING];
} g_ring;
static LONG  s_ringDump = 0;
static volatile LONG s_lastDmgTick = 0;   /* v0.9z: 最近真实伤害时刻 */
static volatile LONG s_lastDmgObj = 0;    /* v0.9z: 最近被打的 obj */

/* ---- 死亡/出生事件环(idx1..3): 低频, 单槽足够 ---- */
typedef struct {
    volatile LONG n;
    DWORD obj, vtbl, pl, tick;
    DWORD hp_lo, hp_hi, mx_lo, mx_hi;
} EvtSlot;
static EvtSlot g_evt[PROBE_COUNT];

/* ---- v0.9k 飘字事件环(idx4): 每条 = 一次飘字创建(90US E03210 同构) ----
 * 90US 语义(直接沿用): a6=类型标志位, 0x01命中 0x02受击 0x04特效 0x08状态
 * 0x10特殊攻击 0x20 DOT。ret = 调用者返回地址 → 归因到调用者函数。
 * ⚠★v1.4.0-DIAG 更正(2026-10-16 实证): 上表 6 位语义**是照抄 90US 的假设,
 *   从未在 90JP 上独立验证**; 实测该字段有 52 种取值且多为多位组合, 而 90US
 *   侧只有 5 个单一位取值 ⇒ 极可能这里读的根本不是类型标志位。
 *   在 §49 的实验结论出来之前, 不要把这张表当作 90JP 的事实。 */
#define FONT_RING 48
typedef struct {
    DWORD a2, a6;       /* a2=宿主对象(为谁飘字), a6=类型位 */
    DWORD ret;          /* 返回地址(归因用) */
    DWORD pl;           /* 当时 [0x043F7050] 玩家对象 */
    DWORD tick;
} FontEvt;
static struct {
    volatile LONG w;
    FontEvt e[FONT_RING];
} g_fring;
static LONG  s_fontDump = 0;
/* a6 计数器(90US vib_flush_counts 同构) */
static volatile LONG g_fontbits[6];
/* ★单一事实源(v0.9s): 6 位顺序全库锁定为 DOT,SPC,STATE,FX,HIT,HURT ——
 * g_fontbits[]/vib_dispatch_font/font_bits_dump 三处共用, 改序必须三处同步。 */
static const DWORD FONT_BITS[6] = { 0x20, 0x10, 0x08, 0x04, 0x01, 0x02 };

/* ---- v0.9l 震屏事件环(idx5/6): shakeCore 抓 ret 归因, shakeScreen 纯计数 ----
 * idx5 shakeCore 0x01ECBEE0: a1=强度(float 位模式) a2=时间ms; ret 区分
 *   相机内部(0x1ECB780/0x1ECD180/0x1ECD270) vs 技能动画事件处理器(0x7xxxxx~0x2Bxxxxx)
 * idx6 shakeScreen 0x01ECD270: [shake screen] 唯一收口, a1=强度 a2=时间 */
#define SHAKE_RING 16
typedef struct {
    DWORD a1, a2, ret, tick;
    int   idx;
} ShakeEvt;
static struct {
    volatile LONG w;
    ShakeEvt e[SHAKE_RING];
} g_sring;
static LONG s_shakeDump = 0;

static int mem_ok(DWORD a, DWORD sz)
{
    MEMORY_BASIC_INFORMATION mbi;
    if (!a) return 0;
    if (VirtualQuery((LPCVOID)a, &mbi, sizeof(mbi)) == 0) return 0;
    if (mbi.State != MEM_COMMIT) return 0;
    if (mbi.Protect & (PAGE_NOACCESS | PAGE_GUARD)) return 0;
    return 1;
}
static DWORD rd(DWORD a) { return mem_ok(a, 4) ? *(volatile DWORD *)a : 0; }

/* v0.9l 接线前置声明(hook 回调里直接发事件) */
extern int  collector_emit_enabled(void);
extern void vib_collect(int type, DWORD strength, DWORD tick, DWORD count);

void __cdecl vib_ploga(int idx, DWORD thi, DWORD a1, DWORD a2, DWORD a3,
                       DWORD a4, DWORD a5, DWORD a6)
{
    DWORD now0 = GetTickCount();
    if ((unsigned)idx >= PROBE_COUNT) return;
    /* ★★v1.9.3 性能(关键补漏): 本函数在 **hook 内 = 游戏自己的线程** 上执行,
     * 而 idx0 是 applyDamage —— 全场**最热**的钩子。全参数转储(7 次写) + 命中计数
     * (2 次 locked RMW) 是标定项, 发布版整体跳过。v1.9.0 那次只门控了 vib_plogb /
     * vib_flog, **漏掉了本函数**(它承载 11 个探针里的 8 个) —— 这是本轮补的漏。 */
    if (g_jp_diag) {
        ProbeArgs *p = &g_pargs[idx];
        p->thi = thi; p->a1 = a1; p->a2 = a2; p->a3 = a3;
        p->a4 = a4; p->a5 = a5; p->a6 = a6;
        InterlockedIncrement(&p->n);
        InterlockedIncrement(&g_pcnt[idx]);
    }

    if (!thi || !mem_ok(thi + 0xCD8, 16)) return;

    if (idx == 0) {
        DWORD old_lo, old_hi, pl;
        int hp_dec;
        if (g_jp_diag) {
            /* 飘字/伤害环转储: 纯标定 */
            DWORD w = (DWORD)InterlockedIncrement(&g_ring.w) - 1;
            DmgEvt *e = &g_ring.e[w % DMG_RING];
            e->obj = thi;
            e->old_lo = rd(thi + 0xCD8);
            e->old_hi = rd(thi + 0xCDC);
            e->new_lo = a1;
            e->new_hi = a2;
            e->pl = rd(JP_PLAYER_OBJ);
            e->tick = GetTickCount();
        }
        /* ★v0.9z 功能性(发布版保留): 真实伤害登记表(hp 递减 = 活怪被打) —
         * unitDeath(idx1) 触发时查此表, 滤掉"前冲攻击等非死亡触发"
         * (v0.9y 实测 60 发里只 5-6 个真怪死)。全部走页缓存读, 无内核调用。 */
        old_lo = rd(thi + 0xCD8);
        old_hi = rd(thi + 0xCDC);
        pl = rd(JP_PLAYER_OBJ);
        hp_dec = (old_hi > a2) || (old_hi == a2 && old_lo > a1);
        if (collector_emit_enabled() && pl && thi != pl &&
            (old_lo || old_hi) && hp_dec) {
            /* 血量递减 → 记录"该 obj 最近被打时刻" */
            InterlockedExchange(&s_lastDmgTick, (LONG)now0);
            InterlockedExchange(&s_lastDmgObj, (LONG)thi);
        }
        /* ★v1.1.2 决策: idx0 死亡收尾直达【保留】为兜底, 但加"仅真怪物"过滤 ——
         * 用户实测问题: 拆建筑物也被记成怪物死亡(idx0 只看 HP 转负, 无法区分)。
         * 过滤依据 = 用户提供的权威信息: 建筑不走死亡上报函数(idx9), 但 idx0 这层
         * 拿不到该信息 → 改用"对象是否曾出现在 idx9 上报"无法前置判断。
         * 折中: 本轮先【关闭 idx0 直达】, 完全依赖 idx9(官方上报, 精确区分);
         * 实测若发现真怪漏记(idx9 未覆盖的怪), 再按下述特征补:
         *   建筑物与怪物的区分候选 = vtable 首 dword 落在建筑族(待实测标定)。
         * 旧的 HP 递减登记(上方)保留不動。 */
    } else if (idx == 7) {
        /* ★v1.0.9: 相机直接写 setter(词条震屏路径, US sub_1E25760 同构)。
         * this=相机对象, a1=词条标志字节(写 [cam+0x7E5]=2021), a2=强度 float。
         * log-only: 一轮摸清词条震屏的真实参数(强度量级/频度)再定 emit 映射
         * (宿主「镜头震动」滑块 idx10 吃 VEV_SHAKE_SCREEN: strength 0-100 +
         * reserved=时长ms, US 侧有 shake_amplify 换算)。 */
        if (g_jp_diag)
            dll_log2("[SHK] i7 cam=%08X flag=%02X str=%08X",
                     thi, (unsigned)a1, (unsigned)a2);
    } else if (idx == 8) {        /* ★v1.2.2: 震屏 → VEV_KILL(21)【释放技能】滑块 —— **用户既定决策, 勿改**。
         * (2026-10-16 用户明确: "JP 的震屏发给了 VEV_KILL(21)（释放技能）
         *   这是我之前的决定，你不要忘记了")
         * 背景: 宿主 UI 的「镜头震动」滑块(idx10) 已搁置移除, 「释放技能」= idx9
         * (rank_gain[9], UI 可见可调) 是唯一可用的震屏出口。
         * 注: 90US 侧震屏走 VEV_CRIT_SHAKE(25), 但那是 90US 的通道设计; JP 按
         *   用户决策统一走 KILL(21) —— 这是**有意的偏离**, 不是 bug, 不要再"修正"。
         * idx8 = 场景/赛季震屏 setter 0x01EC95E0, 原生 振幅4/时长750ms。 */
        {
            DWORD str100 = a1 * 25;         /* 原生振幅 4 → 100 */
            if (str100 > 100) str100 = 100;
            if (g_jp_diag)
                dll_log2("[SHK] i8 scene=%08X amp=%lu dur=%lums",
                         thi, (unsigned long)a1, (unsigned long)a2);
            if (str100 > 0) {
                vib_collect(VEV_KILL, 1, now0, 1);
                g_emitKill++;               /* ★v1.9.3: 改为计数, 由采集线程汇总打 [PERF] */
            }
        }
    } else if (idx == 9) {
        /* ★v1.1.2: 怪物死亡上报(thiscall, this=怪物对象)。
         * 门禁 [this+0x258]==0(=首次上报, 与函数自身门禁同判据); 玩家自身排除。
         * → VEV_TARGET_DIE(2): 只有真怪物死亡上报才发, 建筑不走此路径。
         * ⚠ v1.1.5 撤回尝试: 曾想"上报+最近被打 → FINAL_KILL(17)"，**已否决** ——
         * 交接 §23 历史结论: 最终击杀(17)=BOSS 击杀/结算, 不是普怪死亡;
         * 普怪死亡误挂 17 是用户当年点名纠正的错误(§23.1)。须先找 BOSS 专用信号
         * (US 未定位), 不能在死亡上报层草率补发。 */
        {
            DWORD pl = rd(JP_PLAYER_OBJ);
            if (collector_emit_enabled() && thi && thi != pl &&
                mem_ok(thi + 0x258, 1) && *(volatile BYTE *)(thi + 0x258) == 0) {
                vib_collect(VEV_TARGET_DIE, 100, now0, 1);
                g_emitTgtDie++;              /* ★v1.9.3: 计数替代游戏线程写盘 */
            }
        }
    } else if (idx == 10) {
        /* ★v1.1.5: Boss 死亡震屏(US sub_1E25D20(6000,30,1) 同构) → 最终击杀(17)。
         * 6 个调用点全部 push 30; push 6000 + BOSS 门禁 → BOSS 击杀专用演出链,
         * 普怪不走它 —— 这是 §41.4 纠错后找到的正确信号源。 */
        if (collector_emit_enabled()) {
            vib_collect(VEV_FINAL_KILL, 100, now0, 1);
            g_emitFinalKill++;               /* ★v1.9.3: 计数替代游戏线程写盘 */
        }
    } else {
        EvtSlot *s = &g_evt[idx];
        DWORD pl;
        pl = rd(JP_PLAYER_OBJ);
        if (g_jp_diag) {
            s->obj = thi;
            s->vtbl = rd(thi);
            s->pl = pl;
            s->tick = GetTickCount();
            s->hp_lo = rd(thi + 0xCD8);
            s->hp_hi = rd(thi + 0xCDC);
            s->mx_lo = rd(thi + 0xCE0);
            s->mx_hi = rd(thi + 0xCE4);
            InterlockedExchange(&s->n, 1);
        }
        /* v0.9v 击杀双源定案:
         *  - idx0 hp<=0 判定(applyDamage 收尾路径, v0.9u)保留;
         *  - 本会话实锤: 23 次怪死全部绕过 applyDamage(hp 归零不走它)!
         *    ⟹ idx1 unitDeath 触发本身就是"怪死"事实(90US 同: HP<=0 即死),
         *      参数归属不可靠但【触发】可靠 → idx1 触发即发, 不判参数。
         *    玩家自身死亡由 this==pl 排除(this 是 [EVT] 实测的死亡对象)。
         *  - 双源以 150ms 去抖互斥(同一次死亡两路都响也只发一条)。 */
        if (idx == 1 && collector_emit_enabled()) {
            /* v0.9z 门禁: 该 obj 最近 2s 内有血量递减记录才算真死
             * (滤掉前冲攻击等非死亡触发 — v0.9y 实测 60 发只 5-6 真死)。 */
            DWORD dmgObj = (DWORD)InterlockedCompareExchange(&s_lastDmgObj, 0, 0);
            DWORD dmgT   = (DWORD)InterlockedCompareExchange(&s_lastDmgTick, 0, 0);
            if (pl && thi != pl && dmgObj == thi && now0 - dmgT < 2000) {
                static volatile LONG s_lastKill = 0;
                DWORD now = GetTickCount();
                DWORD last = (DWORD)InterlockedCompareExchange(&s_lastKill, 0, 0);
                if (!last || now - last > 0) {   /* v0.9y: 去抖取消 — 每次死亡必发(90US 无去抖), 宿主节流 */
                    InterlockedExchange(&s_lastKill, (LONG)now);
                    /* v0.9w: 怪死 = VEV_TARGET_DIE(2)(90US "OnTargetDie 纯目标死亡信号",
                     * 用户点名接到怪物死亡上); FINAL_KILL(17) 停发(90US 未定位 17 的源,
                     * 普怪死亡不应占「最终击杀」滑块)。 */
                    vib_collect(VEV_TARGET_DIE, 100, now, 1);
                    g_emitTgtDie++;          /* ★v1.9.3: 计数替代游戏线程写盘 */
                }
            }
        }
    }
}

/* v0.9k/l: cdecl 函数采集(idx4 飘字 / idx5,6 震屏)。PSTUBB push 顺序:
 * push ret, push a6, push a5, push a4, push a3, push a2, push this(0), push idx
 * C 原型: vib_plogb(idx, this, a1, a2, a3, a4, a5, ret)
 * idx4:  a1..a5 = 游戏栈参 a2..a6(a5 即类型标志位 a6)
 * idx5:  a1=强度(float位模式) a2=时间ms (thiscall, 栈参自 [esp+4])
 * idx6:  同 idx5 */

#define FONT_RET_SELFSTATE 0x01E72AADUL  /* 玩家自身状态流(4~5条/秒恒定, 必滤) */
/* ★v1.0.5 审计修正(交接文档 §32.1): 0x01E6AD10/0x01E6AFDA 曾被标"拾取/物品飘字族"
 * 并整条丢弃(FONT_RET_HEAL) —— 审计实锤它是 US sub_1DC6310 的 DOT 双行同构
 * (尺寸 312B 精确一致 + match_us_jp 掩码匹配确认), §11.3"4条集中于拾取段"
 * 是小样本误判。整条丢弃 = 砍掉 1/3 的玩家 DOT 反馈。
 * 处置: 撤销 ret 丢弃, DOT 归属交还 a2==pl 矩阵(v1.0.4) —— 玩家 DOT 发 0x20,
 * 怪物 DOT 被矩阵压住。 */

/* FONT 位 → 事件/强度(90US 原表: strength = 滑块值, DLL 侧只发位标志, 宿主算强度) */
/* ---- v1.0.7: FONT 聚合冲刷(90US vib_flush_counts 同构, 手感对齐) ----
 * 90US 模型: hook 只计数 → 12ms flush → vib_collect(VEV_FONT, 位, tick, count=N)
 * (无 DLL 侧去抖, 节奏交给宿主)。JP 旧模型 = 逐条 + 20~200ms 去抖 + count=1 ——
 * 宿主的 combo_hits/density/burst 全按 count 累加, JP 的去抖把连击数砍没了,
 * 连击增强/命中风暴/爆发态的手感与 90US 对不上(用户拍板"手感对齐 90US")。
 * 改造: 每位一个计数桶(归属过滤后入桶), jp_poll 6ms 冲刷, count=真实累计。
 * 【v1.2.1 起】归属矩阵已删除(90US 的单一主分类本身就消解归属问题); 分发见下方
 *   vib_dispatch_font。01E72AAD 自身状态流维持整条丢弃(90US 不滤, 属已知残差)。 */
static volatile LONG s_fcnt[6];
static LONG s_hit1Acc = 0;      /* ★v1.8.1: 0x01 命中发射 1s 累计(盲区修补用) */
static DWORD s_hit1Log = 0;

void vib_flush_font(void)
{
    int i;
    DWORD now;
    if (!collector_emit_enabled()) return;
    now = GetTickCount();
    for (i = 0; i < 6; i++) {
        LONG n = InterlockedExchange(&s_fcnt[i], 0);
        if (n > 0) {
            vib_collect(VEV_FONT, FONT_BITS[i], now, (DWORD)n);
            if (FONT_BITS[i] != 0x01) {  /* 命中太密不打 */
                /* ★v1.9.0: 标定用日志 → 只在 g_jp_diag 打开时打(发布版这条
                 * 在连打时最多 166 行/秒 = 332 次 WriteFile/秒, 纯诊断价值) */
                if (g_jp_diag)
                    dll_log2("[EMIT] t=%lu type=FONT a6=%02X n=%ld",
                             (unsigned long)now, (unsigned)FONT_BITS[i], (long)n);
            } else {
                /* ★v1.8.1 盲区修补: 0x01(玩家命中)此前**两侧都没有日志** ——
                 * DLL 侧这里被"命中太密不打"跳过, 宿主侧 S4+ 路线又不打 [INJ]
                 * (`vibration/mod.rs` 的 [INJ] 只在 legacy=S1 分支里)。
                 * ⇒ 一旦出现"命中没反馈", 无法判断是 DLL 没发还是宿主没震。
                 * 这里改为**每秒汇总一行**(不影响震动, 只补可观测性):
                 *   有 [EMIT1] 行 = DLL 确实在发 → 问题在宿主侧;
                 *   无 [EMIT1] 行 = 事件没进环 → 问题在 DLL 侧(看 [FNTB]/[FNT])。 */
                s_hit1Acc += n;
                if (now - s_hit1Log >= 1000) {
                    s_hit1Log = now;
                    dll_log2("[EMIT1] t=%lu type=FONT a6=01 n=%ld (1s累计)",
                             (unsigned long)now, (long)s_hit1Acc);
                    s_hit1Acc = 0;
                }
            }
        }
    }
}

/* ---- v1.2.1: FONT 单一主分类(对齐 90US 手感) ----
 * ★根因: 90US 的 FONT 分类是【else-if 优先级链】——一次飘字事件**只计 1 个通道**
 *   (优先级 0x20 > 0x10 > 0x08 > 0x04 > 0x01 > 0x02, 见 90US hooks.c:150-155),
 *   且**完全不判 host**(90US vib_dispatch_common_hit: `(void)obj;(void)a2;(void)a3;`)。
 *   而 JP 之前是【每位独立计数 + 归属矩阵】→ 一次多位事件(如 "1|2|4|8|H|h")给 6 个
 *   通道各计 1 次。实测 v1.2.0 段 2094 条: JP 5260 次 vs 90US 2038 次 = **多计 158%**
 *   (命中 +971% / 特效 +339% / 状态 +400%) → 震动过量 + 宿主 combo_hits 虚高。
 * ★归属问题的真相(v1.2.1 定案): 90US 的"单一主分类"**本身就消解了归属问题**——
 *   打怪时目标侧受击字 "2|8|H|h" 按优先级只计 2(DOT), 不会污染 h(受击)通道。
 *   JP 之前需要归属矩阵, 正是因为"每位独立"把目标侧位也计了。
 *   且实测 a2 与 [玩家全局] 不同域(本段 host==pl 恒 0, §29) —— 归属矩阵本就不可靠。
 * ⇒ 修正 = 严格复刻 90US: 单一主分类 + 不判 host。
 *
 * ★v1.3.0: 0x10(特殊) 恢复发送 —— 撤除 v0.9y 的"整条丢弃"。
 *   证据(2026-10-16 静态复核 90US 源码):
 *     90US `hooks.c:140/151/179-180` —— 0x10 计入 g_cnt_special, 且
 *     `vib_flush_counts()` **确实发** `vib_collect(VEV_FONT, 0x10, ...)`。
 *     旧注释"与 90US 该支'已停发'等价"**不成立**(90US 从未停发 0x10)。
 *   为什么旧决策的理由已失效:
 *     v0.9y 停发 0x10 的起因是"平A白字带 0x10 → 打到「特殊攻击」滑块 = 普攻乱震"。
 *     那是**每位独立计数**时代的问题(一次 0x20|0x10 事件把 0x10 也计了一份)。
 *     v1.2.1 改成单一主分类后, 0x20 顶位事件只计 0x20, 已不会再污染 0x10;
 *     此时仍 early-return ⇒ **只有"顶位恰好是 0x10"的事件被整条吞掉**,
 *     而这类事件 90US 是照发的。
 *   影响的量化(实机日志 v1.2.4 会话):
 *     208 条 [FNT] 中 47 条(22.6%)顶位为 0x10 被整条丢弃; 全历史 10017 条丢 2637 条(26.3%)。
 *     宿主 `vibration.rs:691` `is_attack = a6 & (FONT_ATTACK|FONT_SPECIAL)` ——
 *     0x10 **计入 is_attack**, 直接喂 combo_hits / density_hits ⇒ 丢 0x10 = 连击密度偏低 = 用户所述"震动丢失"。
 *   回退: 恢复本函数内的 `if (bit == 0x10) return;` 即可。 */
static const DWORD FONT_PRIO[6] = { 0x20, 0x10, 0x08, 0x04, 0x01, 0x02 };  /* 90US 优先级序 */

static void vib_dispatch_font(DWORD host, DWORD a6, DWORD ret)
{
    int i;
    (void)host;                              /* v1.2.1: 不判归属, 与 90US 一致 */
    if (ret == FONT_RET_SELFSTATE) return;   /* 自身状态流(城镇 4~5条/秒)维持丢弃 */
    for (i = 0; i < 6; i++) {
        DWORD bit = FONT_PRIO[i];
        if (!(a6 & bit)) continue;
        InterlockedIncrement(&s_fcnt[i]);    /* ★单一主分类: 只计优先级最高的一支 */
        return;
    }
}

/* 震屏: idx5 核心(按 ret 分类) / idx6 收口([shake screen] 直发)
 * v0.9n: 去抖按 idx 分槽(i5/i6 独立 200ms); 发送诊断日志 [EMIT](限频 500ms/通道)
 * 便于与宿主日志对时(定位"DLL 发了宿主没震"断点)。 */
static void vib_dispatch_shake(int idx, DWORD str_bits, DWORD time_ms, DWORD ret)
{
    DWORD now;
    static volatile LONG s_lastShake[2];
    if (!collector_emit_enabled()) return;
    now = GetTickCount();
    /* ★v1.0.6: 日志移到去抖之前 —— 旧版 200ms 去抖在日志前, 落在微震窗口内的
     * 词条震屏调用会被静默吞掉(实测: i5 131 条全是同一签名, 用户用过的震屏
     * 技能无踪迹)。shake 本就 no-emit(对齐 90US, 走 KILL 通道), 原 200ms 节流
     * 只是在遮日志 —— 现仅保留 50ms 防刷屏(单帧 AOE 连发去重, 仍能显示
     * 不同参数的调用, 词条 200ms/400ms 震屏不会被 50ms 窗口吞)。 */
    {
        int slot = (idx == 6) ? 1 : 0;
        DWORD last = (DWORD)InterlockedCompareExchange(&s_lastShake[slot], 0, 0);
        if (now - last >= 50) {
            InterlockedExchange(&s_lastShake[slot], (LONG)now);
            /* ★★v1.9.0 性能: 这条日志**在 hook 内 = 跑在游戏自己的线程上**,
             * 直接 WriteFile(2 次/行) + 抢日志临界区 —— 采集线程同时在写时,
             * 游戏线程会被另一个线程的磁盘写阻塞 = 离散卡顿。发布版一律不打;
             * 标定(放 DfoVibrationJP.diag)时才恢复。 */
            if (g_jp_diag)
                dll_log2("[SHK] i%d t=%lu str=%08X ms=%08X ret=%08X",
                         idx, (unsigned long)now, str_bits, time_ms, ret);
        }
    }
    /* ★v0.9p 接口对齐 90US: SKILL_HIT(24)/SHAKE_SCREEN(22) 在 90US 1.5 版
     * 全部注释搁置、从不发送(90US hooks.c: "【技能震动】已搁置"/"镜头震动搁置")。
     * 90US 用户感知的"技能震屏"= VEV_KILL(21) 释放技能计数(玩家对象+0x59CC 轮询)。
     * ⇒ 90JP 同样停发 22/24(宿主风暴静音也会吞它们), 改走 KILL 通道(collector)。
     * hook 与 [SHK] 日志保留作采集参照。
     * 词条机制(90CN 镜头震动真相v13, JP 同构核对 2026-10-15):
     *   [shake screen]词条 → 技能发动 0x01D95AC0(vt+0xD4C 门禁, 200ms)
     *   / 0x02267550(case2, 400ms) → 收口 0x01ECD270(i6) → 核心 0x01ECBEE0;
     *   相机直接写路径 setter = 0x01ECC100(US sub_1E25760 同构候选, 写相机
     *   +0x7A8 强度, 绕过 i5/i6) —— 待挂 idx7 观测。 */
    (void)ret;
}

void __cdecl vib_plogb(int idx, DWORD thi, DWORD a1, DWORD a2, DWORD a3,
                       DWORD a4, DWORD a5, DWORD retaddr)
{
    int b;
    (void)thi;
    if ((unsigned)idx >= PROBE_COUNT) return;
    if (g_jp_diag) InterlockedIncrement(&g_pcnt[idx]);

    if (idx == 4) {
        /* a6 位计数: 每置位单独计(同一事件可多位, 90US 同构) */
        if (g_jp_diag) {
            for (b = 0; b < 6; b++)
                if (a5 & FONT_BITS[b]) InterlockedIncrement(&g_fontbits[b]);
            {
                DWORD w = (DWORD)InterlockedIncrement(&g_fring.w) - 1;
                FontEvt *e = &g_fring.e[w % FONT_RING];
                e->a2 = a1;
                e->a6 = a5;
                e->ret = retaddr;
                e->pl = rd(JP_PLAYER_OBJ);
                e->tick = GetTickCount();
            }
        }
        vib_dispatch_font(a1, a5, retaddr);     /* v0.9l: 接线(内部限频+过滤) */
    } else if (idx == 5 || idx == 6) {
        if (g_jp_diag) {                       /* ★v1.9.0: 环转储是标定项 */
            DWORD w = (DWORD)InterlockedIncrement(&g_sring.w) - 1;
            ShakeEvt *e = &g_sring.e[w % SHAKE_RING];
            e->idx = idx; e->a1 = a1; e->a2 = a2; e->ret = retaddr;
            e->tick = GetTickCount();
        }
        vib_dispatch_shake(idx, a1, a2, retaddr); /* v0.9l: 接线 */
    }
}

/* ★v1.4.0-DIAG: idx4 fontCreate(0xD84500, cdecl) 的**全参数**捕获入口。
 * 行为与 v1.3.0 逐字节一致 —— 仍按 arg5(=a5) 做类型分类与发射; 本函数只是
 * **额外**把 arg1..arg6 + retaddr 存进 ProbeArgs, 供 probe_flush 的 [PA] 转储,
 * 用来判定"真正的类型标志位是哪个栈参"(判据: 取值应只有 ~5 个单一位)。
 * 判定依据与推导见 交接文档 §49 / 手感彻查报告 §7。 */
/* ★v1.5.0: FONT 类型标志位取 **creator arg6**(= a6)，不再取 arg5。
 * ------------------------------------------------------------
 * 逆向铁证(2026-10-16, 见 交接文档 §50)：
 *  D84500(creator, cdecl 9 参) → 0xD823F0(initializer, thiscall) 的压栈顺序为
 *    arg9,arg8,arg7,R,L,arg6,arg5,arg4,arg3,arg2
 *  ⇒ creator 的 arg2..arg9 依次成为 initializer 的 1..10 号栈参。
 *  即: initializer arg4 = creator arg5; initializer arg5 = creator arg6。
 *  initializer 内部对 **自己的 [ebp+0x18]**(= 第 5 个栈参 = creator arg6) 做全套位测试:
 *    0xD82816 test cl,8 / 0xD82824 test cl,4 / 0xD8283D test cl,1
 *    0xD8286F test al,0x20 / 0xD82943 test byte[ebp+0x18],1 / 0xD8294D ...,2
 *    0xD82A1E ...,3 / 0xD8391D ...,0x40
 *  ⇒ creator arg6 才是类型标志位(位掩码)。
 *  而 **creator arg5**(= initializer arg4) 在 0xD82500/0xD82540 处被
 *    `cmp [ebp+0x14],0` + `movd xmm0,[ebp+0x14]; cvtdq2ps` 当**整数参与浮点运算**,
 *    还与向量容器一起遍历 ⇒ 它是**伤害数值/计数**, 不是标志位。
 *  90US 的 stub7 钩的是 initializer(sub_E010E0), 读其**第 5 个栈参** ——
 *    正是 creator arg6。故 US 侧 a6 只有 5 个单一位取值, 而 JP 旧版读到的是数字。
 * 回退: 把下方四处 a6 改回 a5 即可。 */
void __cdecl vib_flog(int idx, DWORD a1, DWORD a2, DWORD a3, DWORD a4,
                      DWORD a5, DWORD a6, DWORD retaddr)
{
    int b;
    ProbeArgs *p;
    if ((unsigned)idx >= PROBE_COUNT) return;
    /* ★★v1.9.0 性能: 本函数在 hook 内(游戏线程)执行。全参数转储(ProbeArgs)
     * 与飘字环只服务 [PA]/[FNT] 日志 —— 发布版整体跳过, 只留 vib_dispatch_font
     * 这条功能性路径。idx4 是每次飘字都走的热点, 这是本版最大的线程内减负项。 */
    if (g_jp_diag) {
        InterlockedIncrement(&g_pcnt[idx]);
        p = &g_pargs[idx];
        p->thi = 0;                 /* cdecl: 无 this */
        p->a1 = a1; p->a2 = a2; p->a3 = a3;
        p->a4 = a4; p->a5 = a5; p->a6 = a6;
        InterlockedIncrement(&p->n);
    }

    if (idx != 4) return;

    if (g_jp_diag) {
        /* a6 位计数: 每置位单独计(同一事件可多位, 90US 同构) */
        for (b = 0; b < 6; b++)
            if (a6 & FONT_BITS[b]) InterlockedIncrement(&g_fontbits[b]);
        {
            DWORD w = (DWORD)InterlockedIncrement(&g_fring.w) - 1;
            FontEvt *e = &g_fring.e[w % FONT_RING];
            e->a2 = a1;
            e->a6 = a6;
            e->ret = retaddr;
            e->pl = rd(JP_PLAYER_OBJ);
            e->tick = GetTickCount();
        }
    }
    vib_dispatch_font(a1, a6, retaddr);
}

int probe_install(void)
{
    int i, ok = 0;
    /* ★★v1.9.3 性能: 发布版只装**会真正发事件**的探针。
     * 依据(源码级清点 vib_ploga/vib_plogb/vib_flog 的发射点):
     *   0  applyDamage   不直接发, 但喂 idx1 的"真死门禁"(s_lastDmgObj/Tick) ⇒ 必需
     *   1  unitDeath     → VEV_TARGET_DIE
     *   4  fontCreate    → FONT 全通道(vib_dispatch_font)
     *   8  seasonShake   → VEV_KILL(21)
     *   9  monsterDeath  → VEV_TARGET_DIE
     *  10  bossKillShake → VEV_FINAL_KILL(17)
     * 其余 2 setMaxHP / 3 unitCtor / 5 shakeCore / 6 shakeScreen / 7 camSetter
     *   在发布版**零发射**(5/6 的 `vib_dispatch_shake` 体内 `vib_collect` 数 = 0;
     *   2/3/7 只写事件槽/日志) —— 却各要付一次完整 pushad/pushfd 往返 + 远跳。
     * 标定(diag=1)时照旧全装。 */
    static const BYTE rel_keep[PROBE_COUNT] = {
        1, 1, 0, 0, 1, 0, 0, 0, 1, 1, 1
    };
    extern void vib_pstuba_0(void), vib_pstuba_1(void),
                vib_pstuba_2(void), vib_pstuba_3(void);
    extern void vib_pstubd_4(void);      /* ★v1.4.0-DIAG: cdecl 全参数捕获 */
    extern void vib_pstubb_5(void), vib_pstubb_6(void);
    extern void vib_pstuba_7(void), vib_pstuba_8(void), vib_pstuba_9(void);
    extern void vib_pstuba_10(void);
    static void *stubs[PROBE_COUNT] = {
        (void*)vib_pstuba_0, (void*)vib_pstuba_1,
        (void*)vib_pstuba_2, (void*)vib_pstuba_3,
        (void*)vib_pstubd_4, (void*)vib_pstubb_5, (void*)vib_pstubb_6,
        (void*)vib_pstuba_7, (void*)vib_pstuba_8, (void*)vib_pstuba_9,
        (void*)vib_pstuba_10,
    };

    if (g_installed) return 0;

    g_page = (BYTE *)VirtualAlloc(NULL, PROBE_COUNT * 32,
                                  MEM_COMMIT | MEM_RESERVE,
                                  PAGE_EXECUTE_READWRITE);
    if (!g_page) { dll_log2("[PROBE] VirtualAlloc failed"); return 0; }

    for (i = 0; i < PROBE_COUNT; i++) {
        BYTE *p = (BYTE *)g_probes[i].target;
        int L = g_probes[i].hookLen;
        MEMORY_BASIC_INFORMATION mbi;
        /* ★v1.9.3: 发布版跳过零发射的探针(见函数头 rel_keep)。g_targets[i] 保持 0,
         * probe_uninstall 会正确地不动它。 */
        if (!g_jp_diag && !rel_keep[i]) continue;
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
            if (p[0] != 0xE9) {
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
    /* ★★v1.9.0 性能: dstr unwrap 钩子(0x02D6BE00)挂在**极热**的函数上
     * (每次字符串解密都走), 而它产出**零个震动事件** —— 只有 1 行 [STR] 日志。
     * 发布版不挂 = 游戏线程彻底少一个热钩子。标定(diag)时恢复。
     * textout 钩子当前已被 REFUSE(槽不是 gdi32 导入), 一起放到 diag 后面。 */
    if (g_jp_diag) {
        extern int str_install(void);
        extern int textout_install(void);
        str_install();
        textout_install();
    }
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
    {
        extern void str_uninstall(void);
        extern void textout_uninstall(void);
        str_uninstall();
        textout_uninstall();
    }
    dll_log2("[PROBE] uninstalled");
}

static void dmg_dump(void)
{
    /* ★v1.8.3 稳定性: 游标改无符号 + 有符号差值判断。旧版用 LONG 计数, 事件数
     * 越过 2^31 后变负 ⇒ `from % DMG_RING` 变负下标 ⇒ 数组越界读(未定义行为)。
     * 触发需要约 2^31 次事件(≈287 天连续战斗), 属理论项 —— 但既然是 UB, 一并收掉。 */
    DWORD w = (DWORD)g_ring.w;
    DWORD from = (DWORD)s_ringDump;
    int shown = 0;
    if ((LONG)(w - from) > DMG_RING) from = w - DMG_RING;
    for (; (LONG)(w - from) > 0 && shown < 20; from++, shown++) {
        DmgEvt *e = &g_ring.e[from % DMG_RING];
        /* hp 以 hi:lo 十六进制对输出(jp_vformat 无 64 位格式) */
        DWORD d_lo = e->old_lo - e->new_lo;
        DWORD d_hi = (e->old_hi - e->new_hi) - (e->old_lo < e->new_lo ? 1u : 0u);
        dll_log2("[DMG] t=%lu obj=%08X hp=%08X:%08X->%08X:%08X d=%08X:%08X%s",
                 (unsigned long)e->tick, e->obj,
                 e->old_hi, e->old_lo, e->new_hi, e->new_lo,
                 d_hi, d_lo,
                 (e->pl && e->obj == e->pl) ? " **PLAYER**" : "");
    }
    s_ringDump = (LONG)w;
}

/* v0.9k: 飘字事件倾泻 —— 90US analyze 同款: a6 位 + ret 归因 */
static const char *font_bits(DWORD a6, char *buf, int cap)
{
    /* 静态输出如 "20|01" 或 "00"; 不用浮点/长格式(jp_vformat 限制) */
    static const char  names[6] = { '2','1','8','4','H','h' };  /* 序: DOT,SPC,STATE,FX,HIT,HURT */
    int i, o = 0;
    buf[0] = 0;
    for (i = 0; i < 6 && o < cap - 2; i++) {
        if (a6 & FONT_BITS[i]) {
            if (o && o < cap - 1) buf[o++] = '|';
            buf[o++] = names[i];
        }
    }
    buf[o] = 0;
    if (!o) { buf[0] = '0'; buf[1] = 0; }
    return buf;
}

static void font_dump(void)
{
    DWORD w = (DWORD)g_fring.w;                 /* ★v1.8.3: 同 dmg_dump, 收掉负下标 UB */
    DWORD from = (DWORD)s_fontDump;
    int shown = 0;
    char bits[16];
    if ((LONG)(w - from) > FONT_RING) from = w - FONT_RING;
    for (; (LONG)(w - from) > 0 && shown < 24; from++, shown++) {
        FontEvt *e = &g_fring.e[from % FONT_RING];
        dll_log2("[FNT] t=%lu a2=%08X a6=%s ret=%08X pl=%08X",
                 (unsigned long)e->tick, e->a2,
                 font_bits(e->a6, bits, sizeof(bits)),
                 e->ret, e->pl);
    }
    s_fontDump = (LONG)w;
}

static void font_bits_dump(void)
{
    static const char *nm[6] = { "0x20DOT", "0x10SPC", "0x08STATE", "0x04FX", "0x01HIT", "0x02HURT" };  /* 序=FONT_BITS */
    int i;
    for (i = 0; i < 6; i++) {
        LONG v = InterlockedExchange(&g_fontbits[i], 0);
        if (v > 0) dll_log2("[FNTB] %s n=%ld", nm[i], (long)v);
    }
}

/* v0.9l: 震屏事件倾泻(idx5/6) */
static void shake_dump(void)
{
    DWORD w = (DWORD)g_sring.w;                /* ★v1.8.3: 同 dmg_dump, 收掉负下标 UB */
    DWORD from = (DWORD)s_shakeDump;
    int shown = 0;
    if ((LONG)(w - from) > SHAKE_RING) from = w - SHAKE_RING;
    for (; (LONG)(w - from) > 0 && shown < 12; from++, shown++) {
        ShakeEvt *e = &g_sring.e[from % SHAKE_RING];
        /* a1/a2 float 位模式 → hex; 强度换算由宿主做 */
        dll_log2("[SHK] i%d t=%lu str=%08X ms=%08X ret=%08X",
                 e->idx, (unsigned long)e->tick, e->a1, e->a2, e->ret);
    }
    s_shakeDump = (LONG)w;
}

void probe_flush(void)
{
    int i;
    /* ★★v1.9.0 性能: 本函数是 6ms 轮询线程上的标定诊断入口 —— 环转储
     * (dmg/font/shake 每 tick 最多 56 行) + dstr 解密扫描(str_flush)。
     * 发布版直接返回: 它与"发不发震动"完全无关, 实测占本次会话日志的 72%。
     * 需要标定时在 DLL 同目录放 DfoVibrationJP.diag(见 dfovibjp.c init)。 */
    if (!g_jp_diag) return;
    for (i = 0; i < PROBE_COUNT; i++) {
        LONG v = InterlockedExchange(&g_pcnt[i], 0);
        if (v > 0) {
            dll_log2("[P] idx=%d %s n=%ld", i, g_probes[i].name, (long)v);
            if (g_probes[i].cap) {
                ProbeArgs *p = &g_pargs[i];
                LONG an = InterlockedExchange(&p->n, 0);
                if (an > 0 && i != 0)
                    dll_log2("[PA] idx=%d %s n=%ld this=%08X a=%08X %08X %08X %08X %08X %08X",
                             i, g_probes[i].name, (long)an, p->thi,
                             p->a1, p->a2, p->a3, p->a4, p->a5, p->a6);
            }
            if (i != 0) {
                EvtSlot *s = &g_evt[i];
                LONG on = InterlockedExchange(&s->n, 0);
                if (on > 0) {
                    dll_log2("[EVT] idx=%d %s t=%lu obj=%08X vt=%08X hp=%08X:%08X mx=%08X:%08X%s",
                             i, g_probes[i].name, (unsigned long)s->tick,
                             s->obj, s->vtbl, s->hp_hi, s->hp_lo,
                             s->mx_hi, s->mx_lo,
                             (s->pl && s->obj == s->pl) ? " **PLAYER**" : "");
                }
            }
        }
    }
    dmg_dump();
    font_dump();
    font_bits_dump();
    shake_dump();
    {
        extern void str_flush(void);
        str_flush();
    }
}

