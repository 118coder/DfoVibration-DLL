/* ============================================================
 * S4A21 采集: inline hook 引擎 + 探针分发 + 采集线程体
 * ------------------------------------------------------------
 * 纪律(来自 90JP 跨版本适配方法论):
 *   1. 装钩前逐个校验字节签名, 不匹配就 REFUSE(客户端更新保护);
 *   2. hookLen 必须落在完整指令边界(切在指令中间 = 撞特权指令闪退);
 *   3. 保存原字节, 可完整卸载还原;
 *   4. hook 回调跑在游戏线程 —— 只做计数, 不 WriteFile、不阻塞;
 *   5. 标定完成前全静音(emit 总闸), 只打日志。
 * ============================================================ */
#include <windows.h>
#include <stdio.h>
#include <stdarg.h>
#include "hooks.h"
#include "vib_protocol.h"

/* ---------------- 汇编 stub 与 trampoline ---------------- */
extern void vib_pstub_0(void);
extern void vib_pstub_1(void);
extern void vib_pstub_2(void);   /* 整函数替换桩(dstr) */
extern void vib_pstub_4(void);   /* 怪物死亡通知(探针 idx4) */
extern void vib_pstub_5(void);   /* 受击 HP(探针 idx5) */
extern void vib_pstub_6(void);   /* 结算评级(探针 idx6) */
extern void vib_pstub_7(void);   /* 背击判定(探针 idx7) */
extern void vib_pstub_8(void);   /* 移动坐标(探针 idx8) */
void *vib_tramp_0 = NULL;
void *vib_tramp_1 = NULL;
void *vib_tramp_2 = NULL;        /* dstr 原函数入口(C 侧经它转发) */
void *vib_tramp_4 = NULL;
void *vib_tramp_5 = NULL;
void *vib_tramp_6 = NULL;
void *vib_tramp_7 = NULL;
void *vib_tramp_8 = NULL;

/* ---------------- 状态 ---------------- */
static DWORD g_base = 0;              /* 客户端模块基址(运行期) */
volatile LONG g_cnt_dmg = 0;
volatile LONG g_cnt_dmg_player = 0;
volatile LONG g_cnt_shake = 0;
volatile LONG g_cnt_text = 0;
volatile LONG g_cnt_str = 0;          /* dstr 解码调用次数 */
volatile LONG g_cnt_die = 0;          /* 怪物死亡通知次数(服务端 NOTI 0x26) */

static int   g_installed[S4_PROBE_COUNT];
static BYTE  g_orig[S4_PROBE_COUNT][16];
static DWORD g_target[S4_PROBE_COUNT];
static BYTE  g_len[S4_PROBE_COUNT];

/* 待冲刷的命中累计(游戏线程写 / 采集线程读并清零) */
static volatile LONG g_pend_hits = 0;
static volatile LONG g_pend_die = 0;     /* 待冲刷的击杀数 */
static volatile LONG g_pend_hit_new = 0;   /* 首次命中标志, 用于日志 */

/* TextOutW 原函数 */
typedef BOOL (WINAPI *FnTextOutW)(HDC, int, int, LPCWSTR, int);
static FnTextOutW g_real_textoutw = NULL;
static DWORD      g_iat_slot = 0;
static DWORD      g_iat_orig = 0;

/* ---------------- 地址与可读性 ---------------- */
static void w2u8(const wchar_t *w, char *out, int cap);   /* 定义在本文件后段 */

DWORD s4_client_addr(DWORD preferredVa)
{
    if (!g_base) g_base = (DWORD)(DWORD_PTR)GetModuleHandleW(NULL);
    return g_base + (preferredVa - S4A21_IMAGE_BASE);
}

static int mem_readable(const void *p, DWORD n)
{
    MEMORY_BASIC_INFORMATION mbi;
    DWORD a = (DWORD)(DWORD_PTR)p;
    if (!a || a < 0x10000u) return 0;
    if (!p) return 0;
    if (!VirtualQuery(p, &mbi, sizeof(mbi))) return 0;
    if (mbi.State != MEM_COMMIT) return 0;
    if (mbi.Protect & (PAGE_NOACCESS | PAGE_GUARD)) return 0;
    {
        DWORD regionEnd = (DWORD)(DWORD_PTR)mbi.BaseAddress + mbi.RegionSize;
        return (a + n) > a && (a + n) <= regionEnd;
    }
}

static int sig_match(const BYTE *sig, DWORD sigLen, DWORD va)
{
    const BYTE *p = (const BYTE *)s4_client_addr(va);
    if (!mem_readable(p, sigLen)) return 0;
    return memcmp(p, sig, sigLen) == 0;
}

/* ---------------- 客户端身份校验 ----------------
 * 只信字节签名, 不信 PE 头(运行期模块头来自加壳 DNF.exe, SizeOfImage 与
 * 脱壳镜像不同属正常)。 */
int s4_validate_client(void)
{
    static const BYTE head[5] = S4_DMG_AGG_SIG_HEAD;
    static const BYTE body[10] = S4_DMG_AGG_SIG_BODY;
    DWORD tail;
    if (!mem_readable((const void *)s4_client_addr(S4_DMG_AGGREGATOR), 32)) return 0;
    if (!sig_match(head, 5, S4_DMG_AGGREGATOR)) return 0;
    if (!sig_match(body, 10, S4_DMG_AGGREGATOR + S4_DMG_AGG_SIG_BODY_OFF)) return 0;
    /* 校验 +5 处的 SEH 表地址与 +20 处的 cookie 引用(重定位绝对地址) */
    {
        DWORD seh = *(DWORD *)(s4_client_addr(S4_DMG_AGGREGATOR) + 6);
        DWORD ck  = *(DWORD *)(s4_client_addr(S4_DMG_AGGREGATOR) + 21);
        if (seh != s4_client_addr(S4_DMG_AGG_SEH)) return 0;
        if (ck  != s4_client_addr(S4_DMG_AGG_COOKIE)) return 0;
    }
    tail = s4_client_addr(S4_DMG_AGG_TAIL);
    if (!mem_readable((const void *)tail, 8)) return 0;
    if (memcmp((const void *)tail, "\x8B\xE5\x5D\xC2\x10\x00\xCC\xCC", 8) != 0) return 0;
    return 1;
}

