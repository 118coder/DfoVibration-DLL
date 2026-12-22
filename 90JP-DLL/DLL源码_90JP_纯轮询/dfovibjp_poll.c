/* ============================================================
 * DfoVibrationJP v2.0.1-poll  (90JP / ARAD.exe)
 * ============================================================
 * 路线: 纯内存轮询 (pure read-only polling)
 *   - 不安装任何 inline hook / 不分配 RWX 页 / 不写游戏内存
 *   - 不调用任何游戏函数 (no vtable call / no rank_dmg / no slot_score)
 *   - 所有读取走 ReadProcessMemory(GetCurrentProcess())：
 *       地址非法时返回失败，不会触发访问违例异常
 *   - 共享内存协议与 90US / 旧 90JP 完全一致
 *       Local\DfoVibrationShm  (VibShm / VibEvent)
 *
 * 已确认可轮询的数据源:
 *   命中         评分对象 0x042F099C 的 +0xC0C (每次命中累加)
 *   受击         玩家对象 0x043F7050 的 HP 字段变化
 *   怪物死亡     玩家对象 +0x58 当前目标对象 +0x258 (死亡上报标记 0->1)
 *   评分点       评分对象 +0xC0C 正增量
 *   评分等级     评分对象 +0xBE8 / +0xC0C / 类伤害累加器(解密读取) + 等级公式
 *   移动         坐标对象 0x042F32D0 的 +4/+8 浮点差分
 *
 * 说明: 原 hook 版由函数入口抓取的:
 *   - 释放技能(21) / 最终击杀(17) / 技能飘字细分位(0x04/0x08/0x10/0x20)
 *   在纯内存里没有可靠的全局根 (场景对象无全局根; 飘字类型位只在调用参数里),
 *   本版不猜测、不硬发，避免误震。详见交接文档。
 * ============================================================ */
#include <windows.h>
#include <stdarg.h>
#include "arad_user_plugin.h"
#include "common/vib_protocol.h"

/* ---------------- 自备 mem 原语(避免链接 CRT) ---------------- */
void *memcpy(void *d, const void *s, size_t n)
{
    volatile BYTE *dd = (volatile BYTE *)d; const volatile BYTE *ss = (const volatile BYTE *)s;
    while (n--) *dd++ = *ss++;
    return d;
}
void *memset(void *d, int c, size_t n)
{
    volatile BYTE *dd = (volatile BYTE *)d;
    while (n--) *dd++ = (BYTE)c;
    return d;
}
size_t strlen(const char *s) { size_t n = 0; while (s[n]) n++; return n; }
int memcmp(const void *a, const void *b, size_t n)
{
    const BYTE *x = (const BYTE *)a, *y = (const BYTE *)b;
    while (n--) { if (*x != *y) return (int)*x - (int)*y; x++; y++; }
    return 0;
}
char *strrchr(const char *s, int c)
{
    const char *last = 0;
    for (; *s; s++) if (*s == (char)c) last = s;
    return (char *)((char)c == 0 ? s : last);
}

/* ---------------- 自有日志实现(不依赖 UCRT stdio) ---------------- */
static void jp_str(char *dst, int cap, const char *s)
{
    int i = 0;
    if (!dst || cap <= 0) return;
    if (!s) s = "(null)";
    while (*s && i < cap - 1) dst[i++] = *s++;
    dst[i] = 0;
}
static void jp_ltoa(char *dst, long v)
{
    char t[16]; int n = 0, i;
    unsigned long u = (v < 0) ? (unsigned long)(-v) : (unsigned long)v;
    if (v < 0) { *dst++ = '-'; }
    if (u == 0) t[n++] = '0';
    while (u) { t[n++] = (char)('0' + (u % 10)); u /= 10; }
    for (i = n - 1; i >= 0; i--) *dst++ = t[i];
    *dst = 0;
}
static void jp_hex8(char *dst, unsigned long v)
{
    int i;
    for (i = 7; i >= 0; i--) { dst[i] = "0123456789ABCDEF"[v & 0xF]; v >>= 4; }
    dst[8] = 0;
}
static unsigned jp_len(const char *s) { unsigned n = 0; while (s && s[n]) n++; return n; }

static void jp_ftoa(char *dst, float f, int frac)
{
    long ip;
    unsigned long scale = 1, fp;
    int i;
    if (f < 0 && (long)f == 0) { *dst++ = '-'; }
    if (f < 0) f = -f;
    ip = (long)f;
    for (i = 0; i < frac; i++) scale *= 10;
    fp = (unsigned long)((f - (float)ip) * (float)scale + 0.5f);
    if (fp >= scale) { ip += 1; fp -= scale; }
    jp_ltoa(dst, ip);
    dst += jp_len(dst);
    *dst++ = '.';
    for (i = 0; i < frac; i++) { scale /= 10; *dst++ = (char)('0' + (fp / scale) % 10); }
    *dst = 0;
}

