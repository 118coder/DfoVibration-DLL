/* ============================================================
 * v0.9i TextOutW IAT hook + 文本分类器 (textout.c)
 * ============================================================
 * 来源: 90US DLL 源码的成熟方案(dfovib.c MyTextOutW + hooks.c classify_font)。
 * 版本无关性: IAT 槽随版本变(90US=0x0571C474, 90JP=0x0376104C), 手法通用:
 *   hook 游戏导入的 gdi32!TextOutW → 拿到所有渲染中的 Unicode 文本
 *   → 分类器(评级/暴击/破招/背击/连击/最终击杀) → 命中即记录
 * 本版只记录[TX]日志(emit=0 全静音), 标定分类关键词后再接线。
 * ============================================================ */
#include <windows.h>
#include "probejp.h"
#include "memprims.h"

extern void dll_log2(const char *fmt, ...);

/* 90JP ARAD.exe 的 gdi32!TextOutW IAT 槽(从导入表实读, 见 work 输出) */
#define JP_TEXTOUTW_IAT   0x0376104CUL

typedef BOOL (WINAPI *FnTextOutW)(HDC, int, int, LPCWSTR, int);
static FnTextOutW g_origTextOutW = NULL;
static volatile LONG g_txCount = 0;
static volatile LONG g_txLogged = 0;
static volatile LONG g_txLogged2 = 0;   /* ★v1.6.0: 未命中文本([TXU])限流计数器 */

/* wide → ascii 投影(非 ASCII 用 ?), 供日志 */
static void tx_ascii(const wchar_t *w, char *out, int cap)
{
    int i = 0;
    if (!w) { out[0] = 0; return; }
    while (i < cap - 1 && w[i]) {
        out[i] = (w[i] >= 0x20 && w[i] < 0x7f) ? (char)w[i] : '?';
        i++;
    }
    out[i] = 0;
}

/* ============================================================
 * ★v1.6.0 — JP 逐字符 TextOutW 的【累积分类 + 接线】
 * ------------------------------------------------------------
 * 实测(2026-10-16): JP 侧 TextOutW 被**逐字符**调用(n 恒=1, x/y 恒=0),
 *   而 90US 的分类器假设"一次调用拿到完整字符串" ⇒ 在 JP 上任何关键词都
 *   匹配不到。旁证: 遗留 [TX] 日志里 tag 全是未初始化垃圾 —— 因为
 *   tx_classify 的 OTHER 分支**漏写 tag**(只写了注释)。
 *
 * 而 90US 从这条通道发 4 个通道:
 *   RATING(8) / COMBO(9) / BREAK(15 破招) / BACK(16 背击)
 * 宿主侧: COMBO 计入 combo_hits(连击增强/密度都吃它); 破招/背击 **各有独立
 *   滑块**(rank idx3/idx4) —— 这三条在 JP 上此前**完全静默**。
 *
 * 本版: 80ms 窗口内连续到达的字符拼成完整文本再分类; **仅命中关键词才发射**
 *   (不做泛化匹配) ⇒ 不会误震。强度照 90US 表。
 * 标定用: [TXS] 打命中的通道与文本; [TXU] 打未命中文本的 UTF-16 码元(十六进制),
 *   供后续补日文关键词(JP 客户端文本是日文, 90US 关键词表只有中英)。
 * ============================================================ */
#define TX_ACC_MAX 48
#define TX_ACC_GAP 80

static wchar_t s_acc[TX_ACC_MAX + 1];
static int     s_accN;
static DWORD   s_accTick;
static volatile LONG s_accIn;

extern int  collector_emit_enabled(void);
extern void vib_collect(int type, DWORD strength, DWORD tick, DWORD count);

/* 关键词 → (VEV, 强度)。顺序即优先级; 只做子串命中, 命中即发射。
 * CJK 一律用 \uXXXX 转义书写 —— 规避源文件编码歧义(本文件历史上混过编码)。 */
