/* ============================================================
 * 90JP 采集器 (collector.c)
 * ============================================================
 * 两层: 
 *   ① 每 6ms 的轮询采集(与 90US 同构, 地址来自 g_anchors)
 *   ② 每 ~1.2s 的探针快照(PROBE/SCAN), 用一次实机运行完成标定
 *
 * 采集哲学对齐 90US 新版:
 *   - 轻 hook / 重轮询 / 聚合冲刷
 *   - 但 90JP 地址未定, 所以先"只打日志不发事件", 等标定后再开
 * ============================================================ */
#include <windows.h>
#include <string.h>
#include "anchors.h"
#include "common/vib_protocol.h"

extern void dll_log2(const char *fmt, ...);
extern void vib_collect(int type, DWORD strength, DWORD tick, DWORD count);
extern void vib_flush_font(void);   /* v1.0.7: FONT 聚合冲刷(probejp.c, 90US 同构) */
extern int anchors_is_code(DWORD addr);
/* ★v1.9.0: 标定诊断总开关(probejp.c 定义, dfovibjp.c 在 init 时按哨兵文件置位) */
extern int g_jp_diag;

/* 总开关: 标定完成前不发事件(只打日志), 避免用错地址乱震 */
static int g_emit = 0;
void collector_set_emit(int on) { g_emit = on; }
int  collector_emit_enabled(void) { return g_emit; }

void probe_tick(DWORD now);
#define PROBE_PERIOD_MS 1200
static DWORD s_lastProbe;

/* ---------------- 内存读 (v1.2.0 性能优化: 页级缓存) ----------------
 * 旧 rd()/rdf() 每次调用都做 VirtualQuery(★内核调用), 是最大热点:
 *   - poll_kscan_jp 每 6ms 扫 256 槽 → 4.2 万次 VirtualQuery/秒
 *   - poll_kscanw_jp 每 250ms 扫 768 槽 → 3 千次/秒
 * 优化: 4KB 页粒度缓存, 命中即免内核调用。512 项 ≈ 2.5KB。
 * ★正确性纪律:
 *   - 只缓存"可读"(1); "不可读"不缓存(0), 下一轮照旧走 VirtualQuery ——
 *     因为游戏会动态 commit/释放内存, 缓存负结果会永久读不到新页;
 *   - 条目带 TTL(2s): 过期重新 VirtualQuery —— 防页被 unmap 后仍读(会崩)。
 *   - 命中时校验页基址一致(防哈希冲突误判)。 */
#define PCACHE_N 512
#define PCACHE_TTL 2000
static DWORD g_pcTag[PCACHE_N];    /* 页基址+1 (0 = 空) */
static DWORD g_pcTick[PCACHE_N];   /* 缓存时刻 */

static int mem_ok(DWORD a, DWORD sz)
{
    DWORD pg, h, now;
    MEMORY_BASIC_INFORMATION mbi;
    (void)sz;
    pg = a & ~0xFFFu;
    h = (pg >> 12) & (PCACHE_N - 1);
    now = GetTickCount();
    if (g_pcTag[h] == pg + 1 && now - g_pcTick[h] < PCACHE_TTL)
        return 1;                                    /* 可读缓存命中(带 TTL) */
    if (VirtualQuery((LPCVOID)pg, &mbi, sizeof(mbi)) == 0 ||
        mbi.State != MEM_COMMIT ||
        (mbi.Protect & (PAGE_NOACCESS | PAGE_GUARD)))
        return 0;                                    /* 不可读: 不缓存负结果 */
    g_pcTag[h] = pg + 1; g_pcTick[h] = now;          /* 只缓存可读 */
    return 1;
}
static DWORD rd(DWORD a) { return mem_ok(a, 4) ? *(volatile DWORD *)a : 0; }
static float rdf(DWORD a) { return mem_ok(a, 4) ? *(volatile float *)a : 0.0f; }

/* ---------------- ① 轮询采集 (v0.9s: 90US 候选槽死轮询已全部删除) ----------------
 * 现存轮询(见 jp_poll): poll_rank_jp / poll_move_v9m / poll_kscanw_jp /
 *   poll_posdump / poll_player_hp / poll_slots_jp / vib_flush_font。
 * v1.2.0 已删: poll_kscan_jp(旧KSCAN)/poll_score_scan/poll_gscan/poll_gscan2。
 * 历史: poll_move/poll_font_container(90US 地址, count=3000 狂震地雷)/jp_poll_vec/
 *       poll_move_jp/jp_poll_statics/jp_poll_objid/jp_poll_objscan —— 全部退役删除。 */

void jp_poll(void);

void collector_poll(void)
{
    /* ⚠ 只跑 90JP 自有采集。所有以 90US 候选地址驱动的轮询
     * (poll_move/poll_font_container/poll_rank/poll_kill/poll_cam) 已全部移除:
     * 90US 数据槽在 90JP 全是垃圾指针(实测 8/8 INVALID), poll_rank 更会
     * 直接调用 90US 函数地址(00:35 崩溃转储: eip=01DD4D60, ecx=FFFFFFFF)。
     * 90US 地址将来只准以【签名校验过的 hook】形式回归, 不准裸调/裸解引用。 */
    DWORD now = GetTickCount();
    /* ★v1.9.0: [ANCHOR] dump 打的是**启动时那次 anchors_init 填的静态表**,
     * 运行期永不变化(本次会话实测 193 行全是同一串 "90JP 地址不同" 的复读)
     * ⇒ 只在标定模式周期打, 发布版只有启动那一次(见 anchors_init)。 */
    if (g_jp_diag && now - s_lastProbe >= PROBE_PERIOD_MS) { s_lastProbe = now; probe_tick(now); }
    jp_poll();          /* [F]/[S]/[C]/[X]/[H]/[POS]/[HP?] —— 全部 mem_ok 保护, 只读 */
}

/* ---------------- ② 探针快照 (标定用) ---------------- */
/* 一个探针 tick: 打出所有"地址候选"的当前值, 用户按标记文件/操作时序对照 */

/* 候选全局槽: 90US 值, 观察哪个槽的值"像对象/在变化" */
void probe_tick(DWORD now)
{
    (void)now;
    /* v0.9s: [PROBE] glob/[SCAN] 90US 候选槽轮询已退役(§11.4/§13.3),
     * 保留 anchors_dump 作启动诊断。 */
    anchors_dump();
}