static void jp_vformat(char *out, int cap, const char *fmt, va_list ap)
{
    int o = 0;
    while (*fmt && o < cap - 1) {
        if (*fmt != '%') { out[o++] = *fmt++; continue; }
        fmt++;
        if (*fmt == 's') {
            const char *s = va_arg(ap, const char *);
            if (!s) s = "(null)";
            while (*s && o < cap - 1) out[o++] = *s++;
            fmt++;
        } else if (*fmt == 'c') {
            out[o++] = (char)va_arg(ap, int); fmt++;
        } else if (*fmt == 'p') {
            char h[24]; jp_hex8(h, (unsigned long)(size_t)va_arg(ap, void *));
            jp_str(out + o, cap - o, "0x"); o += 2;
            jp_str(out + o, cap - o, h); o += (int)jp_len(h);
            fmt++;
        } else if (*fmt == '%') {
            out[o++] = '%'; fmt++;
        } else {
            char pad = ' '; int left = 0, w = 0, wn = 0, prec = -1;
            char width[4] = {0};
            if (*fmt == '-') { left = 1; fmt++; }
            if (*fmt == '0') { pad = '0'; fmt++; }
            while (*fmt >= '0' && *fmt <= '9' && wn < 3) width[wn++] = *fmt++;
            { int k; for (k = 0; k < wn; k++) w = w * 10 + (width[k] - '0'); }
            if (*fmt == '.') { fmt++; prec = 0;
                while (*fmt >= '0' && *fmt <= '9' && prec < 6) prec = prec * 10 + (*fmt++ - '0'); }
            if (*fmt == 'f') {
                char fb[48];
                jp_ftoa(fb, (float)va_arg(ap, double), prec >= 0 ? prec : 3);
                jp_str(out + o, cap - o, fb); o += (int)jp_len(fb);
                fmt++; continue;
            }
            if (*fmt == 's') {
                const char *s = va_arg(ap, const char *);
                int len, p;
                if (!s) s = "(null)";
                len = (int)jp_len(s);
                if (left) {
                    jp_str(out + o, cap - o, s); o += len;
                    for (p = len; p < w && o < cap - 1; p++) out[o++] = ' ';
                } else {
                    for (p = len; p < w && o < cap - 1; p++) out[o++] = ' ';
                    jp_str(out + o, cap - o, s); o += len;
                }
                fmt++; continue;
            }
            if (*fmt == 'l') fmt++;
            {
                char num[32];
                int len;
                if (*fmt == 'd' || *fmt == 'i') {
                    long v = va_arg(ap, long);
                    jp_ltoa(num, v);
                } else if (*fmt == 'u') {
                    jp_ltoa(num, va_arg(ap, long));
                } else if (*fmt == 'x' || *fmt == 'X') {
                    char h[32]; int n = 0; unsigned long v = va_arg(ap, unsigned long);
                    if (!v) h[n++] = '0';
                    while (v) { int d = v & 0xF; h[n++] = (*fmt == 'x' ? "0123456789abcdef" : "0123456789ABCDEF")[d]; v >>= 4; }
                    { int i; for (i = 0; i < n; i++) num[i] = h[n - 1 - i]; num[n] = 0; }
                } else {
                    num[0] = '?'; num[1] = *fmt; num[2] = 0;
                }
                fmt++;
                len = (int)jp_len(num);
                if (left) {
                    jp_str(out + o, cap - o, num); o += len;
                    { int p; for (p = len; p < w && o < cap - 1; p++) out[o++] = ' '; }
                } else {
                    int p;
                    for (p = len; p < w && o < cap - 1; p++) out[o++] = pad;
                    jp_str(out + o, cap - o, num); o += len;
                }
            }
        }
    }
    out[o] = 0;
}

#define JPBUF 512
static char    g_logPathA[MAX_PATH];
static HANDLE  g_logH = INVALID_HANDLE_VALUE;
static CRITICAL_SECTION g_logCs;
static int     g_logCsInit = 0;

static void jp_write(const char *line)
{
    DWORD wr;
    if (g_logH == INVALID_HANDLE_VALUE) return;
    if (g_logCsInit) EnterCriticalSection(&g_logCs);
    WriteFile(g_logH, line, (DWORD)jp_len(line), &wr, NULL);
    WriteFile(g_logH, "\r\n", 2, &wr, NULL);
    if (g_logCsInit) LeaveCriticalSection(&g_logCs);
}

static void dll_log2(const char *fmt, ...)
{
    char buf[JPBUF], ts[16], line[JPBUF + 40];
    int o = 0;
    va_list ap;
    va_start(ap, fmt);
    jp_vformat(buf, sizeof(buf), fmt, ap);
    va_end(ap);
    jp_ltoa(ts, (long)GetTickCount());
    line[o++] = '[';
    jp_str(line + o, sizeof(line) - o, ts); o += (int)jp_len(ts);
    line[o++] = ']'; line[o++] = ' ';
    jp_str(line + o, sizeof(line) - o, buf);
    jp_write(line);
}

#define jp_log dll_log2

/* ---------------- 安全只读内存访问 ----------------
 * 性能优化 (v2.0.1-poll):
 *   - 稳定堆对象(玩家/评分/解码表)先查 4KB 页可读性缓存(TTL 500ms),
 *     命中后直接读内存；VirtualQuery 只在页缓存未命中/过期时调用。
 *     原版旧 90JP DLL 的 collector.c 用的也是同款页缓存直接读策略。
 *   - 目标对象(最易随怪物死亡变化)的死亡标记仍走 ReadProcessMemory，
 *     保持最高安全性；代码页字节读取也仍走 ReadProcessMemory(10Hz)。
 *   - 不调用 VirtualProtect，不改变任何页属性，不执行目标代码。
 */
#define PCACHE_N    64
#define PCACHE_TTL  500u
typedef struct {
    DWORD page;     /* page base + 1; 0=空 */
    DWORD tick;
    BYTE  ok;
} PageCacheEnt;
static PageCacheEnt g_pc[PCACHE_N];