typedef struct { const wchar_t *kw; int vev; DWORD str; const char *tag; } TxRule;
static const TxRule TX_RULES[] = {
    /* 破招 (90US: COUNTER/BREAK → VEV_BREAK, str 80) */
    { L"COUNTER",        15, 80, "BREAK/COUNTER" },
    { L"\u7834\u62db",   15, 80, "BREAK/破招" },
    { L"\u30ab\u30a6\u30f3\u30bf\u30fc", 15, 80, "BREAK/カウンター" },
    /* 背击 (90US: BACK/REAR → VEV_BACK, str 40) */
    { L"REAR",           16, 40, "BACK/REAR" },
    { L"\u80cc\u51fb",   16, 40, "BACK/背击" },
    { L"\u30d0\u30c3\u30af", 16, 40, "BACK/バック" },
    /* 连击 (90US: COMBO → VEV_COMBO, str 10; 宿主 combo_hits += 10) */
    { L"COMBO",          9, 10, "COMBO" },
    { L"\u8fde\u51fb",   9, 10, "COMBO/连击" },
    { L"\u30b3\u30f3\u30dc", 9, 10, "COMBO/コンボ" },
    /* 评级族 (90US 强度表; 宿主无分支, 只补全事件流) */
    { L"SSS",            8, 100, "RATING/SSS" },
    { L"EXCELLENT",      8, 100, "RATING/EXCELLENT" },
    { L"GREAT",          8,  80, "RATING/GREAT" },
    { L"PERFECT",        8,  70, "RATING/PERFECT" },
    { L"CRITICAL",       8,  80, "RATING/CRITICAL" },
    { L"\u66b4\u51fb",   8,  80, "RATING/暴击" },
    { L"\u30af\u30ea\u30c6\u30a3\u30ab\u30eb", 8, 80, "RATING/クリティカル" },
    { L"FINAL",          8,  40, "RATING/FINAL" },
    { L"\u6700\u7ec8",   8,  40, "RATING/最终" },
    { L"\u30d5\u30a3\u30cb\u30c3\u30b7\u30e5", 8, 40, "RATING/フィニッシュ" },
    { L"GUARD",          8,  50, "RATING/GUARD" },
    { L"AERIAL",         8,  20, "RATING/AERIAL" },
    { L"\u51cc\u7a7a",   8,  20, "RATING/凌空" },
    { L"\u30a8\u30a2\u30ea\u30a2\u30eb", 8, 20, "RATING/エアリアル" },
    { L"\u8a55\u4fa1",   8,  60, "RATING/評価" },
};

static void tx_scopy(char *dst, const char *src, int cap);
static const wchar_t *tx_wcsstr(const wchar_t *h, const wchar_t *n);

static const TxRule *tx_match(const wchar_t *t)
{
    unsigned i;
    if (!t || !t[0]) return 0;
    for (i = 0; i < sizeof(TX_RULES) / sizeof(TX_RULES[0]); i++)
        if (tx_wcsstr(t, TX_RULES[i].kw)) return &TX_RULES[i];
    return 0;
}

/* 未命中文本按 UTF-16 码元打十六进制 —— 供人工补关键词(日文不是 ASCII,
 * tx_ascii 会全变 '?' 看不出内容) */
static void tx_dump_units(const wchar_t *t, int n)
{
    static const char *H = "0123456789ABCDEF";
    char buf[192];
    int i, o = 0;
    for (i = 0; i < n && i < 16 && o < 150; i++) {
        unsigned u = (unsigned)t[i] & 0xFFFFu;
        buf[o++] = H[(u >> 12) & 0xF];
        buf[o++] = H[(u >> 8) & 0xF];
        buf[o++] = H[(u >> 4) & 0xF];
        buf[o++] = H[u & 0xF];
        if (o < 190) buf[o++] = ' ';
    }
    buf[o] = 0;
    dll_log2("[TXU] n=%d %s", n, buf);
}

