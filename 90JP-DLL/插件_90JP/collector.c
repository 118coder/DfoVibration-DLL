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
extern int anchors_is_code(DWORD addr);

/* 总开关: 标定完成前不发事件(只打日志), 避免用错地址乱震 */
static int g_emit = 0;
void collector_set_emit(int on) { g_emit = on; }
int  collector_emit_enabled(void) { return g_emit; }

void probe_tick(DWORD now);
#define PROBE_PERIOD_MS 1200
static DWORD s_lastProbe;

/* ---------------- 内存读 ---------------- */
static int mem_ok(DWORD a, DWORD sz)
{
    MEMORY_BASIC_INFORMATION mbi;
    if (VirtualQuery((LPCVOID)a, &mbi, sizeof(mbi)) == 0) return 0;
    if (mbi.State != MEM_COMMIT) return 0;
    if (mbi.Protect & (PAGE_NOACCESS | PAGE_GUARD)) return 0;
    return 1;
}
static DWORD rd(DWORD a) { return mem_ok(a, 4) ? *(volatile DWORD *)a : 0; }
static float rdf(DWORD a) { return mem_ok(a, 4) ? *(volatile float *)a : 0.0f; }

/* ---------------- ① 轮询采集 ---------------- */

/* 移动: 位置对象 +4=X(float) +8=Y(float) */
#define POS_X_OFF 4
#define POS_Y_OFF 8
#define MOVE_STOP_MS 300

static float s_mx, s_my;
static DWORD s_moveTick, s_moveDirty;
static int s_moveInit;

static void poll_move(DWORD now)
{
    if (!(g_anchors.valid_mask & AV_POS)) return;
    float x = rdf(g_anchors.pos_obj + POS_X_OFF);
    float y = rdf(g_anchors.pos_obj + POS_Y_OFF);
    if (!s_moveInit) { s_mx = x; s_my = y; s_moveInit = 1; return; }
    float dx = x - s_mx, dy = y - s_my;
    s_mx = x; s_my = y;
    float dist = (dx < 0 ? -dx : dx) + (dy < 0 ? -dy : dy);
    if (dist >= 1.0f) {
        s_moveTick = now; s_moveDirty = 1;
        if (g_emit) vib_collect(VEV_MOVE, 40, now, 0);
    } else if (s_moveDirty && now - s_moveTick > MOVE_STOP_MS) {
        s_moveDirty = 0;
        if (g_emit) vib_collect(VEV_MOVE, 0, now, 0);
    }
}

/* 命中: 飘字容器 全局 -> +8 容器 -> +4 链表头节点 */
static DWORD s_lastNode, s_lastC, s_lastHit;
static BYTE  s_lastSnap[16];
static int   s_firstSeen;

static void poll_font_container(DWORD now)
{
    if (!(g_anchors.valid_mask & AV_FONT_GLOBAL)) return;
    DWORD mgr = rd(g_anchors.damage_font);
    if (!mgr) return;
    DWORD cont = rd(mgr + 8);
    if (!cont) return;
    DWORD node = rd(cont + 4);
    if (!node || node == cont) return;
    BYTE snap[16];
    if (!mem_ok(node, 16)) return;
    memcpy(snap, (void *)node, 16);
    int changed = memcmp(snap, s_lastSnap, 16) != 0;
    if (node != s_lastNode || cont != s_lastC || changed) {
        if (s_firstSeen && (!s_lastHit || now - s_lastHit > 80)) {
            dll_log2("[HIT] node=0x%08X d0=%08X d1=%08X", node,
                     *(DWORD *)snap, *(DWORD *)(snap + 4));
            if (g_emit) {
                vib_collect(VEV_ATTACK, 100, now, 0);
                vib_collect(VEV_DAMAGE, 3000, now, 0);
            }
        }
        s_firstSeen = 1; s_lastHit = now; s_lastNode = node; s_lastC = cont;
        memcpy(s_lastSnap, snap, 16);
    }
}

/* 评分等级: 直调游戏函数 (危险: 地址未验证时不调) */
static volatile LONG s_rankLast = -1;
static void poll_rank(DWORD now)
{
    if (!(g_anchors.valid_mask & AV_SCORE) || !g_anchors.fn_rank_dmg ||
        !g_anchors.fn_rank_level || !anchors_is_code(g_anchors.fn_rank_dmg))
        return;
    DWORD obj = rd(g_anchors.score_ptr);
    if (!obj) return;
    if (!g_emit) return;   /* 标定前绝不调用游戏函数(地址未证实时会崩) */
    {
        typedef int (__attribute__((thiscall)) *FnDmg)(int);
        typedef int (__attribute__((thiscall)) *FnRank)(int, int);
        int dmg = ((FnDmg)g_anchors.fn_rank_dmg)((int)obj);
        LONG lvl = ((FnRank)g_anchors.fn_rank_level)((int)obj, dmg);
        if (lvl > 8) return;
        if (lvl == s_rankLast) return;
        s_rankLast = lvl;
        vib_collect(VEV_RANKING, (DWORD)lvl, now, 1);
        dll_log2("[RANK] level=%ld", lvl);
    }
}