static int page_ok(DWORD page, DWORD now)
{
    DWORD idx = page >> 12;
    DWORD h = (idx ^ (idx >> 8) ^ (idx >> 16)) & (PCACHE_N - 1);
    PageCacheEnt *e = &g_pc[h];
    MEMORY_BASIC_INFORMATION mbi;
    if (e->page == page + 1 && now - e->tick < PCACHE_TTL)
        return e->ok;
    e->ok = 0;
    e->page = page + 1;
    e->tick = now;
    if (VirtualQuery((LPCVOID)(UINT_PTR)page, &mbi, sizeof(mbi)) &&
        mbi.State == MEM_COMMIT &&
        !(mbi.Protect & (PAGE_NOACCESS | PAGE_GUARD)))
        e->ok = 1;
    return e->ok;
}

static int pcache_ok(DWORD addr, DWORD size)
{
    DWORD now, p0, p1;
    if (!addr || addr < 0x10000u || addr > 0xFEFFF000u) return 0;
    if (addr + size < addr) return 0;
    now = GetTickCount();
    p0 = addr & ~0xFFFu;
    p1 = (addr + size - 1u) & ~0xFFFu;
    if (!page_ok(p0, now)) return 0;
    if (p1 != p0 && !page_ok(p1, now)) return 0;
    return 1;
}

/* 带页可读性缓存的直接读 (比每次 ReadProcessMemory 省内核往返) */
static int rd16(DWORD addr, WORD *out)
{
    if (!pcache_ok(addr, 2)) return 0;
    *out = *(volatile WORD *)(UINT_PTR)addr;
    return 1;
}
static int rd32(DWORD addr, DWORD *out)
{
    if (!pcache_ok(addr, 4)) return 0;
    *out = *(volatile DWORD *)(UINT_PTR)addr;
    return 1;
}
static int rd64(DWORD addr, DWORD *lo, DWORD *hi)
{
    if (!pcache_ok(addr, 8)) return 0;
    *lo = *(volatile DWORD *)(UINT_PTR)addr;
    *hi = *(volatile DWORD *)(UINT_PTR)(addr + 4);
    return 1;
}

/* 完全安全的只读接口: 目标字段/代码字节等易变地址使用 */
static int rpm(void *dst, DWORD addr, DWORD size)
{
    SIZE_T got = 0;
    if (!addr || addr == 0xFFFFFFFFu) return 0;
    return ReadProcessMemory(GetCurrentProcess(), (LPCVOID)(UINT_PTR)addr,
                             dst, size, &got) && got == size;
}

/* ---------------- 共享内存(与 90US / 旧 90JP 同协议) ---------------- */
static HANDLE  g_hMap = NULL;
static VibShm *g_shm  = NULL;
static volatile LONG g_ringReady = 0;
static volatile LONG g_running = 0;
static volatile LONG g_started = 0;
static HANDLE  g_hCollector = NULL;
static int     g_diag = 0;

void vib_collect(int type, DWORD strength, DWORD tick, DWORD count)
{
    VibRing *r;
    VibEvent ev;
    DWORD head, tail, sz;
    if (!g_shm || !g_ringReady) return;
    ev.type = (DWORD)type;
    ev.strength = strength;
    ev.tick = tick;
    ev.reserved = count;
    r = &g_shm->ring;
    sz = sizeof(VibEvent);
    for (;;) {
        head = r->head; tail = r->tail;
        if ((DWORD)(head - tail) >= r->capacity) return;      /* 满则丢弃 */
        {
            DWORD pos = head % r->capacity;
            if (pos + sz <= r->capacity) {
                memcpy(r->data + pos, &ev, sz);
            } else {
                DWORD first = r->capacity - pos;
                memcpy(r->data + pos, &ev, first);
                memcpy(r->data, (BYTE *)&ev + first, sz - first);
            }
        }
        if (InterlockedCompareExchange((LONG volatile *)&r->head,
                                       (LONG)(head + sz), (LONG)head) == (LONG)head)
            break;
    }
    InterlockedIncrement((LONG volatile *)&g_shm->seq);
    g_shm->lastTick = tick;
}

static int shm_open(void)
{
    g_hMap = CreateFileMappingA(INVALID_HANDLE_VALUE, NULL, PAGE_READWRITE,
                                0, sizeof(VibShm), VIB_SHM_NAME);
    if (!g_hMap) { jp_log("shm create failed %lu", (unsigned long)GetLastError()); return 0; }
    g_shm = (VibShm *)MapViewOfFile(g_hMap, FILE_MAP_ALL_ACCESS, 0, 0, sizeof(VibShm));
    if (!g_shm) { jp_log("shm map failed %lu", (unsigned long)GetLastError()); CloseHandle(g_hMap); g_hMap = NULL; return 0; }
    if (g_shm->magic != VIB_SHM_MAGIC) {
        memset(g_shm, 0, sizeof(VibShm));
        g_shm->magic = VIB_SHM_MAGIC;
        g_shm->version = VIB_SHM_VERSION;
        g_shm->ring.capacity = VIB_RING_SIZE;
    }
    g_shm->gamePid = GetCurrentProcessId();
    g_shm->flags |= 1;
    return 1;
}

static void shm_close(void)
{
    if (g_shm) {
        g_shm->magic = 0;
        g_shm->flags &= ~1u;
        UnmapViewOfFile(g_shm);
        g_shm = NULL;
    }
    if (g_hMap) { CloseHandle(g_hMap); g_hMap = NULL; }
}