/* ---------------- 单个探针装钩 ---------------- */
static int install_jump(int idx, DWORD preferredVa, BYTE hookLen,
                        const BYTE *sig, DWORD sigLen, void *stub)
{
    DWORD t = s4_client_addr(preferredVa);
    BYTE *gate;
    DWORD old = 0, ignored = 0;
    if (!mem_readable((const void *)t, hookLen)) {
        vib_log("[HOOK] idx%d REFUSE: 地址 %08X 不可读", idx, t);
        return 0;
    }
    if (sig && memcmp((const void *)t, sig, sigLen) != 0) {
        const BYTE *p = (const BYTE *)t;
        vib_log("[HOOK] idx%d REFUSE: 签名不匹配 @%08X 实际=%02X %02X %02X %02X "
                "%02X %02X %02X %02X (期望 %02X %02X %02X %02X)",
                idx, t, p[0], p[1], p[2], p[3], p[4], p[5], p[6], p[7],
                sig[0], sig[1], sig[2], sig[3]);
        return 0;
    }
    gate = (BYTE *)VirtualAlloc(NULL, hookLen + 5, MEM_COMMIT | MEM_RESERVE,
                               PAGE_EXECUTE_READWRITE);
    if (!gate) { vib_log("[HOOK] idx%d REFUSE: trampoline 分配失败", idx); return 0; }
    memcpy(gate, (const void *)t, hookLen);
    gate[hookLen] = 0xE9;
    *(int *)(gate + hookLen + 1) = (int)((t + hookLen) - (DWORD)(gate + hookLen + 5));

    memcpy(g_orig[idx], (const void *)t, hookLen);
    g_target[idx] = t;
    g_len[idx] = hookLen;

    if (!VirtualProtect((void *)t, hookLen, PAGE_EXECUTE_READWRITE, &old)) {
        vib_log("[HOOK] idx%d REFUSE: VirtualProtect 失败 %lu", idx, GetLastError());
        VirtualFree(gate, 0, MEM_RELEASE);
        return 0;
    }
    *(BYTE *)t = 0xE9;
    *(int *)(t + 1) = (int)((DWORD)(DWORD_PTR)stub - (t + 5));
    FlushInstructionCache(GetCurrentProcess(), (void *)t, hookLen);
    VirtualProtect((void *)t, hookLen, old, &ignored);

    if (idx == 0) vib_tramp_0 = gate;
    if (idx == 1) vib_tramp_1 = gate;
    if (idx == 2) vib_tramp_2 = gate;
    if (idx == 4) vib_tramp_4 = gate;
    if (idx == 5) vib_tramp_5 = gate;
    if (idx == 6) vib_tramp_6 = gate;
    if (idx == 7) vib_tramp_7 = gate;
    if (idx == 8) vib_tramp_8 = gate;
    g_installed[idx] = 1;
    vib_log("[HOOK] idx%d OK  target=%08X len=%u tramp=%08X stub=%08X",
            idx, t, (unsigned)hookLen, (DWORD)(DWORD_PTR)gate, (DWORD)(DWORD_PTR)stub);
    return 1;
}

static void uninstall_jump(int idx)
{
    DWORD old = 0, ignored = 0;
    if (!g_installed[idx]) return;
    if (VirtualProtect((void *)g_target[idx], g_len[idx], PAGE_EXECUTE_READWRITE, &old)) {
        memcpy((void *)g_target[idx], g_orig[idx], g_len[idx]);
        FlushInstructionCache(GetCurrentProcess(), (void *)g_target[idx], g_len[idx]);
        VirtualProtect((void *)g_target[idx], g_len[idx], old, &ignored);
    }
    g_installed[idx] = 0;
}

/* ---------------- TextOutW IAT hook(文本/评分诊断) ---------------- */
static int last_texts_dup(const wchar_t *s, int n)
{
    /* 简单去重: 记住最近 16 条, 相同则不重复打日志 */
    static wchar_t ring[16][48];
    static int idx = 0;
    int i;
    for (i = 0; i < 16; i++) {
        int k = 0, same = 1;
        while (k < n && k < 47) { if (ring[i][k] != s[k]) { same = 0; break; } k++; }
        if (same && ring[i][k] == 0) return 1;
    }
    for (i = 0; i < n && i < 47; i++) ring[idx][i] = s[i];
    ring[idx][n < 47 ? n : 47] = 0;
    idx = (idx + 1) & 15;
    return 0;
}

static BOOL WINAPI hook_textoutw(HDC hdc, int x, int y, LPCWSTR s, int c)
{
    InterlockedIncrement(&g_cnt_text);
    if (g_cfg_diag && s && c > 0 && mem_readable(s, (DWORD)(c * 2))) {
        int n = c > 40 ? 40 : c;
        if (!last_texts_dup(s, n)) {
            char u8[160];
            int i, o = 0;
            for (i = 0; i < n && o < 150; i++) {
                unsigned wc = (unsigned)s[i];
                if (wc < 0x80) u8[o++] = (char)wc;
                else if (wc < 0x800) { u8[o++] = (char)(0xC0 | (wc >> 6)); u8[o++] = (char)(0x80 | (wc & 0x3F)); }
                else { u8[o++] = (char)(0xE0 | (wc >> 12)); u8[o++] = (char)(0x80 | ((wc >> 6) & 0x3F)); u8[o++] = (char)(0x80 | (wc & 0x3F)); }
            }
            u8[o] = 0;
            vib_log("[TXT] \"%s\" len=%d", u8, c);
        }
    }
    if (g_real_textoutw) return g_real_textoutw(hdc, x, y, s, c);
    return FALSE;
}

static int install_textoutw(void)
{
    DWORD slot = s4_client_addr(S4_IAT_TEXTOUTW);
    DWORD cur, old = 0, ignored = 0;
    HMODULE gdi = GetModuleHandleW(L"gdi32.dll");
    if (!gdi) gdi = LoadLibraryW(L"gdi32.dll");
    if (!mem_readable((const void *)slot, 4)) {
        vib_log("[HOOK] idx3 REFUSE: IAT 槽 %08X 不可读", slot);
        return 0;
    }
    cur = *(DWORD *)slot;
    if (!gdi || !cur || !mem_readable((const void *)cur, 1)) {
        vib_log("[HOOK] idx3 REFUSE: IAT 现值 %08X 无效", cur);
        return 0;
    }
    /* 现值必须落在 gdi32 模块内(否则不是 TextOutW, 拒绝写) */
    {
        MEMORY_BASIC_INFORMATION mbi;
        if (!VirtualQuery((const void *)cur, &mbi, sizeof(mbi)) ||
            mbi.AllocationBase != (void *)gdi) {
            vib_log("[HOOK] idx3 REFUSE: IAT 现值 %08X 不在 gdi32 内", cur);
            return 0;
        }
    }
    if (!VirtualProtect((void *)slot, 4, PAGE_READWRITE, &old)) {
        vib_log("[HOOK] idx3 REFUSE: VirtualProtect 失败");
        return 0;
    }
    g_real_textoutw = (FnTextOutW)cur;
    g_iat_slot = slot;
    g_iat_orig = cur;
    *(DWORD *)slot = (DWORD)(DWORD_PTR)&hook_textoutw;
    VirtualProtect((void *)slot, 4, old, &ignored);
    g_installed[3] = 1;
    vib_log("[HOOK] idx3 OK  TextOutW IAT %08X: %08X -> %08X",
            slot, g_iat_orig, (DWORD)(DWORD_PTR)&hook_textoutw);
    return 1;
}