/* ---- v1.0.3: 评分对象修复(核心) + [SCORE2] 字段级 dump ----
 * ★根因定案(2026-10-15 静态+实机日志, 推翻交接文档 §17/§24/§26 三处结论):
 *  1. [0x042F099C] 是【活的评分管理器全局】: 全镜像 253 处字节级引用, 绝大多数
 *     为 mov ecx,[099C];call thiscall, 多处 cmp [099C],0 null 门(0=闲置态)。
 *     游戏自身读路径 0x01ED1AE0: mov ecx,[099C]; call rank_dmg(0x01E797E0);
 *     call rank_level(0x01E76B00) → cmp/mov [ebx+0x524],esi —— 与 90US
 *     "UI对象+0x524 评分等级"(写点 0x1E2B9ED) 逐指令同构(黄金标准实锤)。
 *  2. 实机日志([SCORE] 行): 099C 城镇=0, 进副本后 = 0x338290C0~0x3BA090C0
 *     高位指针 —— ARAD.exe 是 LAA(4GB 空间), 完全合法。旧有效性过滤
 *     obj>=0x10000000 即拒 → 真对象从未被轮询; fallback 0990(全镜像仅 1 处
 *     引用, 非对象槽)恒喂 lvl=8 → 评分六轮不收敛的直接根因。
 *     交接文档"099C 浮点位形非指针"是把指针值按 float 解读的误判。
 * v1.0.8 处置(用户指令: 按 90US 思路, 别搞门禁): 只查空指针 + mem_ok try_read
 * 等价; 对象已实证(AOB 同构两处 + +BE8 伤害/+C0C 评分点字段语义), RANKING
 * 直接上线。 */
#define JP_SCORE_OBJ   0x042F099CUL
#define JP_FN_RANK_DMG   0x01E797E0UL
#define JP_FN_RANK_LEVEL 0x01E76B00UL

typedef int (__attribute__((thiscall)) *FnGetDmgJp)(int thisptr);
typedef int (__attribute__((thiscall)) *FnGetRankJp)(int thisptr, int dmg);

static volatile LONG s_rankLast = -1;
static volatile LONG s_kpLast = 0;   /* ★v1.8.0: KILLPOINT 评分点累加器上次值(US g_scoreLast 同构) */
static DWORD s_rankLastTick = 0;
static int   s_rankVerified;      /* 0=未校验 1=通过 -1=失败永久禁用 */

/* v0.9s 裸调门禁(兑现 probejp.h 承诺): 首调前 memcmp 两函数序言,
 * 客户端更新 → 序言变 → 永久禁用并留日志, 杜绝 00:35 那类跳转崩溃。 */
static int rank_verify_gates(void)
{
    /* v0.9v 修正: 原签名写成"函数尾部片段", 与真实序言不符 → gate FAIL 常开。
     * 真实序言(EXE 字节级提取): */
    static const BYTE sigDmg[10]  = { 0x56,0x8B,0xF1,0x8B,0x0D,0x50,0x70,0x3F,0x04,0x85 };
    static const BYTE sigLvl[10]  = { 0x55,0x8B,0xEC,0x8B,0x81,0xE8,0x0B,0x00,0x00,0x85 };
    BYTE *pDmg = (BYTE *)JP_FN_RANK_DMG, *pLvl = (BYTE *)JP_FN_RANK_LEVEL;
    if (memcmp(pDmg, sigDmg, sizeof(sigDmg)) != 0) return -1;
    if (memcmp(pLvl, sigLvl, sizeof(sigLvl)) != 0) return -1;
    return 1;
}

/* ============================================================
 * ★v1.8.2 稳定性守卫: 裸调游戏函数之前, 把"可信性"验到底
 * ------------------------------------------------------------
 * 起因(2026-10-17 实机崩溃定案 · 0xC0000005, 用户报"角色受到攻击后概率闪退"):
 *   `poll_rank_jp` 裸调 rank_dmg(0x01E797E0), 而它内部是**无条件虚调用**:
 *       mov ecx,[0x043F7050]   ; ① 玩家对象全局
 *       mov eax,[ecx]          ; ② 玩家 vtable
 *       mov edx,[eax+0xC08]    ; ③ vtable 槽
 *       call edx               ; ④ ★虚调用(返回值参与伤害计算)
 *   玩家对象在"进/出副本、受击状态切换、对象重建"等瞬间可能处于半初始化态,
 *   此时 ②/③ 读到垃圾 ⇒ ④ 跳进 int3(CC) 填充区 ⇒ 访问违例。
 * 实机证据:
 *   - 转储 client-34168-… event4: code=0xC0000005 addr=0x01A5EEB0,
 *     **该地址落在一片 CC(int3) 填充内** ⇒ 典型的"通过坏 vtable 调进代码空洞";
 *   - 每次崩溃地址都不同(01A5EEB0 / 01A12C5B / 0E9B0146) = 野指针特征;
 *   - 崩溃 tick=24214312 与 [EMIT] KILLPOINT/poll_rank_jp 同毫秒;
 *   - 用户观察"受击后概率闪退" —— 受击时评分等级/对象状态切换最频繁, 窗口最大。
 * 说明: **这不是 v1.8.0 引入的** —— 裸调与那条虚调用自 v1.0.8 就在, 只是概率性暴露。
 *
 * ⇒ 处置: 调用前把 ①→④ 四跳全部校验(每一跳都要求落在**主模块 ARAD.exe 的映射内**,
 *   且虚调用目标所在页必须**可执行**)。任一不可信 → 本次跳过评分读取(本 poll 不震,
 *   绝不崩)。代价: 玩家对象重建的极短窗口内 RANKING/KILLPOINT 少几帧 —— 可接受。
 *
 * ★★★v1.9.0 修正: 上面的"每一跳都要在主模块内"**对第 ① 跳是错的** ——
 *   玩家对象是堆对象, 不是镜像内对象。该错误使闸门在副本里恒失败, 评分通道
 *   被整条闸死(实机铁证见下方 jp_rank_dmg_safe 上方注释)。现已改为
 *   "对象只要求可读 / vtable 与调用目标才要求在主模块内且可执行"。
 * ============================================================ */
#define JP_RANKDMG_VSLOT   0xC08u

/* 地址是否落在主模块(ARAD.exe)映射内且当前可读。
 * 用 AllocationBase == 主模块基址 把堆/我们自己的 DLL/探针页全部排除在外。 */