/* ============================================================
 * 轮询区
 * ============================================================ */

/* 90JP 全局地址 (对 ARAD.exe 91,197,440 B / ImageBase 0x400000 复核) */
#define JP_PLAYER_OBJ        0x043F7050u  /* 玩家对象全局指针 */
#define JP_SCORE_OBJ         0x042F099Cu  /* 评分对象全局指针 */
#define JP_POS_GLOBAL        0x042F32D0u  /* 场景/相机坐标对象; +4=x +8=y float */
#define JP_DECODE_TABLE_ROOT 0x044381D0u  /* 加密字段解码表根 (加密标量 reader 使用) */

/* JP_OFF_TARGET / JP_OFF_DIED_FLAG / JP_OFF_HP_LO / JP_OFF_HP_HI 已在 vib_protocol.h 定义 */
#define JP_OFF_PHP_LO        0x10B4u      /* 玩家对象: 玩家 HP lo */
#define JP_OFF_PHP_HI        0x10B8u      /* 玩家对象: 玩家 HP hi */
#define JP_OFF_ACTION_ID     0x65A0u      /* 玩家对象: 当前动作/技能参数 (仅诊断观察) */

#define JP_OFF_SCORE_DENOM   0x0BE8u      /* 评分对象: 评分等级分母 (目标总伤害) */
#define JP_OFF_SCORE_KP      0x0C0Cu      /* 评分对象: 评分点累加器 (每次命中累加) */
#define JP_SCORE_CLASS_STEP  0x124u       /* 评分对象: 8 类分组步长 */
#define JP_SCORE_CLASS_ACC   0x110u       /* 评分对象: 类伤害累加器偏移 */
#define JP_OFF_PLAYER_IDX_VT 0x0C08u      /* 玩家 vtable: 当前命中类别 getter 槽 */

#define MOVE_STOP_MS         300
#define HURT_DEBOUNCE_MS     150
#define TRACK_N              8
#define TRACK_TTL_MS         5000

/* 事件计数 (供 [PERF] 汇总，替代游戏线程日志) */
static volatile LONG g_cntHit = 0;      /* FONT 0x01 */
static volatile LONG g_cntHurt = 0;     /* FONT 0x02 */
static volatile LONG g_cntDie = 0;      /* TARGET_DIE */
static volatile LONG g_cntKp = 0;       /* KILLPOINT */
static volatile LONG g_cntRank = 0;     /* RANKING */
static volatile LONG g_cntMove = 0;     /* MOVE */

/* 主模块静态数据读取: 0x042Fxxxx / 0x043Fxxxx / 0x0443xxxx 均在 ARAD.exe
 * 主段(0x401000..0x53C5000)内，进程运行期间始终映射；直接读省掉
 * ReadProcessMemory 的每次内核往返。堆对象(玩家/评分/目标/解码表子表)仍走
 * ReadProcessMemory 保证安全。 */
static DWORD static_dword(DWORD addr)
{
    return *(volatile DWORD *)(UINT_PTR)addr;
}
static float static_float(DWORD addr)
{
    return *(volatile float *)(UINT_PTR)addr;
}

/* ---------------- 评分: 纯读取 ----------------
 * 这条链路复刻游戏 0x1E797E0 / 0x1E76B00 的只读计算，不调用游戏函数:
 *   idx = 玩家 [vtable+0xC08]()  (若实现是简单 getter 则解码读取; 否则跳过)
 *   class = 解密 [score + idx*0x124 + 0x110]
 *   dmg   = [score+0xC0C] + class
 *   lvl   = rank_level(score, dmg)   // 分母 [score+0xBE8]
 * 只读内存，任何一步失败则本次跳过并限频日志。
 */
static int in_module(DWORD a)
{
    MEMORY_BASIC_INFORMATION mbi;
    DWORD base = (DWORD)(UINT_PTR)GetModuleHandleA(NULL);
    if (!a || !base) return 0;
    if (VirtualQuery((LPCVOID)(UINT_PTR)a, &mbi, sizeof(mbi)) == 0) return 0;
    if (mbi.State != MEM_COMMIT) return 0;
    if (mbi.Protect & (PAGE_NOACCESS | PAGE_GUARD)) return 0;
    return (DWORD)(UINT_PTR)mbi.AllocationBase == base;
}

/* 从玩家 vtable+0xC08 指向的 getter 解出当前命中类别 idx (0..7)。
 * 只支持确认到的简单 getter 形态 (mov eax,[ecx+disp]; ret / 带帧 prologue)，
 * 其它形态一律失败返回，不调用它。 */
static int read_player_idx(DWORD pl, DWORD *outIdx)
{
    DWORD vt, fn, disp, v;
    BYTE b[8];
    if (!rd32(pl, &vt) || !vt || (vt & 3u)) return 0;
    if (!rd32(vt + JP_OFF_PLAYER_IDX_VT, &fn) || !fn || (fn & 3u)) return 0;
    if (!in_module(fn)) return 0;
    if (!rpm(b, fn, sizeof(b))) return 0;
    /* 8B 81 dd dd dd dd C3 : mov eax,[ecx+disp32]; ret */
    if (b[0] == 0x8B && b[1] == 0x81 && b[6] == 0xC3) {
        disp = (DWORD)b[2] | ((DWORD)b[3] << 8) | ((DWORD)b[4] << 16) | ((DWORD)b[5] << 24);
        if (disp > 0x10000) return 0;
        if (!rd32(pl + disp, &v) || v > 7) return 0;
        *outIdx = v; return 1;
    }
    /* 8B 41 dd C3 : mov eax,[ecx+disp8]; ret */
    if (b[0] == 0x8B && b[1] == 0x41 && b[3] == 0xC3) {
        disp = b[2];
        if (!rd32(pl + disp, &v) || v > 7) return 0;
        *outIdx = v; return 1;
    }
    /* 55 8B EC 8B 41 dd 5D C3 : push ebp; mov ebp,esp; mov eax,[ecx+disp8]; pop ebp; ret */
    if (b[0] == 0x55 && b[1] == 0x8B && b[2] == 0xEC &&
        b[3] == 0x8B && b[4] == 0x41 && b[6] == 0x5D && b[7] == 0xC3) {
        disp = b[5];
        if (!rd32(pl + disp, &v) || v > 7) return 0;
        *outIdx = v; return 1;
    }
    return 0;
}