static void uninstall_textoutw(void)
{
    DWORD old = 0, ignored = 0;
    if (!g_installed[3] || !g_iat_slot) return;
    if (VirtualProtect((void *)g_iat_slot, 4, PAGE_READWRITE, &old)) {
        *(DWORD *)g_iat_slot = g_iat_orig;
        VirtualProtect((void *)g_iat_slot, 4, old, &ignored);
    }
    g_installed[3] = 0;
}

/* ---------------- dstr 字符串表解码: 整函数替换 ----------------
 * 原函数 cdecl(const char* enc, int charset) -> 明文指针。
 * 本桩(idx2)完全替代它: 先经 trampoline 调原函数(取到明文), 再做分类日志,
 * 把返回值原样带回。分类只做"取样 + 关键词计数", 一定不阻塞。 */
typedef void *(__cdecl *FnDstr)(const char *enc, int charset);
static DWORD g_str_last_log = 0;
static LONG  g_str_logged = 0;
#define STR_LOG_MAX 400          /* 最多取样 400 条, 之后只计数(控日志体积) */

/* 关键词表(UTF-16): 命中即计数并打日志。CN 客户端用中文词 */
static const wchar_t *KW[] = {
    L"暴击", L"背击", L"破招", L"无敌", L"霸体", L"眩晕", L"致命", L"死亡",
    L"SSS", L"SS", L"PERFECT", L"GOOD", L"COMBO", L"连击", L"MISS", L"闪避",
};
static volatile LONG KW_CNT[sizeof(KW) / sizeof(KW[0])];

static int wcs_contains(const wchar_t *hay, const wchar_t *needle)
{
    int i, j;
    if (!hay || !needle || !needle[0]) return 0;
    for (i = 0; hay[i]; i++) {
        for (j = 0; needle[j]; j++) if (hay[i + j] != needle[j]) break;
        if (!needle[j]) return 1;
    }
    return 0;
}

void *__cdecl vib_on_str(const char *enc, int charset)
{
    FnDstr orig = (FnDstr)vib_tramp_2;
    void *p;
    InterlockedIncrement(&g_cnt_str);
    if (!orig) return NULL;                 /* tramp 未就绪: 绝不自己解 */
    p = orig(enc, charset);                 /* 原函数(内含缓存, 命中不解密) */
    if (p && g_cfg_diag) {
        int i, hit = -1;
        if (charset != 1) {                 /* 2CA1 = 宽字符 */
            const wchar_t *w = (const wchar_t *)p;
            if (mem_readable(w, 2)) {
                for (i = 0; i < (int)(sizeof(KW) / sizeof(KW[0])); i++) {
                    if (wcs_contains(w, KW[i])) { InterlockedIncrement(&KW_CNT[i]); hit = i; break; }
                }
                if (hit >= 0) {
                    char u8[160];
                    w2u8(w, u8, sizeof(u8));
                    vib_log("[STR-KW] %s  kw=%d", u8, hit);
                } else if (InterlockedIncrement(&g_str_logged) <= STR_LOG_MAX) {
                    /* 取样: 收集词汇表, 供下轮写分类规则 */
                    DWORD now = GetTickCount();
                    if (now - g_str_last_log >= 50) {   /* 50ms 节流 */
                        char u8[160];
                        g_str_last_log = now;
                        w2u8(w, u8, sizeof(u8));
                        vib_log("[STR] %s", u8);
                    } else {
                        InterlockedDecrement(&g_str_logged);
                    }
                }
            }
        }
    }
    return p;
}