/* 怪物死亡计数: n2500 + 0x59CC (90US 语义: 技能释放计数, 非纯击杀) */
static DWORD s_killLast;
static void poll_kill(DWORD now)
{
    if (!(g_anchors.valid_mask & AV_N2500)) return;
    DWORD player = rd(g_anchors.n2500_ptr);
    if (!player) { s_killLast = 0; return; }
    DWORD cnt = rd(player + 0x59CC);
    if (cnt >= 0x7FFFFFFFu) return;
    DWORD last = s_killLast; s_killLast = cnt;
    if (cnt > last && cnt > 0) {
        dll_log2("[KILL] +%lu (total=%lu)", cnt - last, cnt);
        if (g_emit) vib_collect(VEV_KILL, cnt - last, now, 1);
    }
}

/* 相机震屏: 相机对象 +1952 强度(float) */
static float s_camLast;
static void poll_cam(DWORD now)
{
    if (!(g_anchors.valid_mask & AV_CAM)) return;
    DWORD cam = rd(g_anchors.cam_obj);
    if (!cam) { s_camLast = 0; return; }
    float s = rdf(cam + 1952);
    if (s > 0.01f && (s_camLast <= 0.01f || s != s_camLast)) {
        dll_log2("[CAM_SHAKE] s=%.3f", s);
        if (g_emit) vib_collect(VEV_SKILL_HIT, (DWORD)(s * 100.0f), now, 200);
    }
    s_camLast = s;
}

void jp_poll(void);

void collector_poll(void)
{
    DWORD now = GetTickCount();
    if (now - s_lastProbe >= PROBE_PERIOD_MS) { s_lastProbe = now; probe_tick(now); }
    jp_poll();          /* 90JP 专属候选轮询([F]/[S]/[C]/[X]) */
    poll_move(now);
    poll_font_container(now);
    poll_rank(now);
    poll_kill(now);
    poll_cam(now);
}

/* ---------------- ② 探针快照 (标定用) ---------------- */
/* 一个探针 tick: 打出所有"地址候选"的当前值, 用户按标记文件/操作时序对照 */

/* 候选全局槽: 90US 值, 观察哪个槽的值"像对象/在变化" */
static void probe_globals(void)
{
    static const DWORD cands[] = {
        US_N2500_PTR, US_SCORE_PTR, US_UI_MGR_PTR, US_DAMAGE_FONT,
        US_POS_OBJ, US_CAM_OBJ, US_DECODE_TBL, US_AI_MANAGER,
    };
    int i;
    for (i = 0; i < (int)(sizeof(cands) / sizeof(cands[0])); i++) {
        DWORD a = cands[i];
        dll_log2("[PROBE] glob 0x%08X = 0x%08X", a, rd(a));
    }
}

/* 位置对象: 扫描 0x0418A000-0x0418B000 找"两个相邻 float 像坐标"的槽 */
static void probe_pos_scan(void)
{
    DWORD base = 0x0418A000u, end = 0x0418B000u, a;
    int found = 0;
    for (a = base; a + 12 < end && found < 6; a += 4) {
        float x = rdf(a), y = rdf(a + 4);
        if (x > -100000.0f && x < 100000.0f && y > -100000.0f && y < 100000.0f &&
            (x != 0.0f || y != 0.0f) && mem_ok(a, 12)) {
            /* 只报"非整数且量级像像素"的 */
            if ((x != (float)(int)x) || (y != (float)(int)y)) {
                dll_log2("[SCAN] pos? 0x%08X raw=%08X %08X", a, rd(a), rd(a+4));
                found++;
            }
        }
    }
}

void probe_tick(DWORD now)
{
    (void)now;
    probe_globals();
    /* 位置扫描只在城镇/副本跑动时才有意义; 前 3 次各扫一次 */
    {
        static int n = 0;
        if (n < 3) { probe_pos_scan(); n++; }
    }
    anchors_dump();
}

/* ============================================================
 * 90JP 专属轮询 (2026-10-06 静态定案候选)
 * ============================================================
 * [F]  0x042F2BF4      全局 vector 对象(+4=数据,+8=计数) —— 计数上升=新条目
 *                      (clear@0x2E2D660 / push_back@0x167AE80, 17837 refs)
 * [S]  0x042F28xx      管理器单例簇 —— 看进图后是否变非 0
 * [C]  0x042F2E48..5C  字体簇(在字体函数里被密集引用)
 * [X]  0x04485D6C      热槽(11604 refs)
 * ============================================================ */
#define JP_VEC        0x042F2BF4UL
#define JP_SINGLES    { 0x042F28C4UL, 0x042F28E4UL, 0x042F28E8UL, 0x042F28ECUL, \
                        0x042F28F0UL, 0x042F28F8UL, 0x042F28FCUL }