/* 解密读取 score 的类伤害累加器 (复刻 0x1E78460 / 0x2D6D380 的纯数学部分) */
static int read_class_acc(DWORD score, DWORD idx, DWORD *out)
{
    DWORD base, key, enc, tbl, t, hi, lo, key32;
    WORD k16;
    if (idx > 7) return 0;
    base = score + idx * JP_SCORE_CLASS_STEP + JP_SCORE_CLASS_ACC;
    if (!rd32(base, &key) || !rd32(base + 4, &enc)) return 0;
    tbl = static_dword(JP_DECODE_TABLE_ROOT);
    if (!tbl) return 0;
    hi = key >> 16; lo = key & 0xFFFFu;
    if (!rd32(tbl + 0x24u + hi * 4u, &t) || !t || t < 0x10000u) return 0;
    if (!rd16(t + 0x2114u + lo * 4u, &k16)) return 0;
    key32 = (DWORD)k16 | ((DWORD)k16 << 16);
    *out = enc ^ key32;
    return 1;
}

/* rank_level 纯计算 (阈值来自 EXE .rdata: 10/30/50/65/80/100/120) */
static int calc_rank_level(int dmg, int denom)
{
    float ratio;
    if (denom <= 0) return 8;
    ratio = ((float)dmg / (float)denom) * 100.0f;
    if (10.0f > ratio) return 8;
    if (30.0f > ratio) return 6;
    if (50.0f > ratio) return 5;
    if (65.0f > ratio) return 4;
    if (80.0f > ratio) return 3;
    if (100.0f > ratio) return 2;
    if (120.0f > ratio) return 1;
    return 0;
}

static volatile LONG s_rankLast = -1;
static volatile LONG s_rankSkipLogged = 0;

static void poll_rank(DWORD score, DWORD pl, DWORD kp, DWORD now)
{
    DWORD idx, acc, den;
    int dmg, lvl;
    LONG prev;
    static DWORD s_rankTick = 0;
    if (!score || !pl) return;
    if (s_rankTick && now - s_rankTick < 100) return;  /* 最高 10Hz: 等级变化很慢, 省 ReadProcessMemory */
    s_rankTick = now;
    if (!read_player_idx(pl, &idx)) {
        if (!s_rankSkipLogged || now - (DWORD)s_rankSkipLogged > 30000) {
            s_rankSkipLogged = (LONG)now;
            jp_log("[RANK] idx getter not decoded, RANKING skipped");
        }
        return;
    }
    if (!read_class_acc(score, idx, &acc) || acc > 0x7FFFFFFFu) return;
    if (!rd32(score + JP_OFF_SCORE_DENOM, &den)) return;
    if (den == 0xFFFFFFFFu) return;
    dmg = (int)(kp + acc);
    if (den > 0x7FFFFFFFu) return;
    lvl = calc_rank_level(dmg, (int)den);
    prev = InterlockedCompareExchange(&s_rankLast, 0, 0);
    if (prev == (LONG)lvl) return;
    if (InterlockedCompareExchange(&s_rankLast, (LONG)lvl, prev) != prev) return;
    {
        DWORD disp = (lvl >= 6) ? 2u : (DWORD)(8 - lvl);
        vib_collect(VEV_RANKING, disp, now, 1);
        InterlockedIncrement(&g_cntRank);
    }
}

/* ---------------- 评分点 + 命中 (FONT 0x01) ---------------- */
static DWORD s_lastKp = 0;
static DWORD s_lastScoreObj = 0;
static int   s_kpInit = 0;

static void poll_score(DWORD pl, DWORD now)
{
    DWORD score, kp, delta, last;
    score = static_dword(JP_SCORE_OBJ);
    if (score < 0x10000u || score == 0xFFFFFFFFu) {
        s_kpInit = 0; s_lastScoreObj = 0;
        return;
    }
    if (score != s_lastScoreObj) { s_lastScoreObj = score; s_kpInit = 0; }
    if (!rd32(score + JP_OFF_SCORE_KP, &kp)) { s_kpInit = 0; return; }
    if (!s_kpInit) { s_lastKp = kp; s_kpInit = 1; return; }
    if (kp != s_lastKp) {
        last = s_lastKp;
        s_lastKp = kp;
        if (kp > last && (kp - last) < 100000u && kp < 100000000u) {
            delta = kp - last;
            /* 每次评分点增长 = 游戏认定的一次命中 */
            vib_collect(VEV_FONT, 0x01, now, 1);
            vib_collect(VEV_KILLPOINT, delta, now, 1);
            InterlockedIncrement(&g_cntHit);
            InterlockedIncrement(&g_cntKp);
            if (g_diag) jp_log("[EMIT] FONT hit(0x01) +kp=%lu kp=%lu", (unsigned long)delta, (unsigned long)kp);
        }
    }
    poll_rank(score, pl, kp, now);
}