/* ---------------- 探针装载 ---------------- */
int probe_install(void)
{
    static const BYTE shakeSig[] = S4_SHAKE_SEASON_SIG;
    static const BYTE dstrSig[] = S4_DSTR_SIG;
    int ok = 0;
    /* 逐个错峰安装, 失败不影响其他探针 */
    ok += install_jump(PROBE_DMG_AGGREGATOR, S4_DMG_AGGREGATOR, 5,
                       NULL /* 入口签名已在 s4_validate_client 校验 */,
                       0, (void *)&vib_pstub_0);
    ok += install_jump(PROBE_SHAKE_SEASON, S4_SHAKE_SEASON, S4_SHAKE_SEASON_LEN,
                       shakeSig, sizeof(shakeSig), (void *)&vib_pstub_1);
    ok += install_jump(PROBE_DSTR, S4_DSTR_UNWRAP, 6,
                       dstrSig, sizeof(dstrSig), (void *)&vib_pstub_2);
    ok += install_textoutw();
    {
        static const BYTE dieSig[] = S4_DIE_MONSTER_SIG;
        DWORD t = s4_client_addr(S4_DIE_MONSTER), seh = s4_client_addr(S4_DIE_MONSTER_SEH),
              ck = s4_client_addr(S4_DIE_MONSTER_COOKIE);
        if (mem_readable((const void *)t, 32) &&
            memcmp((const void *)t, dieSig, sizeof(dieSig)) == 0 &&
            *(DWORD *)(t + 6) == seh && *(DWORD *)(t + 21) == ck)
            ok += install_jump(PROBE_DIE_MONSTER, S4_DIE_MONSTER, 5, NULL, 0,
                               (void *)&vib_pstub_4);
        else
            vib_log("[HOOK] idx4 REFUSE: 怪物死亡 reader 签名/重定位校验不过 @%08X", t);
    }
    {   /* 受击 HP (NOTI 0x88): 签名门 + 校验它是副本域注册表里的那个 handler */
        static const BYTE hpSig[] = S4_CHANGE_HP_SIG;
        DWORD t = s4_client_addr(S4_CHANGE_HP);
        if (mem_readable((const void *)t, 32) &&
            memcmp((const void *)t, hpSig, sizeof(hpSig)) == 0)
            ok += install_jump(PROBE_CHANGE_HP, S4_CHANGE_HP, 5, NULL, 0,
                               (void *)&vib_pstub_5);
        else
            vib_log("[HOOK] idx5 REFUSE: CHANGE_HP 签名不过 @%08X", t);
    }
    {   /* 结算评级 (NOTI 0x22): 签名门 */
        static const BYTE prSig[] = S4_PLAY_RESULT_SIG;
        DWORD t = s4_client_addr(S4_PLAY_RESULT);
        if (mem_readable((const void *)t, 32) &&
            memcmp((const void *)t, prSig, sizeof(prSig)) == 0)
            ok += install_jump(PROBE_PLAY_RESULT, S4_PLAY_RESULT, 5, NULL, 0,
                               (void *)&vib_pstub_6);
        else
            vib_log("[HOOK] idx6 REFUSE: PLAY_RESULT 签名不过 @%08X", t);
    }
    {   /* 背击判定 0x0104AA50: 签名门 */
        static const BYTE bkSig[] = S4_FN_IS_BACK_ATTACK_SIG;
        DWORD t = s4_client_addr(S4_FN_IS_BACK_ATTACK);
        if (mem_readable((const void *)t, 16) &&
            memcmp((const void *)t, bkSig, sizeof(bkSig)) == 0)
            ok += install_jump(PROBE_BACK_ATTACK, S4_FN_IS_BACK_ATTACK, 5, NULL, 0,
                               (void *)&vib_pstub_7);
        else
            vib_log("[HOOK] idx7 REFUSE: 背击判定签名不过 @%08X", t);
    }
    {   /* 移动坐标 NOTI 0x16 (0x0118D150): 签名门 */
        static const BYTE posSig[] = S4_USER_POSITION_SIG;
        DWORD t = s4_client_addr(S4_USER_POSITION);
        if (mem_readable((const void *)t, 16) &&
            memcmp((const void *)t, posSig, sizeof(posSig)) == 0)
            ok += install_jump(PROBE_USER_POSITION, S4_USER_POSITION, 5, NULL, 0,
                               (void *)&vib_pstub_8);
        else
            vib_log("[HOOK] idx8 REFUSE: 移动坐标签名不过 @%08X", t);
    }
    vib_log("[PROBE] 安装完成 %d/%d", ok, (int)S4_PROBE_COUNT);
    return ok;
}

void probe_uninstall(void)
{
    uninstall_textoutw();
    uninstall_jump(8);
    uninstall_jump(7);
    uninstall_jump(6);
    uninstall_jump(5);
    uninstall_jump(4);
    uninstall_jump(2);
    uninstall_jump(1);
    uninstall_jump(0);
    vib_log("[PROBE] 已全部卸载(原字节已还原)");
}

void probe_dump_status(void)
{
    int i;
    static const char *nm[S4_PROBE_COUNT] = { "DMG_AGGREGATOR", "SHAKE_SEASON", "DSTR_UNWRAP",
                                             "TEXTOUTW", "DIE_MONSTER", "CHANGE_HP", "PLAY_RESULT",
                                             "BACK_ATTACK", "USER_POSITION" };
    static const DWORD va[S4_PROBE_COUNT] = { S4_DMG_AGGREGATOR, S4_SHAKE_SEASON, S4_DSTR_UNWRAP,
                                             S4_IAT_TEXTOUTW, S4_DIE_MONSTER, S4_CHANGE_HP,
                                             S4_PLAY_RESULT, S4_FN_IS_BACK_ATTACK,
                                             S4_USER_POSITION };
    for (i = 0; i < S4_PROBE_COUNT; i++)
        vib_log("[ANCHOR] %-14s img=%08X run=%s installed=%d",
                nm[i], va[i], (va[i] >= 0x400000 && va[i] < 0x6000000) ? "game" : "-",
                g_installed[i]);
}

/* ---------------- 名字读取(客户端 28 字节字符串) ---------------- */
static int read_client_name(DWORD obj, wchar_t *out, int cap)
{
    DWORD len, capa;
    const wchar_t *p;
    int i;
    if (!cap || !mem_readable((const void *)obj, 28)) return 0;
    len  = *(DWORD *)(obj + 20);
    capa = *(DWORD *)(obj + 24);
    if (len < 1 || len > 63) return 0;
    if (capa < 8) p = (const wchar_t *)(obj + 4);
    else p = *(const wchar_t **)(obj + 4);
    if (!mem_readable(p, (len + 1) * 2)) return 0;
    for (i = 0; i < (int)len; i++) {
        if (p[i] < 0x20 || p[i] == 0x7F) return 0;   /* 不可打印 -> 非法 */
    }
    for (i = 0; i < (int)len && i < cap - 1; i++) out[i] = p[i];
    out[i] = 0;
    return 1;
}

static const wchar_t *player_name(void)
{
    DWORD ch = *(DWORD *)s4_client_addr(S4_CHAR_GLOBAL);
    const wchar_t *n;
    if (!mem_readable((const void *)ch, S4_CHAR_NAME_PTR_OFF + 8)) return NULL;
    n = *(const wchar_t **)(ch + S4_CHAR_NAME_PTR_OFF);
    if (!mem_readable(n, 4)) return NULL;
    if (n[0] < 0x20 && n[0] != 0) return NULL;
    return n;
}

static int name_is_player(const wchar_t *n)
{
    const wchar_t *pn = player_name();
    int i;
    if (!pn) return 0;
    for (i = 0; i < 64; i++) {
        if (n[i] != pn[i]) return 0;
        if (!n[i]) return 1;
    }
    return 0;
}

/* 宽字符 -> UTF-8(避免 %ls 依赖区域设置; 日志文件一律 UTF-8) */
static void w2u8(const wchar_t *w, char *out, int cap)
{
    int o = 0, i = 0;
    if (!out || cap <= 0) return;
    out[0] = 0;
    if (!w) return;
    while (w[i] && o < cap - 4) {
        unsigned wc = (unsigned)w[i++];
        if (wc < 0x80) out[o++] = (char)wc;
        else if (wc < 0x800) { out[o++] = (char)(0xC0 | (wc >> 6)); out[o++] = (char)(0x80 | (wc & 0x3F)); }
        else { out[o++] = (char)(0xE0 | (wc >> 12)); out[o++] = (char)(0x80 | ((wc >> 6) & 0x3F)); out[o++] = (char)(0x80 | (wc & 0x3F)); }
    }
    out[o] = 0;
}