static void tx_acc_flush(void)
{
    const TxRule *r;
    if (s_accN <= 0) { s_accN = 0; return; }
    s_acc[s_accN] = 0;
    r = tx_match(s_acc);
    if (r) {
        if (collector_emit_enabled())
            vib_collect(r->vev, r->str, GetTickCount(), 0);   /* 90US: count=0 */
        if (InterlockedIncrement(&g_txLogged) <= 800) {
            char ascii[192];
            tx_ascii(s_acc, ascii, sizeof(ascii));
            dll_log2("[TXS] vev=%d str=%lu %s \"%s\"",
                     r->vev, (unsigned long)r->str, r->tag, ascii);
        }
    } else if (s_accN > 1 && InterlockedIncrement(&g_txLogged2) <= 400) {
        tx_dump_units(s_acc, s_accN);      /* 标定用: 看看 JP 的真实文本 */
    }
    s_accN = 0;
}

static void tx_scopy(char *dst, const char *src, int cap)
{
    int i = 0;
    while (i < cap - 1 && src[i]) { dst[i] = src[i]; i++; }
    dst[i] = 0;
}
static const wchar_t *tx_wcsstr(const wchar_t *h, const wchar_t *n)
{
    if (!*n) return h;
    for (; *h; h++) {
        const wchar_t *a = h, *b = n;
        while (*a && *b && *a == *b) { a++; b++; }
        if (!*b) return h;
    }
    return 0;
}

/* ★v1.8.2: 读宽字符串前先确认**整段**可读 —— 旧代码直接 `s[i]`, 若 s 不是合法
 * 宽串(错参数调用/已被释放)就会读野地址崩溃。逐页校验, 最多 4 页。 */
static int tx_range_ok(const void *p, unsigned n)
{
    DWORD a = (DWORD)p, end;
    int guard = 0;
    if (!a || !n || n > 4096u) return 0;
    end = a + n;
    while (a < end && guard++ < 4) {
        MEMORY_BASIC_INFORMATION mbi;
        if (VirtualQuery((LPCVOID)a, &mbi, sizeof(mbi)) == 0) return 0;
        if (mbi.State != MEM_COMMIT) return 0;
        if (mbi.Protect & (PAGE_NOACCESS | PAGE_GUARD)) return 0;
        a = (DWORD)mbi.BaseAddress + (DWORD)mbi.RegionSize;
    }
    return a >= end;
}

static BOOL WINAPI MyTextOutW(HDC hdc, int x, int y, LPCWSTR s, int c)
{
    if (s && c > 0 && c < 96 && g_origTextOutW) {
        DWORD now = GetTickCount();
        (void)x; (void)y;
        InterlockedIncrement(&g_txCount);
        if (tx_range_ok(s, (unsigned)c * 2u)) {      /* ★先验段可读, 再采字符 */
            if (InterlockedCompareExchange(&s_accIn, 1, 0) == 0) {
                int i;
                if (s_accN > 0 && now - s_accTick > TX_ACC_GAP) tx_acc_flush();
                for (i = 0; i < c && s_accN < TX_ACC_MAX; i++) s_acc[s_accN++] = s[i];
                s_acc[s_accN] = 0;
                s_accTick = now;
                InterlockedExchange(&s_accIn, 0);
            }
        }
    }
    return g_origTextOutW(hdc, x, y, s, c);
}