static int jp_in_module(const void *p)
{
    MEMORY_BASIC_INFORMATION mbi;
    DWORD a = (DWORD)p;
    DWORD base = (DWORD)GetModuleHandleA(NULL);
    if (!a || !base) return 0;
    if (VirtualQuery(p, &mbi, sizeof(mbi)) == 0) return 0;
    if (mbi.State != MEM_COMMIT) return 0;
    if (mbi.Protect & (PAGE_NOACCESS | PAGE_GUARD)) return 0;
    return (DWORD)mbi.AllocationBase == base;
}

/* ★v1.9.1 删除 jp_exec(): 它只查"页可执行", 而本客户端几乎整个镜像都在一个
 * 巨大的可执行段里(va=0x1000 vsize=0x4FC4000), 连 CC 填充区都"可执行" ——
 * 这个判据不但没用, 还给了 v1.9.0 假的安全感。改用 jp_func_entry_ok() 直接看字节。 */

/* ★★★v1.9.0 重要修正: v1.8.2 的闸门**判错了不变量**, 把评分通道整条杀掉了。
 * ------------------------------------------------------------
 * 实机铁证(2026-10-17, v1.8.3 会话 tick 25092187 起 199 秒,
 *   <GAME_DIR>):
 *     [RANK] obj=00000000 (idle)              ×4    (前 20s, 还在城镇)
 *     [RANK] skip: 玩家vtable链不可信          ×39   (每 5s 一条, 直到会话结束)
 *     [RANK] lvl=                            **0 条**
 *     type=RANKING                           **0 条**
 *   ⇒ 只要玩家对象存在(进副本), 闸门**恒失败**, 评分通道全程不工作。
 * 根因: 旧代码对第 ① 跳用了 `jp_in_module(pl)` —— 要求**玩家对象指针本身**
 *   落在 ARAD.exe 镜像内。但玩家对象是**堆对象**(历史会话实测 obj=0x383CC100),
 *   AllocationBase 是堆, 不是主模块基址 ⇒ 这一跳永远为假。
 * 正确的不变量(与崩溃转储一致):
 *   ① 对象本人: 只要求**可读已提交页**(mem_ok)。它本来就在堆上。
 *   ② vtable : 要求落在**主模块镜像内** —— 玩家类 vtable 在 .rdata(实证:
 *              历史会话 rank_dmg 正常工作时那套 this 走的就是镜像内 vtable)。
 *   ③ 槽内目标: 要求在主模块内**且所在页可执行** —— 崩溃转储
 *              (0x01A5EEB0 落在一片 CC/int3 填充内)跳进去的正是这一跳。
 * 这样既恢复了功能性, 又保留了 v1.8.2 想防的那件事(野 vtable → 跳代码空洞)。
 * 回退: 把 ① 改回 `jp_in_module` 即可复现"评分通道被闸死"。
 * ------------------------------------------------------------
 * 同时顺手消掉一个内核调用热点: 旧版每 6ms 轮询都跑满 4 次 VirtualQuery
 *   (≈664 次内核往返/秒)。现在把"三跳可信"的结论按 **(pl,vt,fn) 三元组**缓存:
 *   游戏侧一旦重建玩家对象, 读出的三元组必然变 ⇒ 缓存立即失效并全量复检
 *   (安全性不依赖 TTL); TTL(500ms) 只是"页属性被改"的兜底。
 *   稳态成本: 3 次页缓存读 + 1 次 GetTickCount, 零 VirtualQuery。 */
#define JP_RANKVAL_TTL_MS 500
static DWORD s_valObj, s_valVt, s_valFn, s_valTick;

/* ============================================================
 * ★★★v1.9.1 堵住 v1.9.0 自己开出来的洞(离线核验 ARAD.exe 得出两条硬事实)
 * ------------------------------------------------------------
 * 事实 A —— 那条虚调用链逐字节确认(EXE 备份反汇编 0x01E797E0):
 *     01E797E0  56                 push esi
 *     01E797E1  8B F1              mov  esi, ecx            ; this = 评分对象
 *     01E797E3  8B 0D 50 70 3F 04  mov  ecx, [0x043F7050]    ; ① 玩家单位全局
 *     01E797E9  85 C9              test ecx, ecx
 *     01E797EB  75 04              jne  ...
 *     01E797F1  8B 01              mov  eax, [ecx]          ; ② vtable
 *     01E797F3  8B 90 08 0C 00 00  mov  edx, [eax+0xC08]    ; ③ 槽(偏移确认!)
 *     01E797F9  FF D2              call edx                 ; ★④ 就是崩溃点
 *     ⇒ `JP_RANKDMG_VSLOT 0xC08` 与三段读法**完全吻合**; 0x043F7050 是镜像内
 *       的**指针槽**(镜像初值 0, 运行期由 0x01B50827/0x01F238BE/0x0164A025/
 *       0x01F22EC4 等处以 `mov [0x043F7050], reg` 写入) ⇒ 指向的对象是
 *       **运行期分配**的, 不是镜像内静态对象 ⇒ v1.9.0 "第①跳不要求 in_module" 正确。
 *
 * 事实 B —— ★这个客户端的段布局使"页可执行"这一条**形同虚设**:
 *     段 va=0x001000 vsize=0x4FC4000 flags=X|R|CODE  →  0x401000..0x53C5000
 *     几乎**整个镜像都在一个巨大的可执行段里**。而那次崩溃的地址
 *     0x01A5EEB0 落在**一片 CC(int3) 填充内** —— CC 填充**就在这个可执行段里**。
 *     ⇒ `jp_exec()`(只查页可执行)**拦不住**那次崩溃。v1.9.0 把评分通道放开,
 *       等于把这条崩溃通道一起放开了。**必须直接看目标字节。**
 *
 * 本版判定(逐跳给原因码, 便于实机一轮定位):
 *   ① 对象  : `pl` 非 0/-1、4 字节对齐、可读已提交页        (不看 in_module: 堆对象)
 *   ② vtable: `vt` 非 0、4 字节对齐、`vt+0xC08` 可读         (不要求 in_module:
 *              该客户端 vtable 是否在镜像内无法离线确证, 强求会误杀)
 *   ③ 目标  : `fn` 非 0 且**在主模块镜像内** + **函数序言可信**
 *              (序言判据见 jp_func_entry_ok: 首字节 CC/00 一律否 —— 这正是
 *               那次崩溃的签名; 55 8B EC / 8B FF 直接是; 其余只放行 thiscall
 *               getter 的常见开头)
 *   任一不符 → 本 poll 跳过评分读取(不震, **不崩**)。
 *
 * 缓存: 结论按 **(pl,vt,fn) 三元组**缓存, 游戏侧一旦重建玩家对象三元组必变 ⇒
 *   立即失效全量复检(安全性不依赖 TTL); TTL(500ms) 只是"页属性被改"的兜底。
 *   稳态成本: 3 次页缓存读 + 1 次 GetTickCount, 零 VirtualQuery。
 * ============================================================ */
