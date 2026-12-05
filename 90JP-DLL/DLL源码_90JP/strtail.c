/* ============================================================
 * v0.9h dstr 明文嗅探 (strtail.c) — 纯离线复刻解密版
 * ============================================================
 * 原理: 90JP 的 dstr 文本(含 img 路径/评分文字)全部运行时解密。
 *   解密入口 0x02D6BE00 (unwrap): word[0]==0x2CA1 → 明文 = +4;
 *   否则调 0x02D6BCD0 → 0x2D6B7A0 核心循环(算法已从 90JP 反汇编
 *   逐字节确认, 与 90CN 90US 记录一致):
 *     v7  = byte[enc+1] & 0xFE
 *     len = 2 * (word[enc+1] ^ (v7 | (v7<<7)))       // n2=2
 *     key = v7 | 0x9A714CA0
 *     dword 循环: out = key ^ dword; key = (out + 0x1003F*key)
 *     余数字节:   out = key ^ byte;  key = (out + 0x107*key)
 *   hook unwrap 入口(6 字节序言) 记录 enc → 冲刷线程里【纯 C 解密】
 *   (不再调游戏函数, 零副作用, 不碰游戏锁/分配器) → 关键字过滤 → [STR]。
 * ============================================================ */
#include <windows.h>
#include "probejp.h"
#include "memprims.h"

extern void dll_log2(const char *fmt, ...);

#define STR_UNWRAP_ADDR   0x02D6BE00UL
#define STR_HOOK_LEN      6            /* 55 8B EC 8B 45 08 */

typedef struct {
    volatile LONG n;
    DWORD enc[32];
    DWORD ret[32];
} StrCap;
static StrCap g_strcap;
static volatile LONG g_strHead = 0;
void *vib_stramp = 0;

void __cdecl vib_str_capture(DWORD enc, DWORD retaddr)
{
    if (!enc) return;
    {
        LONG h = InterlockedIncrement(&g_strHead) - 1;
        g_strcap.enc[h & 31] = enc;
        g_strcap.ret[h & 31] = retaddr;
    }
}

/* ---- 90JP dstr 解密(离线复刻, 只读源) ----
 * 返回: 明文 wide 缓冲(调用方提供); 长度(字符数)。失败返回 0。
 * 已知 enc 类型: [0] word magic(0x2CA1=明文) / [1] 长度+key低字节 / [2..3] 长度种子
 */
static int dstr_decrypt(const BYTE *enc, unsigned short *out, int outCap)
{
    unsigned v7;
    unsigned len;
    unsigned key;
    unsigned i;
    if (!enc) return 0;
    if (*(const unsigned short *)enc == 0x2CA1) {
        /* 明文: +4 起 wide, 长度由 word[+2]? 直接用 0 扫描 */
        const unsigned short *w = (const unsigned short *)(enc + 4);
        int n = 0;
        while (n < outCap - 1 && w[n]) { out[n] = w[n]; n++; }
        out[n] = 0;
        return n;
    }
    v7 = (unsigned)(enc[1] & 0xFE);
    len = (unsigned)(*(const unsigned short *)(enc + 1)) ^ (v7 | (v7 << 7));
    len *= 2;                            /* n2 = 2 → 字节数 */
    key = v7 | 0x9A714CA0u;
    if (len > (unsigned)outCap * 2) len = (unsigned)outCap * 2;
    {
        unsigned nD = len >> 2;
        unsigned rem = len & 3;
        const unsigned *src = (const unsigned *)(enc + 4);
        unsigned *dst = (unsigned *)out;
        for (i = 0; i < nD; i++) {
            unsigned d = src[i] ^ key;
            key = d + 0x1003Fu * key;
            dst[i] = d;
        }
        {
            const BYTE *bs = (const BYTE *)(enc + 4) + (nD << 2);
            BYTE *bd = (BYTE *)out + (nD << 2);
            for (i = 0; i < rem; i++) {
                BYTE b = (BYTE)(bs[i] ^ (BYTE)key);
                key = (unsigned)b + 0x107u * key;
                bd[i] = b;
            }
        }
    }
    /* 明文是 UTF-16LE 宽字符: 终止由 len 保证; 保险起见按 0 截断 */
    {
        int n = (int)(len / 2);
        if (n > outCap - 1) n = outCap - 1;
        out[n] = 0;
        while (n > 0 && out[n-1] == 0) n--;
        return n;
    }
}

/* 关键字过滤(对 ASCII 投影串) */
static const char *const s_keys[] = {
    ".img", "sprite", "rank", "combo", "score", "damage", "damagefont",
    "effect", "number", "font", "\xe8\xaf\x84\xe5\x88\x86",   /* 评分 */
    "\xe6\x9a\xb4\xe5\x87\xbb", "\xe7\xa0\xb4\xe6\x8b\x9b",   /* 暴击 破招 */
    "\xe8\x83\x8c\xe5\x87\xbb", "\xe8\xbf\x9e\xe5\x87\xbb",   /* 背击 连击 */
    "\xe8\xa9\x95\xe4\xbe\xa1", "\xe8\xa9\x95\xe4\xBE\xa1",   /* 評価(jp) */
    "\xe8\xa9\x95\xe4\xa1\xa1",
};
static int str_match(const char *s)
{
    int i;
    for (i = 0; i < (int)(sizeof(s_keys)/sizeof(s_keys[0])); i++) {
        const char *k = s_keys[i];
        const char *p = s;
        while (*p) {
            const char *a = p, *b = k;
            while (*a && *b && *a == *b) { a++; b++; }
            if (!*b) return 1;
            p++;
        }
    }
    return 0;
}