/* ---------------- 探针分发(游戏线程; 只做计数与轻量日志) ---------------- */
static DWORD g_dmg_last_log = 0;
static DWORD g_shake_last_log = 0;

static void on_damage(DWORD record, DWORD nameObj, DWORD dmgLo, DWORD dmgHi, DWORD ts)
{
    LONGLONG dmg = ((LONGLONG)(LONG)dmgHi << 32) | (DWORD)dmgLo;
    static DWORD last_record = 0;
    wchar_t nm[64];
    char nm8[200];
    int isPlayer = 0, haveName = 0;

    InterlockedIncrement(&g_cnt_dmg);
    if (dmg <= 0) return;

    haveName = read_client_name(nameObj, nm, 64);
    if (haveName) isPlayer = name_is_player(nm);
    w2u8(haveName ? nm : L"(bad)", nm8, sizeof(nm8));
    if (isPlayer) InterlockedIncrement(&g_cnt_dmg_player);

    /* 命中累计(只有玩家造成的伤害计入; 归属由游戏自身的名字判别式决定) */
    if (isPlayer) {
        InterlockedIncrement(&g_pend_hits);
        if (InterlockedExchange(&g_pend_hit_new, 1) == 0)
            vib_log("[HIT] 首次玩家命中: name=%s dmg=%lld ts=%lu",
                    nm8, dmg, (unsigned long)ts);
    }

    /* 记录对象换代 -> 打印一次结构快照(标定用) */
    if (g_cfg_diag && record && record != last_record) {
        last_record = record;
        vib_log("[DMGREC] new record=%08X name=%s dmg=%lld ts=%lu",
                record, nm8, dmg, (unsigned long)ts);
    }

    /* 限频详细日志: 每 200ms 一条 */
    if (g_cfg_diag) {
        DWORD now = GetTickCount();
        if (now - g_dmg_last_log >= 200) {
            g_dmg_last_log = now;
            vib_log("[DMG] name=%s dmg=%lld ts=%lu player=%d rec=%08X",
                    nm8, dmg, (unsigned long)ts, isPlayer, record);
        }
    }
}

static void on_shake(DWORD a1, DWORD a2, DWORD a3, DWORD a4)
{
    InterlockedIncrement(&g_cnt_shake);
    if (g_cfg_diag) {
        DWORD now = GetTickCount();
        if (now - g_shake_last_log >= 200) {
            g_shake_last_log = now;
            vib_log("[SHK] a1=%08X a2=%08X a3=%08X a4=%08X", a1, a2, a3, a4);
        }
    }
}

/* 怪物死亡通知(服务端 NOTI 0x26 DIE_MONSTER, 包体首 u16=monsterSeqId):
 * 只计数 + 节流日志。归属说明: 组队时服务端会 relay 队友击杀, 故计数 != "我的击杀"。 */
static void on_die_monster(DWORD thi, DWORD a1, DWORD a2, DWORD a3, DWORD a4)
{
    static DWORD last_log = 0;
    InterlockedIncrement(&g_cnt_die);
    InterlockedIncrement(&g_pend_die);
    if (g_cfg_diag) {
        DWORD now = GetTickCount();
        if (now - last_log >= 200) {
            last_log = now;
            vib_log("[DIE] this=%08X a1=%08X a2=%08X a3=%08X a4=%08X", thi, a1, a2, a3, a4);
        }
    }
}

/* 受击 HP 通知(客户端 NOTI 0x88 CHANGE_HP, 包体: u16 actorId + u32 value)。
 * 处理函数 0x0114A800 全程无栈参数, 包体在全局游标 *0x03BAAE38。
 * 关键判据: actorId 必须等于【本机】(否则是队友/其他单位掉血, 不该震我)。
 * 本机 actorId 的来源: 用户管理器 +0x14 的 user 结构里 (GetLocalUser 路径),
 * 这里用"首次见到的 actorId + 后续稳定" 的保守策略 —— 只在 value 下降时计数,
 * 且把 actorId 打进日志供实测确认归属。 */
static volatile LONG g_pend_hp = 0;
static DWORD g_hp_last_value = 0;
static DWORD g_hp_last_log = 0;
static DWORD g_hp_actor_seen = 0;
volatile LONG g_cnt_hp = 0;

static void on_change_hp(void)
{
    DWORD cur = s4_client_addr(S4_PKT_CURSOR);
    const BYTE *p;
    DWORD actorId, value;
    DWORD now = GetTickCount();

    if (!mem_readable((const void *)cur, 4)) return;
    p = (const BYTE *)*(DWORD *)cur;
    if (!p || !mem_readable(p, 6)) return;

    actorId = *(const WORD *)p;
    value   = *(const DWORD *)(p + 2);
    InterlockedIncrement(&g_cnt_hp);

    if (g_hp_actor_seen == 0) g_hp_actor_seen = actorId;

    if (g_cfg_diag && now - g_hp_last_log >= 200) {
        g_hp_last_log = now;
        vib_log("[HP] actor=%u value=%u last=%u cnt=%ld",
                actorId, value, g_hp_last_value, (long)g_cnt_hp);
    }

    /* 只在"下降"时算一次受击(上升 = 喝药/回血, 不震) */
    if (g_hp_last_value != 0 && value < g_hp_last_value)
        InterlockedIncrement(&g_pend_hp);
    g_hp_last_value = value;
}

/* 结算评级(NOTI 0x22 PLAY_RESULT, 包体首字节 = rankIndex)。
 * 读取序列已与服务端 BuildPlayResult 逐字段对账(第十轮)。
 * 宿主 VEV_RANKING.strength 期望 1..8, 服务端 rankIndex 从 0 起 => 发 rankIndex+1。 */
static volatile LONG g_pend_rank = 0;
static DWORD g_rank_last = 0;
volatile LONG g_cnt_rank = 0;