static DWORD s_skipReason;      /* 最近一次拒绝的原因码(1..4), 供限频日志 */
static DWORD s_skipCount;
static DWORD s_badPl, s_badVt, s_badFn;   /* 最近一次被拒时的三跳实测值(日志用) */
static DWORD s_badFnBytes;                /* 被拒目标的**前 4 字节**(判定白名单松紧用) */

/* 目标是否像**真函数入口** —— 这一条才是拦住那次 CC 填充崩溃的关键。
 * 只用页缓存读(rd/mem_ok), 不产生额外内核调用。
 * ⚠ 白名单若过严会误杀(评分通道再挂一轮); 故拒绝时把**前 4 字节**记进日志,
 *   实机一轮看到 reason=4 就能判定该加哪个字节。 */
static int jp_func_entry_ok(DWORD fn)
{
    DWORD w;
    BYTE b0, b1, b2;
    if (!fn || fn == 0xFFFFFFFFu) return 0;
    if (fn & 3u) return 0;                       /* 代码指针对齐 */
    if (!mem_ok(fn, 4)) { s_badFnBytes = 0; return 0; }
    w  = *(volatile DWORD *)fn;
    s_badFnBytes = w;
    b0 = (BYTE)w; b1 = (BYTE)(w >> 8); b2 = (BYTE)(w >> 16);
    /* ★CC(int3) 填充 / 全零页 / nop 填充 —— 崩溃转储里跳进去的就是 CC 填充 */
    if (b0 == 0xCC || b0 == 0x00 || b0 == 0x90) return 0;
    if (b0 == b1 && b1 == b2) return 0;          /* 连续三字节同值 = 填充 */
    /* MSVC 真序言 / hotpatch 序言: 直接放行 */
    if (b0 == 0x55 && b1 == 0x8B && b2 == 0xEC) return 1;   /* push ebp; mov ebp,esp */
    if (b0 == 0x8B && b1 == 0xFF) return 1;                 /* mov edi,edi (hotpatch) */
    /* thiscall getter 的常见开头(槽 +0xC08 语义 = "取当前伤害值", 可能没有标准栈帧) */
    switch (b0) {
    case 0x56: case 0x57: case 0x53: case 0x51:   /* push esi/edi/ebx/ecx */
    case 0x6A: case 0x68:                         /* push imm8 / push imm32 */
    case 0x83: case 0x81:                         /* sub esp, imm */
    case 0x8B: case 0x8D: case 0x8A:              /* mov / lea / mov r8 */
    case 0xB8: case 0xB9: case 0xBA: case 0xBB:   /* mov r32, imm32 */
    case 0x33: case 0x0F:                         /* xor r32,r/m32 / 0F 前缀 */
    case 0xE9:                                    /* jmp rel32 (转发桩) */
    case 0xFF:                                    /* call/jmp [..] (转发桩) */
        return 1;
    default:
        return 0;                                 /* 其余一律视为不可信 */
    }
}

/* 三跳可信判定(只在这个函数里做 VirtualQuery) —— 返回 0 且填 s_skipReason */
static int jp_chain_ok(DWORD pl, DWORD vt, DWORD fn)
{
    if (!pl || pl == 0xFFFFFFFFu || (pl & 3u) || !mem_ok(pl, 4)) {
        s_skipReason = 1; return 0;              /* ① 对象不可读/未对齐 */
    }
    if (!vt || (vt & 3u) || !mem_ok(vt + JP_RANKDMG_VSLOT, 4)) {
        s_skipReason = 2; return 0;              /* ② vtable 不可读 */
    }
    /* ★v1.9.2 ②b: 真 vtable 的**第 0 槽**也必然指向真函数 —— 用它来验"vt 本身
     * 是不是一张真 vtable"。这一步把"野指针恰好首字节落在白名单里"的概率再压
     * 一个数量级(纯指针垃圾要同时骗过 +0xC08 与 +0x00 两处)。成本: 1 次页缓存读。 */
    if (!jp_func_entry_ok(rd(vt))) {
        s_skipReason = 5; return 0;              /* ②b vtable 第 0 槽不像函数 */
    }
    if (!jp_in_module((const void *)fn)) {
        s_skipReason = 3; return 0;              /* ③ 目标不在主模块内 */
    }
    if (!jp_func_entry_ok(fn)) {
        s_skipReason = 4; return 0;              /* ③b ★目标像填充区(那次崩溃的签名) */
    }
    return 1;
}

/* 安全版 rank_dmg: 三跳全过才真正调用; 返回 0 = 不可信(调用方跳过本次)。 */
static int jp_rank_dmg_safe(int obj, int *out)
{
    FnGetDmgJp fnDmg = (FnGetDmgJp)JP_FN_RANK_DMG;
    DWORD pl, vt, fn, now;
    if (out) *out = 0;
    pl = rd(0x043F7050UL);              /* ① 玩家对象全局(JP_PLAYER_OBJ 同址,
                                         *    本文件后面才 #define, 此处用字面量) */
    if (!pl) return 0;
    vt = rd(pl);                        /* ② vtable(页缓存读, 不可读则得 0) */
    if (!vt) return 0;
    fn = rd(vt + JP_RANKDMG_VSLOT);     /* ③ 槽内目标 */
    if (!fn) return 0;
    now = GetTickCount();
    if (pl != s_valObj || vt != s_valVt || fn != s_valFn ||
        now - s_valTick > JP_RANKVAL_TTL_MS) {
        if (!jp_chain_ok(pl, vt, fn)) {
            s_skipCount++;
            s_badPl = pl; s_badVt = vt; s_badFn = fn;
            return 0;
        }
        s_valObj = pl; s_valVt = vt; s_valFn = fn; s_valTick = now;
    }
    if (out) *out = fnDmg(obj);          /* ④ 三跳可信 → 才调用 */
    return 1;
}