/* 冲刷(collector 线程) */
void str_flush(void)
{
    LONG cnt = InterlockedExchange(&g_strcap.n, 0);
    LONG head = g_strHead;
    LONG i;
    static DWORD s_seen[256];
    static int s_seenN = 0;
    static int s_hitShown = 0;
    if (cnt <= 0) return;
    {
        LONG n = cnt > 32 ? 32 : cnt;
        if (s_hitShown > 200) return;      /* 日志防爆 */
        for (i = 0; i < n; i++) {
            LONG idx = (head - 1 - i) & 31;
            DWORD enc = g_strcap.enc[idx];
            DWORD ret = g_strcap.ret[idx];
            unsigned short wide[160];
            char ascii[160];
            int k, dup = 0, j;
            for (j = 0; j < s_seenN; j++)
                if (s_seen[j] == enc) { dup = 1; break; }
            if (dup) continue;
            if (s_seenN < 256) s_seen[s_seenN++] = enc;
            else { memcpy(s_seen, s_seen+1, sizeof(DWORD)*255); s_seen[255] = enc; }
            if (!dstr_decrypt((const BYTE *)enc, wide, 150)) continue;
            for (k = 0; k < 150 && wide[k]; k++)
                ascii[k] = (wide[k] >= 0x20 && wide[k] < 0x7f) ? (char)wide[k] : '?';
            ascii[k] = 0;
            if (str_match(ascii)) {
                s_hitShown++;
                dll_log2("[STR] ret=%08X len=%d text=\"%s\"", ret, k, ascii);
            }
        }
    }
}

static BYTE g_strOrig[STR_HOOK_LEN];
static int  g_strInstalled;

/* 安装 hook */
int str_install(void)
{
    BYTE *p = (BYTE *)STR_UNWRAP_ADDR;
    static const BYTE sig[STR_HOOK_LEN] = { 0x55, 0x8B, 0xEC, 0x8B, 0x45, 0x08 };
    MEMORY_BASIC_INFORMATION mbi;
    BYTE *t;
    DWORD old;
    extern void vib_strstub(void);

    if (VirtualQuery(p, &mbi, sizeof(mbi)) == 0 ||
        mbi.State != MEM_COMMIT ||
        !(mbi.Protect & (PAGE_EXECUTE | PAGE_EXECUTE_READ |
                         PAGE_EXECUTE_READWRITE | PAGE_EXECUTE_WRITECOPY))) {
        dll_log2("[STR] unwrap 页不可执行, skip");
        return 0;
    }
    if (memcmp(p, sig, STR_HOOK_LEN) != 0) {
        dll_log2("[STR] unwrap sig mismatch REFUSE");
        return 0;
    }
    t = (BYTE *)VirtualAlloc(NULL, 64, MEM_COMMIT | MEM_RESERVE,
                             PAGE_EXECUTE_READWRITE);
    if (!t) { dll_log2("[STR] tramp alloc fail"); return 0; }
    memcpy(t, p, STR_HOOK_LEN);
    t[STR_HOOK_LEN] = 0xE9;
    *(DWORD *)(t + STR_HOOK_LEN + 1) =
        (STR_UNWRAP_ADDR + STR_HOOK_LEN) - (DWORD)(t + STR_HOOK_LEN + 5);
    vib_stramp = t;

    if (!VirtualProtect(p, STR_HOOK_LEN + 2, PAGE_EXECUTE_READWRITE, &old)) {
        dll_log2("[STR] VirtualProtect fail"); return 0;
    }
    p[0] = 0xE9;
    *(DWORD *)(p + 1) = (DWORD)vib_strstub - STR_UNWRAP_ADDR - 5;
    if (p[0] != 0xE9) {
        memcpy(p, (void *)sig, STR_HOOK_LEN);
        VirtualProtect(p, STR_HOOK_LEN + 2, old, &old);
        dll_log2("[STR] 写后校验失败, 还原");
        return 0;
    }
    VirtualProtect(p, STR_HOOK_LEN + 2, old, &old);
    memcpy(g_strOrig, sig, STR_HOOK_LEN);   /* v0.9s: 保存原字节供卸载 */
    g_strInstalled = 1;
    dll_log2("[STR] unwrap hook @0x%08X OK (hookLen=%d)", STR_UNWRAP_ADDR, STR_HOOK_LEN);
    return 1;
}

/* 卸载: 还原 unwrap 入口(v0.9s 关机悬空修复) */
void str_uninstall(void)
{
    BYTE *p = (BYTE *)STR_UNWRAP_ADDR;
    DWORD old;
    if (!g_strInstalled) return;
    if (p[0] != 0xE9) return;   /* 已被别人覆盖, 不动 */
    if (!VirtualProtect(p, STR_HOOK_LEN + 2, PAGE_EXECUTE_READWRITE, &old)) return;
    memcpy(p, g_strOrig, STR_HOOK_LEN);
    VirtualProtect(p, STR_HOOK_LEN + 2, old, &old);
    g_strInstalled = 0;
    dll_log2("[STR] unwrap hook restored");
}