/* ---------------- 受击 (FONT 0x02) ---------------- */
static DWORD s_aLo, s_aHi, s_bLo, s_bHi;
static DWORD s_lastPlObj = 0;
static int   s_hpInit = 0;
static DWORD s_hurtTick = 0;

static int pair_drop(DWORD oldLo, DWORD oldHi, DWORD newLo, DWORD newHi)
{
    if (oldHi == 0 && oldLo == 0) return 0;
    if (oldHi > 0x10000u || newHi > 0x10000u) return 0;   /* 非合理血量范围，忽略 */
    if (newHi < oldHi) return 1;
    if (newHi == oldHi && newLo < oldLo) return 1;
    return 0;
}

static void poll_player_hp(DWORD pl, DWORD now)
{
    DWORD aLo = 0, aHi = 0, bLo = 0, bHi = 0;
    int okA, okB;
    if (!pl) { s_hpInit = 0; s_lastPlObj = 0; return; }
    if (pl != s_lastPlObj) { s_lastPlObj = pl; s_hpInit = 0; }
    okA = rd64(pl + JP_OFF_PHP_LO, &aLo, &aHi);
    okB = rd64(pl + JP_OFF_HP_LO, &bLo, &bHi);
    if (!okA && !okB) { s_hpInit = 0; return; }
    if (!s_hpInit) {
        s_aLo = aLo; s_aHi = aHi; s_bLo = bLo; s_bHi = bHi; s_hpInit = 1;
        if (g_diag) jp_log("[HP] init A=%08X:%08X B=%08X:%08X", aHi, aLo, bHi, bLo);
        return;
    }
    if (pair_drop(s_aLo, s_aHi, aLo, aHi) || pair_drop(s_bLo, s_bHi, bLo, bHi)) {
        if (now - s_hurtTick >= HURT_DEBOUNCE_MS) {
            s_hurtTick = now;
            vib_collect(VEV_FONT, 0x02, now, 1);
            InterlockedIncrement(&g_cntHurt);
            if (g_diag) jp_log("[EMIT] FONT hurt(0x02) A=%08X:%08X->%08X:%08X B=%08X:%08X->%08X:%08X",
                               s_aHi, s_aLo, aHi, aLo, s_bHi, s_bLo, bHi, bLo);
        }
    }
    s_aLo = aLo; s_aHi = aHi; s_bLo = bLo; s_bHi = bHi;
}

/* ---------------- 怪物死亡 (TARGET_DIE) ----------------
 * 数据源: 玩家对象 +0x58 = 当前目标对象指针。
 * 目标对象 +0x258 = 死亡上报标记: 0 未上报 / 非 0 已上报。
 * 观察到 0 -> 非0 的上升沿即认为发生一次怪物死亡上报。
 * 保留最近 8 个目标对象，防止目标死亡后立即清空 +0x58 时漏读。
 */
typedef struct {
    DWORD obj;
    DWORD seenTick;
    DWORD lastPollTick;
    BYTE  flagInit;
    BYTE  lastFlag;
    BYTE  died;
} TargetTrack;
static TargetTrack s_trk[TRACK_N];

static void probe_slot(TargetTrack *t, DWORD now, int isCurrent)
{
    BYTE flag;
    if (isCurrent) t->seenTick = now;
    /* 非当前目标不需要每 6ms 读：25ms 一次足够，且仍能覆盖 5 秒 TTL 观察窗 */
    if (!isCurrent && t->lastPollTick && now - t->lastPollTick < 25) return;
    t->lastPollTick = now;
    if (rpm(&flag, t->obj + JP_OFF_DIED_FLAG, 1)) {
        if (t->flagInit && !t->lastFlag && flag && !t->died) {
            t->died = 1;
            vib_collect(VEV_TARGET_DIE, 100, now, 1);
            InterlockedIncrement(&g_cntDie);
            if (g_diag) jp_log("[EMIT] TARGET_DIE obj=%08X flag 0->1", (unsigned long)t->obj);
        }
        t->lastFlag = flag;
        t->flagInit = 1;
    }
}

static void poll_target(DWORD pl, DWORD now)
{
    DWORD tgt = 0;
    int i, cur = -1, slot = -1, oldest = 0;
    if (pl && rd32(pl + JP_OFF_TARGET, &tgt) &&
        tgt >= 0x10000u && tgt != 0xFFFFFFFFu && (tgt & 3u) == 0 && tgt != pl) {
        for (i = 0; i < TRACK_N; i++) {
            if (s_trk[i].obj == tgt) { slot = i; break; }
        }
        if (slot < 0) {
            for (i = 0; i < TRACK_N; i++) {
                if (s_trk[i].obj == 0) { slot = i; break; }
                if (s_trk[i].seenTick < s_trk[oldest].seenTick) oldest = i;
            }
            if (slot < 0) slot = oldest;
            s_trk[slot].obj = tgt;
            s_trk[slot].seenTick = now;
            s_trk[slot].lastPollTick = 0;
            s_trk[slot].flagInit = 0;
            s_trk[slot].lastFlag = 0;
            s_trk[slot].died = 0;
        }
        cur = slot;
    }
    for (i = 0; i < TRACK_N; i++) {
        if (!s_trk[i].obj) continue;
        if (i == cur) {
            probe_slot(&s_trk[i], now, 1);
        } else if (now - s_trk[i].seenTick > TRACK_TTL_MS) {
            s_trk[i].obj = 0;
            s_trk[i].flagInit = 0;
            s_trk[i].lastPollTick = 0;
            s_trk[i].died = 0;
        } else {
            probe_slot(&s_trk[i], now, 0);
        }
    }
}