#define JP_FONT_CL    { 0x042F2E48UL, 0x042F2E4CUL, 0x042F2E50UL, 0x042F2E54UL, \
                        0x042F2E58UL, 0x042F2E5CUL }
#define JP_XSLOT      0x04485D6CUL

/* [F] 容器计数: 上升沿 = 新飘字/新条目 → 候选命中源 */
static DWORD s_vecLast = 0;
static void jp_poll_vec(void)
{
    DWORD cnt = rd(JP_VEC + 8);
    if (cnt > s_vecLast && s_vecLast != 0xFFFFFFFFu) {
        dll_log2("[F] vec count %lu -> %lu (+%lu) @0x%08X",
                 (unsigned long)s_vecLast, (unsigned long)cnt,
                 (unsigned long)(cnt - s_vecLast), JP_VEC + 8);
        if (g_emit) vib_collect(VEV_ATTACK, 100, GetTickCount(), 0);
    }
    s_vecLast = cnt;
}

/* [S]/[C]/[X] 状态快照: 5 秒一次, 看进图/战斗时哪些槽活过来 */
static void jp_poll_statics(void)
{
    static DWORD s_last = 0;
    DWORD now = GetTickCount();
    if (s_last && now - s_last < 5000) return;
    s_last = now;
    {
        static const DWORD sing[] = JP_SINGLES;
        static const DWORD fcl[] = JP_FONT_CL;
        int i;
        for (i = 0; i < (int)(sizeof(sing) / sizeof(sing[0])); i++)
            dll_log2("[S] 0x%08X = 0x%08X", sing[i], rd(sing[i]));
        for (i = 0; i < (int)(sizeof(fcl) / sizeof(fcl[0])); i++)
            dll_log2("[C] 0x%08X = 0x%08X", fcl[i], rd(fcl[i]));
        dll_log2("[X] 0x%08X = 0x%08X   [F] cnt=0x%08X", JP_XSLOT, rd(JP_XSLOT), rd(JP_VEC + 8));
        /* 热全局(频次图前列) —— 玩家对象候选 */
        dll_log2("[H] 0x04236B58=0x%08X 0x043F7050=0x%08X 0x04485D6C=0x%08X 0x04486020=0x%08X",
                 rd(0x04236B58), rd(0x043F7050), rd(0x04485D6C), rd(0x04486020));
    }
}

static void jp_poll_objscan(void);

void jp_poll(void)
{
    jp_poll_vec();
    jp_poll_statics();
    jp_poll_objscan();
}

/* ============================================================
 * [POS]/[HP] 单例对象扫描 —— 一次性定位 玩家对象+坐标+HP
 * 7 个单例(v0.5 实测全部变有效指针)逐个扫描:
 *   - float 对(相邻槽均像素量级)且两次采样间【变化】→ 坐标候选
 *   - int 对且【变化】→ HP/MaxHP 候选
 * 移动/受击时只有少数槽平滑变化 → 一次实机即可定案(40JP [pos] 方法论)
 * ============================================================ */
static DWORD s_singPtrs[7];
static float s_fLast[7][64];
static DWORD s_iLast[7][64];
static int   s_scanInit = 0;

static void jp_poll_objscan(void)
{
    static DWORD s_last = 0;
    DWORD now = GetTickCount();
    static const DWORD singAddrs[] = JP_SINGLES;
    int s, k;
    if (s_last && now - s_last < 500) return;      /* 500ms 一扫 */
    s_last = now;

    for (s = 0; s < 7; s++)
        s_singPtrs[s] = rd(singAddrs[s]);
    if (!s_scanInit) { s_scanInit = 1; return; }   /* 首轮只记基准 */

    for (s = 0; s < 7; s++) {
        DWORD obj = s_singPtrs[s];
        if (!obj) continue;
        for (k = 0; k < 64; k++) {                 /* float 对: obj+0x00~0xFF */
            DWORD a = obj + k * 4;
            float v = rdf(a);
            float last = s_fLast[s][k];
            s_fLast[s][k] = v;
            if (v != last && v > 0.0f && v < 2000.0f &&
                last > 0.0f && last < 2000.0f) {
                float nb = rdf(a + 4);
                if (nb > 0.0f && nb < 2000.0f)
                    dll_log2("[POS] sing[%d]=0x%08X off=0x%02X %.1f->%.1f (n=%.1f)",
                             s, obj, k * 4, last, v, nb);
            }
        }
        for (k = 16; k < 48; k++) {                /* int 对: obj+0x400~0x4C0 */
            DWORD a = obj + 0x400 + k * 4;
            DWORD v = rd(a);
            DWORD last = s_iLast[s][k];
            s_iLast[s][k] = v;
            if (v != last && v > 0 && v < 1000000 &&
                last > 0 && last < 1000000) {
                DWORD nxt = rd(a + 4);
                dll_log2("[HP?] sing[%d]=0x%08X off=0x%03X %lu->%lu (n=%lu)",
                         s, obj, 0x400 + k * 4,
                         (unsigned long)last, (unsigned long)v, (unsigned long)nxt);
            }
        }
    }
}