/* v1.0.8: 90US/90CN rank_poll 原样 —— 只查空指针 + try_read 等价(mem_ok),
 * 不做多余门禁(用户指令: 按 90US 思路, 别搞 vtable 门禁之类)。
 * 对象已实证(§34): AOB 同构两处命中; 运行时 38BC90C0 的 +BE8=伤害量级
 * (随战斗变化)/+C0C=评分点累加(读后清零小值) —— 字段语义与 US 评分对象
 * 一致, 纯结构体无 vtable。 */
static void poll_rank_jp(void)
{
    DWORD obj = rd(JP_SCORE_OBJ);
    DWORD now;
    LONG lvl, prev;
    if (s_rankVerified < 0) return;
    if (!s_rankVerified) {
        s_rankVerified = rank_verify_gates();
        if (s_rankVerified < 0) {
            dll_log2("[RANK] gate FAIL (prologue mismatch), poll disabled");
            return;
        }
    } else {
        /* ★v1.8.2: 序言门禁**周期性复检**(每 10s) —— 一次性校验无法覆盖
         * "运行期模块被改写/热重载" 的情况; 10s 一次 20 字节 memcmp 零成本。
         * 一旦复检失败 → 永久禁用评分读取(宁可少一路通道, 不做野调用)。 */
        static DWORD s_gateRecheck;
        DWORD nowg = GetTickCount();
        if (nowg - s_gateRecheck > 10000) {
            s_gateRecheck = nowg;
            if (rank_verify_gates() < 0) {
                s_rankVerified = -1;
                dll_log2("[RANK] gate 复检 FAIL → 永久禁用评分读取");
                return;
            }
        }
    }
    if (!obj || obj == 0xFFFFFFFFu || !mem_ok(obj + 0xC0C, 4)) {
        now = GetTickCount();
        if (now - s_rankLastTick > 5000) {
            s_rankLastTick = now;
            dll_log2("[RANK] obj=%08X (idle)", obj);
        }
        return;
    }
    now = GetTickCount();
    /* ★v1.8.0: KILLPOINT(12) 恢复发送 —— **对齐 90US 原设计**(2026-10-17)。
     * ------------------------------------------------------------
     * 90US `hooks.c:621-637` 原文:
     *   score+3084 = 评分点累加器 (明文, 每次命中累加); 只发正增量, count=1
     *   if (fk<1e8 && fk!=last) { last=fk; if (fk>last && fk>0) vib_collect(VEV_KILLPOINT, fk-last, now, 1); }
     * JP 侧同一字段 = `[评分对象+0xC0C]`, 语义**实测一致**(0~244 小值 / 每次命中
     * 累加 / 读后清)——见 方法论_评分与震屏_证据链_20261015.md:72。
     *
     * 为什么以前不发: v1.1.1 以"用户实测: 与命中重复"为由停发。
     *   ⇒ 但"与命中同频"**就是 90US 的原设计**(US 自己的注释就写"每次命中累加"),
     *     而且宿主对 12..25 族**忽略 strength**、直接给 `rank_gain[0]/100`(击杀点)
     *     —— 也就是每命中一下多一个固定增益的脉冲。停发 = 相对 90US **少了一路**。
     * **回退**: 删掉本段即可(或把 g_emit 条件去掉)。 */
    {
        DWORD fk = rd(obj + 0xC0C);
        if (fk < 100000000u) {
            DWORD last = (DWORD)InterlockedCompareExchange(&s_kpLast, 0, 0);
            if (fk != last) {
                InterlockedExchange(&s_kpLast, (LONG)fk);
                if (fk > last) {
                    if (g_emit) vib_collect(VEV_KILLPOINT, fk - last, now, 1);
                    dll_log2("[EMIT] t=%lu type=KILLPOINT +%lu",
                             (unsigned long)now, (unsigned long)(fk - last));
                }
            }
        }
    }
    {
        /* ★v1.8.2 稳定性: rank_dmg **必须**经四跳校验的安全闸门(见 jp_rank_dmg_safe
         * 上方注释) —— 它内部对"玩家 vtable+0xC08"发起无条件虚调用, 玩家对象
         * 半初始化时会跳进 int3(CC) 填充区 = 实机那个 0xC0000005。
         * rank_level(0x01E76B00) 是**纯计算**(只读 [ecx+0xBE8] + 浮点档位比较,
         * 无任何内部调用), 可安全直调; 条件是对象本文 +0xBE8/+0xC0C/+0xC10 可读。 */
        FnGetRankJp fnRank = (FnGetRankJp)JP_FN_RANK_LEVEL;
        int dmg = 0, r;
        if (!mem_ok(obj + 0xBE8, 4) || !mem_ok(obj + 0xC0C, 4) || !mem_ok(obj + 0xC10, 4))
            return;                                  /* 对象本文不可读 → 跳过本次 */
        if (!jp_rank_dmg_safe((int)obj, &dmg)) {
            static DWORD s_skipLogged;
            if (now - s_skipLogged > 5000) {         /* 限频留痕, 便于回归时确认此闸门生效 */
                s_skipLogged = now;
                /* ★v1.9.1: 带上**原因码 + 三跳实测值** —— 上一轮就是因为只打了
                 * "不可信"三个字, 无法判断是哪一跳拦的, 白等了一整轮。 */
                dll_log2("[RANK] skip reason=%lu obj=%08X pl=%08X vt=%08X fn=%08X fnb=%08X n=%lu",
                         (unsigned long)s_skipReason,
                         (unsigned)obj, (unsigned)s_badPl, (unsigned)s_badVt,
                         (unsigned)s_badFn, (unsigned)s_badFnBytes,
                         (unsigned long)s_skipCount);
            }
            return;
        }
        r = fnRank((int)obj, dmg);
        if (r < 0 || r > 8) return;
        lvl = (LONG)r;
    }
    prev = InterlockedCompareExchange(&s_rankLast, 0, 0);
    if (prev == lvl) {
        /* 等级不变也要有可观测性 — 10s hold 心跳 */
        if (now - s_rankLastTick > 10000) {
            s_rankLastTick = now;
            dll_log2("[RANK] lvl=%ld obj=%08X (hold)", (long)lvl, obj);
        }
        return;
    }
    if (InterlockedCompareExchange(&s_rankLast, lvl, prev) != prev) return;
    s_rankLastTick = now;
    /* v1.1.1: RANKING 上线 + 宿主显示适配。
     * 宿主 UI(vibration_page/page.rs:1330) 的模型是"数字越大越好":
     *   rl>=8 → "★ 特殊动作!" / rl>=2 → "等级 N" / else → "暂无评分";
     * 而 DLL/游戏原生 0=SSS(最好) … 8=F, 方向相反 → 原生 0/1(SSS/SS) 落到
     * else 分支显示"失去评分"(震动注入不受影响, 实测仍震)。
     * 适配(反序投影到宿主 2..8): lvl0→8(SSS, 显示为顶级特殊) lvl1→7(SS)
     *   … lvl6→2(D) lvl7/8(E/F)→2。单调、语义对齐, 且只影响宿主 UI 显示
     *   (rank_strength 对 0..8 恒 1.0) → 震动体感零变化。
     * 根治仍需宿主侧改分支(见交接文档 §38.2/方法论 §1.5)。 */
    {
        DWORD disp = (lvl >= 6) ? 2u : (DWORD)(8 - lvl);
        dll_log2("[RANK] lvl=%ld obj=%08X (disp=%lu)", (long)lvl, obj, (unsigned long)disp);
        vib_collect(VEV_RANKING, disp, now, 1);
        dll_log2("[EMIT] t=%lu type=RANKING lvl=%ld disp=%lu",
                 (unsigned long)now, (long)lvl, (unsigned long)disp);
    }
}