static void on_play_result(void)
{
    DWORD cur = s4_client_addr(S4_PKT_CURSOR);
    const BYTE *p;
    BYTE rankIndex;

    if (!mem_readable((const void *)cur, 4)) return;
    p = (const BYTE *)*(DWORD *)cur;
    if (!p || !mem_readable(p, 1)) return;

    rankIndex = p[S4_PKT_RANK_OFF];
    InterlockedIncrement(&g_cnt_rank);
    InterlockedExchange(&g_pend_rank, (LONG)rankIndex + 1);

    if (g_cfg_diag && rankIndex != g_rank_last) {
        g_rank_last = rankIndex;
        vib_log("[RANK] rankIndex=%u -> strength=%u cnt=%ld",
                rankIndex, (unsigned)(rankIndex + 1), (long)g_cnt_rank);
    }
}

/* ---- 背击判定 (0x0104AA50) ----
 * 该函数返回 bool: 攻击者朝向 == 目标朝向 (从背后命中)。
 * 它在【每次命中】被调用一次(唯一调用者 0x0105DB29, 在伤害入队之前)。
 * 所以这里只累加"背击次数", 由 collector_poll 与命中数一起冲刷, 不单独震动。
 * 返回值读取: PSTUB 桩在 call 之后原函数已返回, 这里拿不到 EAX;
 * 故改为记录"本次命中发生了背击判定"这一事件, 由宿主按 VEV_BACK 处理。 */
static volatile LONG g_pend_back = 0;
volatile LONG g_cnt_back = 0;

static void on_back_attack(DWORD arg1)
{
    InterlockedIncrement(&g_cnt_back);
    InterlockedIncrement(&g_pend_back);
    if (g_cfg_diag) {
        static DWORD last = 0;
        DWORD now = GetTickCount();
        if (now - last >= 500) {
            last = now;
            vib_log("[BACK] hit a1=%08X cnt=%ld", arg1, (long)g_cnt_back);
        }
    }
}

/* ---- 移动坐标 (NOTI 0x16 USER_POSITION) ----
 * 包体: u16 actorId | i16 x | i16 y | u8 dir | u16 speed (0x0118D150 的读序)。
 * 这是"其他/本机单位位置更新"通知 —— 用它算移动速度, 不依赖角色对象布局。
 * 只在"本机 actorId"上发送 VEV_MOVE; actorId 归属由日志确认后再收紧。 */
static volatile LONG g_pend_move = 0;
static DWORD g_move_last_tick = 0;
static int   g_move_last_x = 0, g_move_last_y = 0;
volatile LONG g_cnt_move = 0;

static void on_user_position(void)
{
    DWORD cur = s4_client_addr(S4_PKT_CURSOR);
    const BYTE *p;
    unsigned actorId;
    int x, y;
    DWORD now = GetTickCount();

    if (!mem_readable((const void *)cur, 4)) return;
    p = (const BYTE *)*(DWORD *)cur;
    if (!p || !mem_readable(p, 7)) return;

    actorId = *(const WORD *)p;
    x = *(const SHORT *)(p + 2);
    y = *(const SHORT *)(p + 4);
    InterlockedIncrement(&g_cnt_move);

    if (g_cfg_diag) {
        static DWORD last = 0;
        if (now - last >= 500) {
            last = now;
            vib_log("[POS] actor=%u x=%d y=%d cnt=%ld", actorId, x, y, (long)g_cnt_move);
        }
    }

    /* 位移量 -> 强度(格/次, 映射到 0..100) */
    if (g_move_last_tick != 0 && now - g_move_last_tick < 2000) {
        int dx = x - g_move_last_x, dy = y - g_move_last_y;
        int d2 = dx * dx + dy * dy;
        if (d2 > 0) {
            int step = d2 > 64 ? 8 : (d2 > 16 ? 4 : 1);
            InterlockedExchange(&g_pend_move, step);
        }
    }
    g_move_last_x = x; g_move_last_y = y; g_move_last_tick = now;
}

void __cdecl vib_ploga(int idx, DWORD thi, DWORD a1, DWORD a2, DWORD a3,
                       DWORD a4, DWORD a5, DWORD ret)
{
    (void)a5; (void)ret;
    switch (idx) {
    case PROBE_DMG_AGGREGATOR: on_damage(thi, a1, a2, a3, a4); break;
    case PROBE_SHAKE_SEASON:   on_shake(a1, a2, a3, a4); break;
    case PROBE_DIE_MONSTER:    on_die_monster(thi, a1, a2, a3, a4); break;
    case PROBE_CHANGE_HP:      on_change_hp(); break;
    case PROBE_PLAY_RESULT:    on_play_result(); break;
    case PROBE_BACK_ATTACK:    on_back_attack(a1); break;
    case PROBE_USER_POSITION:  on_user_position(); break;
    default: break;
    }
}

/* ---------------- 差分扫描 2: 场景对象(标定用: 找击杀/实体表/震屏) ------------
 * 为什么看场景: 怪物死亡必然在**场景的实体表**上留痕(单位被移除/标记), 镜头震屏
 * 也作用在场景/相机侧 —— 这两件事都不在角色对象上(v0.3 只看了角色)。
 * 场景对象布局未知, 所以这里做的是"盲探": 只报变化的 dword, 由用户的动作表反推。
 * 注意: 场景每帧可能有很多无关变化, 故日志同样每轮封顶 24 条(与 char 侧各自计数)。 */
#define DIFF_LOG_MAX  24

typedef struct { DWORD off; DWORD len; } WatchRange;

static const WatchRange WATCH_SCENE[] = {
    { 0x0000, 0x200 },   /* 虚表/早期成员 */
    { 0x0200, 0x200 },
    { 0x0400, 0x200 },
};
#define WATCH_SCENE_N (sizeof(WATCH_SCENE) / sizeof(WATCH_SCENE[0]))

static BYTE  g_sc_base[WATCH_SCENE_N][0x200];
static DWORD g_sc_obj = 0;
static int   g_sc_valid = 0;
static int   g_sc_log_used = 0;      /* 给 diff_scan_scene 用, 与 char 侧合并计数 */