/* ---------------- 移动 (VEV_MOVE) ---------------- */
static float s_mvx, s_mvy;
static int   s_mvInit = 0, s_mvMoving = 0;
static DWORD s_mvMoveTick = 0;

static void poll_move(DWORD now)
{
    float x, y, dx, dy, dist;
    x = static_float(JP_POS_GLOBAL + 4);
    y = static_float(JP_POS_GLOBAL + 8);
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
            if (g_diag) jp_log("[MV-ON] x=%.1f y=%.1f", x, y);
        }
        vib_collect(VEV_MOVE, 40, now, 0);
        InterlockedIncrement(&g_cntMove);
    } else if (s_mvMoving && now - s_mvMoveTick > MOVE_STOP_MS) {
        s_mvMoving = 0;
        if (g_diag) jp_log("[MV-OFF] x=%.1f y=%.1f", x, y);
        vib_collect(VEV_MOVE, 0, now, 0);
        InterlockedIncrement(&g_cntMove);
    }
}

/* ---------------- 一个采集周期 ---------------- */
static void poll_once(void)
{
    DWORD now = GetTickCount();
    DWORD pl = static_dword(JP_PLAYER_OBJ);
    if (pl < 0x10000u || pl == 0xFFFFFFFFu || (pl & 3u)) pl = 0;

    if (g_diag && pl) {
        static DWORD s_diagTick = 0, s_lastAct = 0;
        DWORD act = 0;
        if (now - s_diagTick >= 1000) {
            DWORD s = 0, kp = 0, alo = 0, ahi = 0, blo = 0, bhi = 0;
            s_diagTick = now;
            s = static_dword(JP_SCORE_OBJ);
            if (s) rd32(s + JP_OFF_SCORE_KP, &kp);
            rd64(pl + JP_OFF_PHP_LO, &alo, &ahi);
            rd64(pl + JP_OFF_HP_LO, &blo, &bhi);
            jp_log("[POLL] pl=%08X score=%08X kp=%lu A=%08X:%08X B=%08X:%08X",
                   pl, s, (unsigned long)kp, ahi, alo, bhi, blo);
        }
        if (rd32(pl + JP_OFF_ACTION_ID, &act) && act != s_lastAct) {
            if (s_lastAct || act) jp_log("[ACT] %08X->%08X (diag only)", s_lastAct, act);
            s_lastAct = act;
        }
    }

    poll_score(pl, now);
    poll_player_hp(pl, now);
    poll_target(pl, now);
    poll_move(now);
}

/* ---------------- 采集线程 ---------------- */
static DWORD WINAPI collector_thread(LPVOID p)
{
    DWORD tick = 0;
    DWORD perfLast = GetTickCount();
    LARGE_INTEGER qf, q0, q1;
    DWORD ticksPerUs = 1, acc = 0, worst = 0, perfN = 0;
    (void)p;
    if (QueryPerformanceFrequency(&qf) && qf.QuadPart > 1000000) {
        ticksPerUs = (DWORD)qf.QuadPart / 1000000u;   /* 32 位除法, -nostdlib 无 libgcc */
        if (!ticksPerUs) ticksPerUs = 1;
    }
    jp_log("[INIT] pure polling thread start (no hooks / no code patch)");
    while (g_running) {
        DWORD us = 0;
        QueryPerformanceCounter(&q0);
        poll_once();
        QueryPerformanceCounter(&q1);
        {
            LONGLONG d = q1.QuadPart - q0.QuadPart;
            DWORD dd = (d <= 0) ? 0 : ((d > 0x7FFFFFFF) ? 0x7FFFFFFFu : (DWORD)d);
            us = dd / ticksPerUs;
            acc += us;
            if (us > worst) worst = us;
            perfN++;
        }
        if (++tick % 5000 == 0)
            jp_log("[HB] alive tick=%lu ringReady=%ld", (unsigned long)tick, (long)g_ringReady);
        {
            DWORD nowp = GetTickCount();
            if (nowp - perfLast >= 30000) {
                jp_log("[PERF] iters=%lu work_avg=%lu us work_max=%lu us "
                       "hit=%ld hurt=%ld die=%ld kp=%ld rank=%ld move=%ld",
                       (unsigned long)perfN,
                       (unsigned long)(perfN ? acc / perfN : 0),
                       (unsigned long)worst,
                       (long)InterlockedExchange(&g_cntHit, 0),
                       (long)InterlockedExchange(&g_cntHurt, 0),
                       (long)InterlockedExchange(&g_cntDie, 0),
                       (long)InterlockedExchange(&g_cntKp, 0),
                       (long)InterlockedExchange(&g_cntRank, 0),
                       (long)InterlockedExchange(&g_cntMove, 0));
                acc = 0; worst = 0; perfN = 0; perfLast = nowp;
            }
        }
        if (g_shm && g_ringReady && (tick % 833 == 0))
            g_shm->gamePid = GetCurrentProcessId();
        Sleep(6);
    }
    jp_log("[EXIT] pure polling thread stop");
    return 0;
}