/* ---- v0.9m: 移动通道(90US poll_move 同构, 定案) ----
 * 位置对象全局 = 0x042C08A8(US 0x0418A458 同构):
 *   US 场景 tick 0x1E3B8F0: mov ecx,0x0418A458; call 0x1EA3550(lea eax,[ecx+4])
 *   → [eax]=x [eax+4]=y; JP 同构现场 0xAE1350: mov ecx,0x042C08A8;
 *   call 0x117D7B0(8D 41 04 C3) —— getter 与用法逐指令同构。
 * 读 *(0x042C08A8)+4/+8, 沿检测发 VEV_MOVE(40ms 去抖合并, 90US 同参)。 */
#define JP_POS_GLOBAL   0x042F32D0UL  /* v0.9x: 场景 tick 0x1EE2860 三连写 x/y/z(US 0x0418A458 同构) */
#define JP_PLAYER_OBJ   0x043F7050UL   /* 与 probejp.c 同源 */
#define POS_X_OFF 4
#define POS_Y_OFF 8
#define MOVE_STOP_MS 300

static float s_mvx, s_mvy;
static int   s_mvInit;
static DWORD s_mvMoveTick;
static int   s_mvMoving;

static void poll_move_v9m(void)
{
    DWORD now = GetTickCount();
    float x, y, dx, dy, dist;
    /* v1.0.0 定案: 0x042F32D0 是【直接坐标存储】(场景 tick 0x1EE286A 三连写
     * mov ecx,0x042F32D0; call lea-getter; movss [eax] — lea eax,[ecx+4] 直接
     * 落在全局上, 无二次间接)。x=[0x042F32D4] y=[0x042F32D8]。 */
    x = rdf(JP_POS_GLOBAL + POS_X_OFF);
    y = rdf(JP_POS_GLOBAL + POS_Y_OFF);
    if (!s_mvInit) { s_mvx = x; s_mvy = y; s_mvInit = 1; return; }
    dx = x - s_mvx; dy = y - s_mvy;
    s_mvx = x; s_mvy = y;
    if (dx < 0) dx = -dx;
    if (dy < 0) dy = -dy;
    dist = dx + dy;
    if (dist >= 1.0f) {
        s_mvMoveTick = now;
        if (!s_mvMoving) {
            s_mvMoving = 1;
            if (g_jp_diag) dll_log2("[MV-ON] x=%.1f y=%.1f", x, y);
        }
        if (g_emit) vib_collect(VEV_MOVE, 40, now, 0);
    } else if (s_mvMoving && now - s_mvMoveTick > MOVE_STOP_MS) {
        s_mvMoving = 0;
        if (g_jp_diag) dll_log2("[MV-OFF] x=%.1f y=%.1f", x, y);
        if (g_emit) vib_collect(VEV_MOVE, 0, now, 0);
    }
}

/* v1.2.0 性能优化: 旧 [KSCAN] (poll_kscan_jp, pl+0x400..0x7FF 共 256 槽@6ms)
 * 【已删除】—— 它在 v1.0.3 就被 [KSCANW] 取代, 但函数一直没删, 每秒产生
 * 4.2 万次 VirtualQuery(单核 CPU 明显占用 → 用户反馈"上游戏有点卡")。
 * 退役依据: 两轮实测 [KSCAN] 只报 0 条有效技能槽, [KSCANW] 同为 0——
 * 释放技能计数不在玩家对象该区(见 §41.3), 扫描本身无产出。 */

/* v1.0.3: 旧 [SCORE] 邻域扫描(0x042F0990..9B0)删除 —— 它只对 0990 解引用,
 * 从未验证过 099C 的对象字段; 0990 全镜像仅 1 处引用(0x03739433 读+null 门),
 * 是"邻域唯一指针样槽"误判。字段级 dump 已并入 poll_rank_jp 的 [SCORE2]。 */


/* v1.0.3: [GSCAN] 值域扫描删除 —— 两轮只抓到 0x042F320C 等四槽的 0↔1 节拍
 * 抖动(非等级字段), 且"值∈0..8 且±1变化"无对象语义背书, 属方法论跑偏的
 * 盲扫(90CN 黄金标准 = 找游戏自身读路径, 已由 [SCORE2]+[RANK] 取代)。 */