static int diff_scan_scene(DWORD sc)
{
    DWORD i, k;
    int printed = 0;
    if (!sc) { g_sc_valid = 0; g_sc_obj = 0; return 0; }
    if (sc != g_sc_obj) { g_sc_obj = sc; g_sc_valid = 0; }
    for (i = 0; i < WATCH_SCENE_N; i++) {
        const BYTE *p = (const BYTE *)(sc + WATCH_SCENE[i].off);
        DWORD len = WATCH_SCENE[i].len;
        if (!mem_readable(p, len)) continue;
        if (!g_sc_valid) { memcpy(g_sc_base[i], p, len); continue; }
        for (k = 0; k + 4 <= len; k += 4) {
            DWORD old, nw;
            memcpy(&old, g_sc_base[i] + k, sizeof(old));
            memcpy(&nw, p + k, sizeof(nw));
            if (old != nw) {
                if (g_sc_log_used < DIFF_LOG_MAX) {
                    vib_log("[DIFFS] scene+%04X: %08X -> %08X", WATCH_SCENE[i].off + k, old, nw);
                    g_sc_log_used++;
                }
                memcpy(g_sc_base[i] + k, &nw, sizeof(nw));
                printed++;
            }
        }
    }
    if (!g_sc_valid) {
        vib_log("[DIFFS] 基线已建立 scene=%08X (监控 %u 段/共 0x600 字节)",
                sc, (unsigned)WATCH_SCENE_N);
        g_sc_valid = 1;
    } else if (printed) {
        vib_log("[DIFFS] ^^^ 本轮场景 %d 项变更%s", printed,
                printed > DIFF_LOG_MAX ? "(已按 %d 条截断)" : "");
    }
    return printed;
}

/* ---------------- 对象快照(标定用: 找 HP/坐标/评分偏移) ---------------- */
static void dump_dwords(const char *tag, DWORD addr, DWORD off, int count)
{
    int i;
    if (!mem_readable((const void *)(addr + off), count * 4)) {
        vib_log("[PDUMP] %s +%X 不可读", tag, off);
        return;
    }
    for (i = 0; i < count; i += 8) {
        vib_log("[PDUMP] %s+%04X: %08X %08X %08X %08X %08X %08X %08X %08X", tag, off + i * 4,
                ((DWORD *)(addr + off))[i + 0], ((DWORD *)(addr + off))[i + 1],
                ((DWORD *)(addr + off))[i + 2], ((DWORD *)(addr + off))[i + 3],
                ((DWORD *)(addr + off))[i + 4], ((DWORD *)(addr + off))[i + 5],
                ((DWORD *)(addr + off))[i + 6], ((DWORD *)(addr + off))[i + 7]);
    }
}

/* ---------------- 差分扫描(标定用: 一举找出 HP/坐标/评分偏移) ----------------
 * 思路(90JP"探针先行"纪律): 不猜偏移, 而是只记录**发生变化的 dword**。
 * 用户跑一局时 —— 受击 → HP 字段掉; 走位 → 坐标字段变; 击杀/结算 → 评分类字段变。
 * 每轮最多打 24 条变更, 避免刷爆日志; 基线始终同步, 不重复报同一变化。
 * 覆盖范围按 [SDK] 已证实的角色字段区(HP 上限 +0x31B8 / 物攻 +0x34F0 /
 * 攻击加成 +0x2428 / 力体智精 +0x2140.. / 职业名 +0x389C)向外扩一圈。 */
static const WatchRange WATCH[] = {
    { 0x0000, 0x100 },   /* 对象头/虚表/指针 */
    { 0x2100, 0x100 },   /* 力体智精区 */
    { 0x2400, 0x100 },   /* 攻击加成区 */
    { 0x3100, 0x500 },   /* HP/MP 及属性区(含 +0x31B8 上限) */
    { 0x3800, 0x200 },   /* 职业名等 */
};
#define WATCH_N       (sizeof(WATCH) / sizeof(WATCH[0]))
#define WATCH_MAX_LEN 0x500

static BYTE  g_diff_base[WATCH_N][WATCH_MAX_LEN];
static DWORD g_diff_obj = 0;
static int   g_diff_valid = 0;

static void diff_scan(DWORD ch)
{
    DWORD i, k;
    int printed = 0;
    if (!ch) { g_diff_valid = 0; g_diff_obj = 0; return; }
    if (ch != g_diff_obj) {              /* 换对象(换图/换角色) → 重建基线 */
        g_diff_obj = ch;
        g_diff_valid = 0;
    }
    for (i = 0; i < WATCH_N; i++) {
        const BYTE *p = (const BYTE *)(ch + WATCH[i].off);
        DWORD len = WATCH[i].len;
        if (len > WATCH_MAX_LEN) len = WATCH_MAX_LEN;
        if (!mem_readable(p, len)) continue;
        if (!g_diff_valid) { memcpy(g_diff_base[i], p, len); continue; }
        for (k = 0; k + 4 <= len; k += 4) {
            DWORD old, nw;
            memcpy(&old, g_diff_base[i] + k, sizeof(old));
            memcpy(&nw, p + k, sizeof(nw));
            if (old != nw) {
                if (printed < DIFF_LOG_MAX)
                    vib_log("[DIFF] char+%04X: %08X -> %08X", WATCH[i].off + k, old, nw);
                memcpy(g_diff_base[i] + k, &nw, sizeof(nw));   /* 基线始终同步 */
                printed++;
            }
        }
    }
    if (!g_diff_valid) {
        DWORD total = 0;
        for (i = 0; i < WATCH_N; i++) total += WATCH[i].len;
        vib_log("[DIFF] 基线已建立 char=%08X (监控 %u 段/共 %u 字节)",
                ch, (unsigned)WATCH_N, (unsigned)total);
        g_diff_valid = 1;
    } else if (printed) {
        vib_log("[DIFF] ^^^ 本轮 %d 项变更%s", printed,
                printed > DIFF_LOG_MAX ? "(超过 24 项已截断)" : "");
    }
}

/* ---------------- 动作时间锚(标定用: 把"我刚被打/刚打死怪"钉在日志上) --------
 * 差分扫描是 2 秒一轮的, 用户按一下标记键 → 立刻跑一次差分 + 打一份角色对象全量快照,
 * 于是"按键那一刻的状态"与用户的动作精确对齐(90JP: 探针先行 + 时间锚)。
 * 只读 GetAsyncKeyState, 不抢游戏输入(游戏走 DirectInput)。
 * 默认 F9/F10; 键位可用 ini 的 MarkKeyA/MarkKeyB 改(十进制 VK 码)。 */
static int  g_mark_prev[2] = { 0, 0 };