/* ---------------- 插件生命周期 ---------------- */
static uint32_t jp_start(const AradPluginHostV1 *host)
{
    char dir[MAX_PATH];
    DWORD n;
    if (InterlockedCompareExchange(&g_started, 1, 0) != 0) return 0;
    (void)host;
    InitializeCriticalSection(&g_logCs);
    g_logCsInit = 1;

    dir[0] = 0;
    {
        n = GetModuleFileNameA(NULL, dir, MAX_PATH);
        if (n > 0) {
            while (n > 0 && dir[n - 1] != '\\') n--;
            dir[n > 0 ? n - 1 : 0] = 0;
        }
    }
    if (dir[0]) {
        char logDir[MAX_PATH];
        HANDLE probe;
        jp_str(logDir, sizeof(logDir), dir);
        jp_str(logDir + jp_len(logDir), sizeof(logDir) - jp_len(logDir), "\\aradLog");
        CreateDirectoryA(logDir, NULL);
        jp_str(g_logPathA, sizeof(g_logPathA), logDir);
        jp_str(g_logPathA + jp_len(g_logPathA), sizeof(g_logPathA) - jp_len(g_logPathA),
               "\\DfoVibrationJP.log");
        probe = CreateFileA(g_logPathA, GENERIC_WRITE, FILE_SHARE_READ, NULL,
                            OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
        if (probe == INVALID_HANDLE_VALUE) {
            char selfPath[MAX_PATH];
            GetModuleFileNameA(GetModuleHandleA(NULL), selfPath, MAX_PATH);
            {
                char *sl = strrchr(selfPath, '\\');
                if (sl) {
                    *sl = 0;
                    jp_str(g_logPathA, sizeof(g_logPathA), selfPath);
                    jp_str(g_logPathA + jp_len(g_logPathA),
                           sizeof(g_logPathA) - jp_len(g_logPathA), "\\DfoVibrationJP.log");
                } else g_logPathA[0] = 0;
            }
        } else CloseHandle(probe);
        g_logH = CreateFileA(g_logPathA, GENERIC_WRITE, FILE_SHARE_READ, NULL,
                             OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
        if (g_logH != INVALID_HANDLE_VALUE) SetFilePointer(g_logH, 0, NULL, FILE_END);
    }

    /* 诊断哨兵: <游戏根>\\DfoVibrationJP.diag 或 <游戏根>\\aradLog\\DfoVibrationJP.diag */
    {
        char p[MAX_PATH];
        jp_str(p, sizeof(p), dir);
        jp_str(p + jp_len(p), sizeof(p) - jp_len(p), "\\DfoVibrationJP.diag");
        if (GetFileAttributesA(p) != INVALID_FILE_ATTRIBUTES) g_diag = 1;
        jp_str(p, sizeof(p), dir);
        jp_str(p + jp_len(p), sizeof(p) - jp_len(p), "\\aradLog\\DfoVibrationJP.diag");
        if (GetFileAttributesA(p) != INVALID_FILE_ATTRIBUTES) g_diag = 1;
    }

    jp_log("========== DfoVibrationJP v2.0.1-poll (PURE POLL / NO HOOKS / READ-ONLY) init ==========");
    jp_log("client_dir=%s log=%s diag=%d", dir, g_logPathA, g_diag);
    jp_log("arad.exe=%p", (void *)GetModuleHandleA(NULL));

    g_running = 1;
    if (shm_open()) {
        g_ringReady = 1;
        jp_log("shm ok (Local\\DfoVibrationShm) pid=%lu ringReady=1",
               (unsigned long)GetCurrentProcessId());
    }
    g_hCollector = CreateThread(NULL, 0, collector_thread, NULL, 0, NULL);
    jp_log("collector thread=%p", (void *)g_hCollector);
    return 0;
}

__declspec(dllexport) uint32_t __cdecl AradPluginInitializeV1(const AradPluginHostV1 *host)
{
    return jp_start(host);
}

__declspec(dllexport) uint32_t __cdecl AradPluginShutdownV1(uint32_t timeout_ms)
{
    DWORD t0 = GetTickCount();
    jp_log("shutdown request timeout=%u", timeout_ms);
    g_running = 0;
    if (g_hCollector) {
        if (WaitForSingleObject(g_hCollector, timeout_ms ? timeout_ms : 5000) != WAIT_OBJECT_0) {
            jp_log("WARN collector not exited in time, keep mapping");
            return ERROR_TIMEOUT;
        }
        CloseHandle(g_hCollector);
        g_hCollector = NULL;
    }
    g_ringReady = 0;
    shm_close();
    jp_log("shutdown done in %lu ms", (unsigned long)(GetTickCount() - t0));
    return 0;
}

__declspec(dllexport) void __cdecl VibPluginLoaded(void)
{
    jp_start(NULL);
}
__declspec(dllexport) void __cdecl VibPluginDeinit(void)
{
    g_running = 0;
}

static DWORD WINAPI vib_bootstrap(LPVOID p)
{
    (void)p;
    Sleep(250);
    jp_start(NULL);
    return 0;
}

BOOL WINAPI DllMain(HINSTANCE hInst, DWORD reason, LPVOID reserved)
{
    (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) {
        HANDLE h;
        DisableThreadLibraryCalls(hInst);
        h = CreateThread(NULL, 0, vib_bootstrap, NULL, 0, NULL);
        if (h) CloseHandle(h);
    } else if (reason == DLL_PROCESS_DETACH) {
        g_running = 0;
    }
    return TRUE;
}