/* ---- v0.9z: 0x042F32D0 对象邻域 dump(移动判据) ---- */
static DWORD s_posScanLast = 0;
static void poll_posdump(void)
{
    static DWORD last[10];
    static int init = 0;
    DWORD now = GetTickCount();
    if (!g_jp_diag) return;   /* ★v1.9.0: 纯标定(裸 dump 坐标), 发布版不跑 */
    if (s_posScanLast && now - s_posScanLast < 5000) return;   /* v1.2.0: 2s→5s(纯诊断) */
    s_posScanLast = now;
    {
        /* v1.0.0: 直接 dump 坐标存储 0x042F32D4/8(无间接) */
        float x = rdf(0x042F32D4u), y = rdf(0x042F32D8u);
        if (!init || x != *(float*)&last[1] || y != *(float*)&last[2]) {
            dll_log2("[PDUMP] x=%.1f y=%.1f (raw %08X %08X)",
                     x, y, *(DWORD*)&x, *(DWORD*)&y);
            last[1] = *(DWORD*)&x; last[2] = *(DWORD*)&y;
        }
        init = 1;
    }
}


/* ---- v1.0.5: 受击双源 HP 偏移审计修正(交接文档 §32.2) ----
 * 审计: 旧偏移 pl+0x10B4 零静态依据 —— 全镜像 47 处引用 0 处在玩家全局上下文,
 * [HPHIT] 全历史 0 条。+0xCD8 = 单位模型实证(§3.2, vtable+0x3F8=curHP getter
 * 语义, 全镜像 213 处引用)。改读 +0xCD8, 同时记录 +0x10B4 作对照。
 * 本轮只记不发(先模拟后emit): [HPHIT] 与实际掉血时序吻合后, 下版再接
 * FONT 0x02 补发(届时与归属矩阵去重)。 */
static DWORD s_hpLast, s_hp2Last, s_hpTick;
static int   s_hpInit = 0;
static void poll_player_hp(void)
{
    DWORD pl = rd(JP_PLAYER_OBJ);
    DWORD now, hp, hp2;
    if (!pl || pl < 0x00010000u || pl == 0xFFFFFFFFu) { s_hpInit = 0; return; }
    hp  = rd(pl + 0xCD8);   /* 单位当前 HP lo(§3.2 实证) */
    hp2 = rd(pl + 0x10B4);  /* 旧偏移(对照诊断, 一轮后定去留) */
    if (!s_hpInit) { s_hpLast = hp; s_hp2Last = hp2; s_hpInit = 1; return; }
    if (hp < s_hpLast || hp2 < s_hp2Last) {
        now = GetTickCount();
        if (now - s_hpTick > 300) {
            s_hpTick = now;
            /* ★v1.9.0: 本通道**零发射**(log-only, 注释见上), 发布版整条静音 */
            if (g_jp_diag)
                dll_log2("[HPHIT] cd8 %08X->%08X  b4 %08X->%08X (log-only)",
                         (unsigned long)s_hpLast, (unsigned long)hp,
                         (unsigned long)s_hp2Last, (unsigned long)hp2);
        }
    }
    s_hpLast = hp; s_hp2Last = hp2;
}


/* ---- v1.0.3: 释放技能计数宽域扫描 [KSCANW] ----
 * 90US 源: n2500[5747](+0x59CC) = 释放技能计数(用户实测), 写点 US 0x1D1F15D
 * inc dword ptr [esi+59CCh](击杀处理函数 sub_1D1E9F0 内, 90CN ida_ondie)。
 * JP 静态迁移已证死路: 0x59CC 位移全代码区 0 命中; US 函数前缀(40 insn)与
 * 增量点前 48B 窗口掩码匹配均 0 命中(玩家类布局已变: HP 在 +0x10B4)。
 * 旧 [KSCAN] 只扫 pl+0x400..0x7FF —— US 计数在 +0x59CC(22KB) 量级,
 * 范围性漏扫才是两轮无果的根因。扫 pl+0x4000..0x6FFF(768 dword, 250ms):
 * 增量1..15 且值<0x10000 打点(每槽限5)。实测 A/B: 只平A段 vs 只技能段,
 * 只在技能段涨的槽 = 释放技能计数候选(90CN memtest 标记法同思路)。 */
#define KW_BASE 0x4000
#define KW_N    768
#define KW_PERIOD_MS 1000   /* v1.2.0: 250→1000ms(实测 0 产出, 仅保留定位能力; 降 CPU) */
static DWORD s_kwLast[KW_N];
static int   s_kwInit;
static int   s_kwCnt[KW_N];
static DWORD s_kwTick;
/* v1.2.0: 扫描开关 —— KSCANW 两轮实测 0 产出(释放技能计数不在该区), 默认关闭;
 * 需要时置 1 重新启用(定位残留缺口用)。关闭时函数秒退, 零开销。 */
#define KW_ENABLE 0

static void poll_kscanw_jp(void)
{
    DWORD pl;
    DWORD now;
    int k;
#if !KW_ENABLE
    return;   /* v1.2.0: 默认关闭(768 槽/轮内存扫描, 实测 0 产出) */
#endif
    pl = rd(JP_PLAYER_OBJ);
    now = GetTickCount();
    if (!pl || pl < 0x00010000u || pl == 0xFFFFFFFFu) { s_kwInit = 0; return; }
    /* v1.0.6: pl 所在内存区诊断(每个 pl 值记一次) — KSCANW 全程 0 条的候选
     * 解释: 玩家对象根本没延伸到 +0x4000(窗口落在相邻堆对象上)。 */
    {
        static DWORD s_plSeen;
        if (pl != s_plSeen) {
            MEMORY_BASIC_INFORMATION mbi;
            s_plSeen = pl;
            if (VirtualQuery((LPCVOID)pl, &mbi, sizeof(mbi))) {
                dll_log2("[KSCANW] pl=%08X region=%08X size=%08X state=%08X",
                         pl, (DWORD)(DWORD_PTR)mbi.BaseAddress,
                         (DWORD)mbi.RegionSize, mbi.State);
            }
        }
    }
    if (s_kwTick && now - s_kwTick < KW_PERIOD_MS) return;
    s_kwTick = now;
    if (!s_kwInit) {
        for (k = 0; k < KW_N; k++) { s_kwLast[k] = rd(pl + KW_BASE + k * 4); s_kwCnt[k] = 0; }
        s_kwInit = 1;
        return;
    }
    for (k = 0; k < KW_N; k++) {
        DWORD a = pl + KW_BASE + k * 4;
        DWORD v = rd(a);
        if (v != s_kwLast[k]) {
            DWORD delta = v - s_kwLast[k];
            s_kwLast[k] = v;
            if (delta > 0 && delta < 16 && v < 0x10000 && s_kwCnt[k] < 5) {
                s_kwCnt[k]++;
                dll_log2("[KSCANW] pl+%04X %lu -> %lu (+%lu) #%d",
                         KW_BASE + k * 4, (unsigned long)(v - delta),
                         (unsigned long)v, (unsigned long)delta, s_kwCnt[k]);
            }
        }
    }
}