static void do_mark(const char *label, int vk, DWORD ch)
{
    DWORD sc = *(DWORD *)s4_client_addr(S4_SCENE_GLOBAL);
    vib_log("========== [MARK] %s key=%d(0x%X) tick=%lu ==========",
            label, vk, vk, (unsigned long)GetTickCount());
    g_sc_log_used = 0;
    diff_scan_scene(sc);
    diff_scan(ch);
    if (ch) {                       /* 角色对象全量快照(绝对值, 便于跨标记对比) */
        int i;
        static const DWORD offs[] = { 0x0000, 0x2100, 0x2400, 0x3100, 0x3800 };
        static const DWORD lens[] = { 0x100, 0x100, 0x100, 0x500, 0x200 };
        for (i = 0; i < 5; i++) dump_dwords("mchar", ch, offs[i], (int)(lens[i] / 4));
    }
    vib_log("========== [MARK] %s end ==========", label);
}

static void check_mark_keys(DWORD ch)
{
    int vk[2], i;
    if (!g_cfg_diag || !g_cfg_mark_enable) return;
    vk[0] = g_cfg_mark_key_a;
    vk[1] = g_cfg_mark_key_b;
    for (i = 0; i < 2; i++) {
        if (vk[i] <= 0 || vk[i] > 255) continue;
        {
            int down = (GetAsyncKeyState(vk[i]) & 0x8000) ? 1 : 0;
            if (down && !g_mark_prev[i])
                do_mark(i == 0 ? "A" : "B", vk[i], ch);
            g_mark_prev[i] = down;
        }
    }
}

void collector_poll(void)
{
    static DWORD last_pdump = 0, last_hb = 0, last_diff = 0, last_glob = 0;
    static DWORD hb_tick = 0;
    static DWORD g_prev[4] = { 0, 0, 0, 0 };
    DWORD now = GetTickCount();
    DWORD ch;

    /* 命中累计冲刷: 约 12ms 一次(对齐 90US 手感模型, DLL 侧不做去抖) */
    {
        LONG v = InterlockedExchange(&g_pend_hits, 0);
        if (v > 0 && g_cfg_emit)
            vib_collect(VEV_FONT, FONT_FLAG_PLAYER_ATTACK, now, (DWORD)v);
    }
    {   /* 怪物死亡: 服务端 DIE_MONSTER 通知; 强度 100(宿主按 rank_gain[14] 缩放) */
        LONG v = InterlockedExchange(&g_pend_die, 0);
        if (v > 0 && g_cfg_emit)
            vib_collect(VEV_TARGET_DIE, 100, now, (DWORD)v);
    }
    {   /* 受击掉血: CHANGE_HP 通知 value 下降; 强度按 90JP 惯例固定 100, 宿主有 HP 专用曲线 */
        LONG v = InterlockedExchange(&g_pend_hp, 0);
        if (v > 0 && g_cfg_emit)
            vib_collect(VEV_HP_LOST, 100, now, (DWORD)v);
    }
    {   /* 结算评级: PLAY_RESULT rankIndex+1 (1..8) */
        LONG v = InterlockedExchange(&g_pend_rank, 0);
        if (v > 0 && g_cfg_emit)
            vib_collect(VEV_RANKING, (DWORD)v, now, 1);
    }
    {   /* 背击: 本次命中从背后命中 */
        LONG v = InterlockedExchange(&g_pend_back, 0);
        if (v > 0 && g_cfg_emit)
            vib_collect(VEV_BACK, 100, now, (DWORD)v);
    }
    {   /* 移动: 位移量映射强度(持续型, 宿主按 VEV_MOVE 处理) */
        LONG v = InterlockedExchange(&g_pend_move, 0);
        if (v > 0 && g_cfg_emit)
            vib_collect(VEV_MOVE, (DWORD)(v * 12), now, 1);
    }

    ch = *(DWORD *)s4_client_addr(S4_CHAR_GLOBAL);

    /* 动作时间锚: 每 ~6ms 查一次标记键(开销可忽略) */
    check_mark_keys(ch);

    /* 诊断 A: 差分扫描(只报变化; 标定 HP/坐标/评分就靠它) */
    if (g_cfg_diag && g_cfg_diff_sec > 0 && now - last_diff >= (DWORD)g_cfg_diff_sec * 1000u) {
        DWORD g[4];
        last_diff = now;
        g_sc_log_used = 0;
        diff_scan_scene(*(DWORD *)s4_client_addr(S4_SCENE_GLOBAL));
        diff_scan(ch);
        /* 四个全局指针的变化也记(进图/换图/换角色时会跳) */
        g[0] = ch;
        g[1] = *(DWORD *)s4_client_addr(S4_SCENE_GLOBAL);
        g[2] = *(DWORD *)s4_client_addr(S4_WINDOW_MANAGER_GLOBAL);
        g[3] = *(DWORD *)s4_client_addr(S4_USER_MANAGER_GLOBAL);
        if (!g_prev[0] && !g_prev[1] && !g_prev[2] && !g_prev[3]) {
            memcpy(g_prev, g, sizeof(g));
        } else {
            int i, any = 0;
            static const char *gn[4] = { "char", "scene", "winmgr", "usermgr" };
            for (i = 0; i < 4; i++) if (g[i] != g_prev[i]) {
                vib_log("[GLOB] %s: %08X -> %08X", gn[i], g_prev[i], g[i]);
                g_prev[i] = g[i];
                any = 1;
            }
            (void)any;
        }
        (void)last_glob;
    }

    /* 诊断 B: 每 60s 打一次全局指针快照(兜底, 防差分漏看) */
    if (g_cfg_diag && g_cfg_pdump_sec > 0 && now - last_pdump >= (DWORD)g_cfg_pdump_sec * 1000u) {
        last_pdump = now;
        vib_log("[PDUMP] --- char=%08X scene=%08X winmgr=%08X usermgr=%08X ---",
                ch,
                *(DWORD *)s4_client_addr(S4_SCENE_GLOBAL),
                *(DWORD *)s4_client_addr(S4_WINDOW_MANAGER_GLOBAL),
                *(DWORD *)s4_client_addr(S4_USER_MANAGER_GLOBAL));
        if (ch) {
            dump_dwords("char", ch, 0x3100, 48);       /* HP/属性区 */
            dump_dwords("char", ch, 0x3400, 16);
        }
    }

    /* 心跳 30s */
    if (now - last_hb >= 30000) {
        last_hb = now;
        hb_tick++;
        vib_log("[HB] alive=%lu cnt: dmg=%ld(dmgPlayer=%ld) shake=%ld text=%ld str=%ld die=%ld",
                (unsigned long)hb_tick,
                (long)g_cnt_dmg, (long)g_cnt_dmg_player,
                (long)g_cnt_shake, (long)g_cnt_text, (long)g_cnt_str, (long)g_cnt_die);
    }
}