/* 安装: 直接改 IAT 槽(先读后写, 校验原值指向 gdi32 模块内) */
int textout_install(void)
{
    DWORD *slot = (DWORD *)JP_TEXTOUTW_IAT;
    MEMORY_BASIC_INFORMATION mbi;
    HMODULE hGdi;
    DWORD old;
    if (VirtualQuery(slot, &mbi, sizeof(mbi)) == 0 || mbi.State != MEM_COMMIT) {
        dll_log2("[TX] IAT 槽不可读, skip");
        return 0;
    }
    g_origTextOutW = (FnTextOutW)*slot;
    if (!g_origTextOutW) { dll_log2("[TX] IAT 槽为空, skip"); return 0; }
    /* ★v1.8.2 稳定性(硬门禁): 原值必须落在 gdi32/user32 内, 否则**拒绝挂载**。
     * 起因(2026-10-17 实机): 日志显示本槽原值 = 0x099725F0, 落在
     * arad_client_bridge.dll(基址 0x09600000)里 —— **它根本不是游戏的
     * gdi32!TextOutW 导入槽**。旧代码只 WARN 然后照样覆盖 ⇒ 之后每次调用都进
     * MyTextOutW, 参数按 (HDC,int,int,LPCWSTR,int) 解读全错, 再用错参数调
     * g_origTextOutW(...) ⇒ 概率性崩溃(与用户"受击后概率闪退"同窗: 受击时文本
     * 绘制最频繁); 也解释了 [TX] 里那些乱码 tag(读到的"宽字符串"是垃圾)。
     * 代价: 拒绝挂载 = TextOut 通道关闭 —— 而它在 90JP 上本来就抓不到战斗飘字
     * (实测 [TXS] 0 命中、[TXU] 全是 UI 菜单文本) ⇒ **零功能损失**。 */
    hGdi = GetModuleHandleA("gdi32.dll");
    {
        HMODULE hUser = GetModuleHandleA("user32.dll");
        DWORD gb = (DWORD)hGdi,  ge = gb ? gb + 0x200000u : 0;
        DWORD ub = (DWORD)hUser, ue = ub ? ub + 0x300000u : 0;
        DWORD o  = (DWORD)g_origTextOutW;
        int inGdi  = gb && o >= gb && o < ge;
        int inUser = ub && o >= ub && o < ue;
        if (!inGdi && !inUser) {
            dll_log2("[TX] REFUSE 原 TextOutW=0x%08X 不在 gdi32/user32 内 → 不挂载"
                     "(该 IAT 槽不是 TextOutW 导入, 挂上去会用错参数调原函数)",
                     (DWORD)g_origTextOutW);
            g_origTextOutW = NULL;
            return 0;
        }
    }
    if (g_origTextOutW == (FnTextOutW)MyTextOutW) { dll_log2("[TX] 已 hook"); return 0; }
    if (!VirtualProtect(slot, 4, PAGE_EXECUTE_READWRITE, &old)) {
        dll_log2("[TX] VirtualProtect fail %lu", (unsigned long)GetLastError());
        return 0;
    }
    *slot = (DWORD)MyTextOutW;
    if (*slot != (DWORD)MyTextOutW) {
        *slot = (DWORD)g_origTextOutW;
        VirtualProtect(slot, 4, old, &old);
        dll_log2("[TX] 写后校验失败, 还原");
        return 0;
    }
    VirtualProtect(slot, 4, old, &old);
    dll_log2("[TX] TextOutW IAT hooked @0x%08X (orig=0x%08X)",
             JP_TEXTOUTW_IAT, (DWORD)g_origTextOutW);
    return 1;
}

/* 卸载: 还原 IAT 槽(v0.9s 关机悬空修复) */
void textout_uninstall(void)
{
    DWORD *slot = (DWORD *)JP_TEXTOUTW_IAT;
    MEMORY_BASIC_INFORMATION mbi;
    DWORD old;
    if (!g_origTextOutW) return;   /* 从未安装成功 */
    if (VirtualQuery(slot, &mbi, sizeof(mbi)) == 0 || mbi.State != MEM_COMMIT) return;
    if (*slot != (DWORD)MyTextOutW) return;   /* 已被别人覆盖, 不动 */
    if (!VirtualProtect(slot, 4, PAGE_EXECUTE_READWRITE, &old)) return;
    *slot = (DWORD)g_origTextOutW;
    VirtualProtect(slot, 4, old, &old);
    g_origTextOutW = NULL;
    dll_log2("[TX] TextOutW IAT restored");
}