/* ---- v1.1.4: 槽评分通道(90US poll_armor_aerial 同构) ----
 * 补齐宿主两个"有滑块但未接"的通道:
 *   凌空追击(18)   ← 槽10+槽14 评分增量
 *   命中第一击(19) ← 槽4+槽5 评分增量(US 原"破甲"槽, 宿主注释实测语义=命中第一击)
 * 事实链(2026-10-15 反汇编定案):
 *  - JP 槽评分函数 = 0x01E78380(this=评分对象, a1=槽位[0..16], a2=场景槽号[0..7]);
 *    序言 `mov edx,[ebp+8]; cmp edx,-1` + `imul eax,eax,0x124`(槽表步长与 US 同值);
 *  - 16 个调用点槽号实测: 槽4×3 / 槽5×3 / 槽6×6 / 槽10×3 (+动态槽来自场景槽号查找器);
 *  - 场景槽号来源 = 0x01FED610(遍历 8 槽 `cmp [ecx],edx` 返 0..7/-1,
 *    与 US "n2500 vtable+3028 取场景槽号" 完全同构);
 *  - 90US 同款见 hooks.c::poll_armor_aerial ——⚠ slot 参必须传整数位模式,
 *    传真实 float 会触发游戏内断言崩溃(90US 注释原文)。
 * 取数模式: 读 (槽4+槽5) 与 (槽10+槽14) 值, 正增量即触发。 */
#define JP_FN_SLOT 0x01E78380UL
typedef float (__attribute__((thiscall)) *FnGetSlotJp)(int thisptr, float slot_bits, unsigned idx);
static float slot_bits_jp(int n) { union { int i; float f; } u; u.i = n; return u.f; }

static volatile LONG  s_armorLast = -1;
static volatile LONG  s_aerialLast = -1;
static DWORD s_slotTick;

static void poll_slots_jp(DWORD obj, DWORD now)
{
    FnGetSlotJp fnSlot;
    LONG armor, aerial;
    if (s_slotTick && now - s_slotTick < 100) return;   /* 100ms 节流 */
    s_slotTick = now;
    if (!obj || obj < 0x00010000u || !mem_ok(obj + 0xC0C, 4)) return;
    /* ★v1.8.2 参数门禁: 0x01E78380 内部对 `idx >= 8` 或 `slot_bits >= 0x11`
     * 会执行 `call 0x32EE0A1` —— 那是 CRT 非法参数处理器(压 0xC0000417 =
     * STATUS_INVALID_CRUNTIME_PARAMETER 后调导入函数), **直接终止进程**,
     * 不是可恢复异常。当前用的 bits 4/5/10/14 与 idx 0 本来都在范围内;
     * 这里把门禁显式化, 防止将来改槽号时"改一个数字就把进程秒杀"。 */
    {
        /* 注意: **必须是 `static unsigned`(非 const)** —— 写成 `static const` 或普通 `static` 时
         * 编译器会把整个循环常量折叠并删掉分支(实测: 产物里连日志串都没有),
         * 门禁就成了摆设。非 const 放在 .data ⇒ 是真运行期检查。 */
        static volatile unsigned s_slotBits[4] = { 4u, 5u, 10u, 14u };
        int k;
        for (k = 0; k < 4; k++) {
            if (s_slotBits[k] >= 0x11u) {
                dll_log2("[SLOT] 槽位 %u 越界(须 <0x11), 跳过槽评分", s_slotBits[k]);
                return;
            }
        }
    }
    fnSlot = (FnGetSlotJp)JP_FN_SLOT;
    armor  = (LONG)(fnSlot((int)obj, slot_bits_jp(4), 0)
                  + fnSlot((int)obj, slot_bits_jp(5), 0));
    aerial = (LONG)(fnSlot((int)obj, slot_bits_jp(10), 0)
                  + fnSlot((int)obj, slot_bits_jp(14), 0));
    {
        LONG prev = InterlockedCompareExchange(&s_armorLast, 0, 0);
        if (prev < 0) InterlockedExchange(&s_armorLast, armor);
        else if (armor > prev) {
            InterlockedExchange(&s_armorLast, armor);
            vib_collect(VEV_ARMOR_BREAK, (DWORD)(armor - prev), now, 1);
            dll_log2("[EMIT] t=%lu type=HIT1(命中第一击) +%ld", (unsigned long)now, armor - prev);
        } else if (armor != prev) InterlockedExchange(&s_armorLast, armor);
    }
    {
        LONG prev = InterlockedCompareExchange(&s_aerialLast, 0, 0);
        if (prev < 0) InterlockedExchange(&s_aerialLast, aerial);
        else if (aerial > prev) {
            InterlockedExchange(&s_aerialLast, aerial);
            /* ★v1.2.2 留档不采用(用户指令): 槽10+14 的"凌空追击"实测在**每次释放
             * 技能**时都产生增量(与"释放技能"同频) —— 归因错误或该槽语义不是凌空。
             * 且"镜头震动"已按 90US 走 CRIT_SHAKE, 本通道无独立价值 → 停发。
             * 代码与槽号证据保留(见 §45), 需要时去掉下面注释即可恢复。
             * ★v1.9.0: 现在是"零发射 + 每 100ms 一条日志"的纯噪声 → 挂 diag。 */
            if (g_jp_diag)
                dll_log2("[AERIAL] t=%lu +%ld (disabled, 留档)", (unsigned long)now, aerial - prev);
            /* vib_collect(VEV_AERIAL, (DWORD)(aerial - prev), now, 1); */
        } else if (aerial != prev) InterlockedExchange(&s_aerialLast, aerial);
    }
}

void jp_poll(void)
{
    poll_rank_jp();
    poll_move_v9m();
    /* poll_kscan_jp 已删除(v1.2.0 性能: 退役死代码, 见函数上方注释) */
    poll_kscanw_jp();
    poll_posdump();
    poll_player_hp();
    poll_slots_jp(rd(JP_SCORE_OBJ), GetTickCount());  /* v1.1.4: 槽评分(凌空/命中第一击) */
    vib_flush_font();   /* v1.0.7: FONT 聚合冲刷(6ms, count=真实累计, 手感对齐 90US) */
}

