/* ============================================================
 * 90JP (ARAD.exe) 手柄震动采集插件  v0.9d 全静音标定版
 * ============================================================
 * 挂载: 客户端 arad-extend-dll\<子目录>\DfoVibrationJP.dll
 *       桥 (arad_client_bridge.dll) 扫描加载后调用
 *         AradPluginInitializeV1(host)  /  AradPluginShutdownV1(timeout)
 *
 * 本版定位: 【标定版】
 *   90JP 与 90US 相近但地址未验证。本版把"候选地址 → 实测是否命中"
 *   这一步做成可观测的:
 *     - 不 hook 游戏任何代码(只读轮询)
 *     - 标定完成前不发震动事件(仅日志), 避免错误地址导致乱震/崩溃
 *     - 每个候选地址打 [ANCHOR]/[PROBE]/[SCAN] 日志
 *   标定完成后改 anchors.h 并打开 g_emit, 即成为正式采集 DLL。
 *
 * 共享内存协议与 90US 完全一致(Local\DfoVibrationShm), 宿主 SorahkDFO
 * 不需要任何改动即可消费。
 * ============================================================ */
#include <windows.h>
#include <stdarg.h>
#include "arad_user_plugin.h"
#include "anchors.h"
#include "common/vib_protocol.h"
#include "memprims.h"
/* 自备 mem 原语(避免链接 CRT) */
void *memcpy(void *d, const void *s, size_t n)
{
    BYTE *dd = (BYTE *)d; const BYTE *ss = (const BYTE *)s;
    while (n--) *dd++ = *ss++;
    return d;
}
void *memset(void *d, int c, size_t n)
{
    BYTE *dd = (BYTE *)d;
    while (n--) *dd++ = (BYTE)c;
    return d;
}
size_t strlen(const char *s) { size_t n = 0; while (s[n]) n++; return n; }
char *strrchr(const char *s, int c)
{
    const char *last = 0;
    for (; *s; s++) if (*s == (char)c) last = s;
    return (char *)((char)c == 0 ? s : last);
}
int memcmp(const void *a, const void *b, size_t n)
{
    const BYTE *x = (const BYTE *)a, *y = (const BYTE *)b;
    while (n--) { if (*x != *y) return (int)*x - (int)*y; x++; y++; }
    return 0;
}


/* ---------------- 自有日志实现(不依赖 UCRT stdio) ----------------
 * 客户端现有插件(AradEnemyHpPercent 等)也只依赖 KERNEL32 + USER32,
 * 说明 ARAD 生态的惯例是不引入 UCRT/MSVCRT —— 我们自己拼字符串,
 * 走 WriteFile, 保证插件在只加载自己模块时也能运行(教程: 不加载其他模块)。 */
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

#define JPBUF 512
static const AradPluginHostV1 *g_host = NULL;
static char    g_logPathA[MAX_PATH];
static HANDLE  g_logH = INVALID_HANDLE_VALUE;
static CRITICAL_SECTION g_logCs;
static int     g_logCsInit = 0;

static unsigned jp_len(const char *s) { unsigned n = 0; while (s && s[n]) n++; return n; }

static void jp_write(const char *line)
{
    DWORD wr;
    if (g_logH == INVALID_HANDLE_VALUE) return;
    if (g_logCsInit) EnterCriticalSection(&g_logCs);
    WriteFile(g_logH, line, (DWORD)jp_len(line), &wr, NULL);
    WriteFile(g_logH, "\r\n", 2, &wr, NULL);
    if (g_logCsInit) LeaveCriticalSection(&g_logCs);
}

/* v1.2.3 ★崩溃修复: 安全字符串指针检查 —— jp_vformat 的 %s 之前只挡 NULL,
 * 挡不住无效非零指针(如 0xFFFFFFFF)。官方插件加载路径(LoadLibraryExW →
 * AradPluginInitializeV1)下实测触发: 异常 0xC0000005 @ rva 0x2BCC,
 * ecx=0xFFFFFFFF, `movzx edx,[ecx]` 解引用崩溃(见 client-35440-exceptions)。
 * 这里用 VirtualQuery 判页可读(不触页): 不可读则当 "(bad)" 处理。 */
static int jp_ptr_ok(const void *p)
{
    MEMORY_BASIC_INFORMATION mbi;
    DWORD a = (DWORD)(size_t)p;
    if (!a || a == 0xFFFFFFFFu) return 0;           /* NULL / -1 哨兵 */
    if (a < 0x10000u) return 0;                      /* 低地址保护页 */
    if (VirtualQuery(p, &mbi, sizeof(mbi)) == 0) return 0;
    if (mbi.State != MEM_COMMIT) return 0;
    if (mbi.Protect & (PAGE_NOACCESS | PAGE_GUARD)) return 0;
    return 1;
}

/* 浮点 -> "int.frac"(frac 取 N 位, 默认1位); 不引入 CRT */
static void jp_ftoa(char *dst, float f, int frac)
{
    long ip = (long)f;
    unsigned long scale = 1, fp;
    int i;
    if (f < 0 && ip == 0) { *dst++ = '-'; }          /* -0.x */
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

/* 格式化器: 只支持本项目用到的 %s %d %ld %u %lu %x %08X %p %c %f %.Nf %%
 * (不引入 UCRT printf, 保持 KERNEL32 单依赖) */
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
            /* 可选 '-' 左对齐 + '0' 填充 + 宽度 + '.'精度; 后接 s/d/i/u/x/X/f */
            char pad = ' '; int left = 0, w = 0, wn = 0, prec = -1;
            char width[4] = {0};
            if (*fmt == '-') { left = 1; fmt++; }
            if (*fmt == '0') { pad = '0'; fmt++; }
            while (*fmt >= '0' && *fmt <= '9' && wn < 3) width[wn++] = *fmt++;
            { int k; for (k = 0; k < wn; k++) w = w * 10 + (width[k] - '0'); }
            if (*fmt == '.') {                          /* 精度(浮点小数位) */
                fmt++; prec = 0;
                while (*fmt >= '0' && *fmt <= '9' && prec < 6)
                    prec = prec * 10 + (*fmt++ - '0');
            }
            if (*fmt == 'f') {
                char fb[48];
                jp_ftoa(fb, (float)va_arg(ap, double), prec >= 0 ? prec : 3);
                jp_str(out + o, cap - o, fb); o += (int)jp_len(fb);
                fmt++;
                continue;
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
                fmt++;
                continue;
            }

            if (*fmt == 'l') fmt++;                     /* 长度修饰: 32 位下同 int */
            {
                char num[32];
                int len;
                if (*fmt == 'd' || *fmt == 'i') {
                    long v = va_arg(ap, long);
                    if (v < 0 && pad == '0' && !left) {
                        int n;
                        jp_ltoa(num, -v);
                        n = (int)jp_len(num);
                        out[o++] = '-';
                        for (n = n + 1; n < w && o < cap - 1; n++) out[o++] = '0';
                        jp_str(out + o, cap - o, num); o += (int)jp_len(num);
                        fmt++;
                        continue;
                    }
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

/* 兼容 90US 源码里的日志宏名。
 * ★v0.9d: 加 GetTickCount 前缀 [tick] —— 此前 [P]/[MV]/[F] 行无时间戳,
 * 无法与宿主 SorahkDFO_vib.log 的 [INJ]/[STORM] 对时序 (狂震复盘的主要障碍)。 */
void dll_log2(const char *fmt, ...)
{
    char buf[JPBUF], pre[20], line[JPBUF + 24];
    char ts[16];
    va_list ap;
    va_start(ap, fmt);
    jp_vformat(buf, sizeof(buf), fmt, ap);
    va_end(ap);
    jp_ltoa(ts, (long)GetTickCount());
    jp_str(pre, sizeof(pre), "[");
    jp_str(pre + 1, sizeof(pre) - 1, ts);
    jp_str(pre + 1 + jp_len(ts), sizeof(pre) - 1 - jp_len(ts), "] ");
    jp_str(line, sizeof(line), pre);
    jp_str(line + jp_len(pre), sizeof(line) - jp_len(pre), buf);
    jp_write(line);
    /* ★v1.2.4: 不调用 host->log —— 官方扩展(AradRapidFire/AradMonsterHaren)
     * 二进制内无 "log" 字样 = 官方用法从不用宿主日志回调; 实测官方加载时
     * 该回调在极早期未就绪 → 调用即崩(0xC0000005)。自有文件日志已完整。 */
}

/* 带时间戳的写日志(插件自有日志文件) */
static void jp_log(const char *fmt, ...)
{
    char buf[JPBUF], pre[32], ts[16];
    va_list ap;
    va_start(ap, fmt);
    jp_vformat(buf, sizeof(buf), fmt, ap);
    va_end(ap);
    jp_ltoa(ts, (long)GetTickCount());
    jp_str(pre, sizeof(pre), "[");
    jp_str(pre + 1, sizeof(pre) - 1, ts);
    jp_str(pre + 1 + jp_len(ts), sizeof(pre) - 1 - jp_len(ts), "] ");
    {
        char line[JPBUF + 40];
        jp_str(line, sizeof(line), pre);
        jp_str(line + jp_len(pre), sizeof(line) - jp_len(pre), buf);
        jp_write(line);
    }
    /* ★v1.2.4: 不调用 host->log —— 官方扩展(AradRapidFire/AradMonsterHaren)
     * 二进制内无 "log" 字样 = 官方用法从不用宿主日志回调; 实测官方加载时
     * 该回调在极早期未就绪 → 调用即崩(0xC0000005)。自有文件日志已完整。 */
}

/* ---------------- 共享内存(与 90US 同协议) ---------------- */
static HANDLE  g_hMap = NULL;
static VibShm *g_shm  = NULL;
static volatile LONG g_ringReady = 0;
static volatile LONG g_running = 0;
static volatile LONG g_started = 0;
static HANDLE  g_hCollector = NULL;

extern void collector_poll(void);
extern void collector_set_emit(int on);
extern void anchors_init(void);
extern void probe_install(void);
extern void probe_uninstall(void);
extern void probe_flush(void);
extern int  g_jp_diag;    /* ★v1.9.0: 标定诊断总开关(probejp.c 定义) */

void vib_collect(int type, DWORD strength, DWORD tick, DWORD count)
{
    VibRing *r;
    VibEvent ev;
    DWORD head, tail, sz;
    (void)count;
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
    /* ★v1.0.1 对齐 90US shm_open(逐行照抄 90US 语义):
     * 只有 magic 无效(全新块)才初始化; 附着到宿主已持有的旧块时【绝不动 head/tail】
     * —— 宿主的消费位置(tail)在共享内存里连续, 跨游戏会话无缝续读。
     * 旧写法每次清 0, 宿主 ring_ok 校验(head-tail>capacity)全跳过 → 事件全丢。 */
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

/* ---------------- 采集线程 ----------------
 * ★v1.9.0: 本工程是 -nostdlib 构建(只依赖 KERNEL32), **不能用 64 位除法**
 *   (会拉 __divdi3 → 链接失败)。故 [PERF] 的耗时换算全部走 32 位数学:
 *   Windows 的 QPC 频率恒 < 2^32(实测 10MHz / 3.58MHz), 先降到 DWORD 再除。 */
static DWORD WINAPI collector_thread(LPVOID p)
{
    DWORD tick = 0;
    LARGE_INTEGER qf, q0, q1;
    DWORD ticksPerUs = 1;
    DWORD acc = 0, worst = 0, perfN = 0, perfLast = 0;
    (void)p;
    /* 探针 hook 逐个错峰安装(每 ~150ms 一个): 万一某个地址有问题,
     * 日志能精确指出"最后安装的是哪个", 且已装的先还原再退, 不至于全崩 */
    probe_install();
    if (QueryPerformanceFrequency(&qf) && qf.QuadPart > 1000000) {
        ticksPerUs = (DWORD)qf.QuadPart / 1000000u;   /* 32 位除法, 无 libgcc 依赖 */
        if (!ticksPerUs) ticksPerUs = 1;
    }
    perfLast = GetTickCount();
    while (g_running) {
        DWORD us = 0;
        QueryPerformanceCounter(&q0);
        collector_poll();
        probe_flush();
        /* ★★v1.9.0 [PERF] 自测: 每 30s 打一行本轮**实际工作耗时**。
         * 这是"卡顿是不是 DLL 造成的"的可验证证据 —— 工作耗时若稳定在几十~
         * 几百微秒, 就说明这条 6ms 线程没有在抢 CPU; max 是停顿/峰值探测。 */
        QueryPerformanceCounter(&q1);
        {
            LONGLONG d = q1.QuadPart - q0.QuadPart;
            DWORD dd = (d <= 0) ? 0 : ((d > 0x7FFFFFFF) ? 0x7FFFFFFFu : (DWORD)d);
            us = dd / ticksPerUs;
            acc += us;
            if (us > worst) worst = us;
            perfN++;
        }
        /* 每 30s 打一次心跳, 便于确认插件在跑 */
        if (++tick % 5000 == 0)
            jp_log("[HB] alive tick=%lu ringReady=%ld", tick, (long)g_ringReady);
        {
            DWORD nowp = GetTickCount();
            if (nowp - perfLast >= 30000) {
                /* ★v1.9.3: 带上三个"钩子侧发射"的计数增量 —— 它们**代替**了原先
                 * 在 hook 内(游戏线程)打的 [EMIT] 日志, 既保住可观测性
                 * ("这一路到底有没有发"), 又让游戏线程零 WriteFile。
                 * 判读: 打怪/杀怪/放技能时这三个数应随操作增长; 全 0 = 该路没触发。 */
                extern volatile LONG g_emitKill, g_emitTgtDie, g_emitFinalKill;
                jp_log("[PERF] iters=%lu work_avg=%lu us work_max=%lu us diag=%d "
                       "emit KILL=%ld TGTDIE=%ld FINALKILL=%ld",
                       (unsigned long)perfN,
                       (unsigned long)(perfN ? acc / perfN : 0),
                       (unsigned long)worst, g_jp_diag,
                       (long)InterlockedExchange((LONG volatile *)&g_emitKill, 0),
                       (long)InterlockedExchange((LONG volatile *)&g_emitTgtDie, 0),
                       (long)InterlockedExchange((LONG volatile *)&g_emitFinalKill, 0));
                acc = 0; worst = 0; perfN = 0; perfLast = nowp;
            }
        }
        /* ★v0.9u: gamePid 保活(每 5s 重写) — 宿主 connected=process_alive(gamePid),
         * 上一局退出后宿主缓存的块里 gamePid 是死 PID; 新一局 DLL 虽在 shm_open 写过,
         * 但若宿主 view 未重映射(不同块竞态), 保活写可强制翻正。 */
        if (g_shm && g_ringReady && (tick % 833 == 0))
            g_shm->gamePid = GetCurrentProcessId();
        Sleep(6);
    }
    probe_uninstall();
    return 0;
}

/* ---------------- 插件生命周期 ---------------- */
/* 真正的初始化: 官方 ABI 与"注入自启"两条路都走这里, CAS 保证只跑一次 */
static uint32_t jp_start(const AradPluginHostV1 *host)
{
    char dir[MAX_PATH];
    DWORD n;

    if (InterlockedCompareExchange(&g_started, 1, 0) != 0)
        return 0;                                    /* 幂等 */

    /* ★v1.2.4 崩溃修复(官方加载 0xC0000005, 两阶段定位):
     * 阶段一(v1.2.3): host->client_dir = 0xFFFFFFFF → 复制字符串崩(已加 jp_ptr_ok);
     * 阶段二(v1.2.4): 修掉 client_dir 后仍崩(崩点移到桥内部), 且我们日志只写出
     *   init 第一行 → 崩在首条 jp_log 之后的 host 字段访问上。
     * 关键对照: 官方扩展(AradRapidFire/AradMonsterHaren)二进制**无 "log" 字样**,
     *   说明官方用法**从不读 host 结构体任何字段、也不调宿主日志回调**。
     * 最终修复: host 整体不信任 —— 只走自有推导(ARAD.exe 路径 + 自有日志文件),
     *   不访问 host->struct_size/abi_version/client_dir, 不调用 host->log。 */
    (void)host;                          /* 不读其任何字段 */
    g_host = NULL;
    InitializeCriticalSection(&g_logCs);
    g_logCsInit = 1;

    /* 客户端根目录: 一律从 ARAD.exe 路径推导(不依赖 host->client_dir) */
    dir[0] = 0;
    {
        n = GetModuleFileNameA(NULL, dir, MAX_PATH);   /* ARAD.exe 全路径 */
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
        /* 探测 aradLog 是否可写; 不可写则落到 DLL 自身目录 */
        probe = CreateFileA(g_logPathA, GENERIC_WRITE, FILE_SHARE_READ, NULL,
                            OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
        if (probe == INVALID_HANDLE_VALUE) {
            HMODULE hSelf = NULL;
            char selfPath[MAX_PATH];
            GetModuleFileNameA(hSelf, selfPath, MAX_PATH);
            {
                char *sl = strrchr(selfPath, '\\');
                if (sl) {
                    *sl = 0;
                    jp_str(g_logPathA, sizeof(g_logPathA), selfPath);
                    jp_str(g_logPathA + jp_len(g_logPathA),
                           sizeof(g_logPathA) - jp_len(g_logPathA), "\\DfoVibrationJP.log");
                } else g_logPathA[0] = 0;
            }
        } else {
            CloseHandle(probe);
        }
        g_logH = CreateFileA(g_logPathA, GENERIC_WRITE, FILE_SHARE_READ, NULL,
                             OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
        if (g_logH != INVALID_HANDLE_VALUE) SetFilePointer(g_logH, 0, NULL, FILE_END);
    }

    /* ★★v1.9.0: 标定诊断层开关 —— 只认"哨兵文件", 启动时查一次, 运行期零文件 IO。
     * 想恢复 v1.8.3 的全量诊断(dstr 解密扫描 / 环转储 / 全参数转储 / [SHK] 等),
     * 在下面任一位置放一个**空文件** `DfoVibrationJP.diag` 再进游戏即可:
     *     <游戏目录>\DfoVibrationJP.diag
     *     <游戏目录>\aradLog\DfoVibrationJP.diag
     * 删掉文件即回到低开销发布行为(默认)。 */
    {
        char p[MAX_PATH];
        jp_str(p, sizeof(p), dir);
        jp_str(p + jp_len(p), sizeof(p) - jp_len(p), "\\DfoVibrationJP.diag");
        if (GetFileAttributesA(p) != INVALID_FILE_ATTRIBUTES) g_jp_diag = 1;
        jp_str(p, sizeof(p), dir);
        jp_str(p + jp_len(p), sizeof(p) - jp_len(p), "\\aradLog\\DfoVibrationJP.diag");
        if (GetFileAttributesA(p) != INVALID_FILE_ATTRIBUTES) g_jp_diag = 1;
    }

    jp_log("========== DfoVibrationJP v1.9.3 (diag=%d; 诊断层默认关+游戏线程零日志+只装发射用钩子+评分闸门字节级校验) init ==========",
           g_jp_diag);
    if (g_jp_diag)
        jp_log("[DIAG] 标定诊断层已启用(检出哨兵文件 DfoVibrationJP.diag) —— 此模式日志量大、有额外开销");
    jp_log("client_dir=%s log=%s", dir, g_logPathA);
    jp_log("host_arg=%p (v1.2.4+: 不读其字段, 官方扩展亦然)", (void *)host);
    jp_log("arad.exe=%p", (void *)GetModuleHandleA(NULL));

    anchors_init();
    g_running = 1;
    if (shm_open()) {
        g_ringReady = 1;      /* ★v0.9b 修复: 此前从未置位 → vib_collect 里
                                 (!g_shm || !g_ringReady) 恒真, 全部事件在门口被丢弃,
                                 宿主永远收不到数据(实测心跳 ringReady=0) */
        jp_log("shm ok (Local\\DfoVibrationShm) pid=%lu ringReady=1",
               (unsigned long)GetCurrentProcessId());
    }

    /* ★v0.9l: emit 开启(接线版)。
     * 前提已满足(标定定案 §十一 + 交接文档 §11): idx4 FONT 通道带归属(a2==玩家
     * 判敌我)、与战斗线性(113 条逐条对时序)、静止为 0(ret=01E72AAD 自身状态流
     * 已在 dispatch 层整条过滤)。v0.9c 狂震根因(count 灌大/边猜边开)不复现:
     * 本版全部事件 count=1 且强度由宿主滑块控制, DLL 侧限频 20~200ms/子槽。 */
    collector_set_emit(1);

    g_hCollector = CreateThread(NULL, 0, collector_thread, NULL, 0, NULL);
    jp_log("collector thread=%p (emit=1 v1.1.5: RANKING/TARGET_DIE/KILL/AERIAL/HIT1/FINAL_KILL 通;"
           " KILLPOINT 暂停; idx7 log-only)",
           (void *)g_hCollector);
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
            jp_log("WARN collector 未在期限内退出, 保留代码映射");
            return ERROR_TIMEOUT;                     /* 教程: 关闭失败必须保留映射 */
        }
        CloseHandle(g_hCollector);
        g_hCollector = NULL;
    }
    g_ringReady = 0;
    shm_close();
    jp_log("shutdown done in %lu ms", (unsigned long)(GetTickCount() - t0));
    return 0;
}

/* ---------------- 加载路径与自启（v1.2.4 按官方规范重构） ----------------
 * 官方教程(patchs/arad_user_plugin.h §4 / dll-development.md §4)硬要求:
 *   「DllMain 只做最少工作, 不创建或等待线程, 不加载其他模块。」
 *   「初始化在 LoadLibrary 返回后调用, 后台线程和配置读取放在这里
 *     (即 AradPluginInitializeV1 内)。」
 * 旧实现违反该条: DllMain 里 CreateThread(bootstrap_thread) —— 官方加载时
 *   桥 LoadLibraryExW → 我们 DllMain 起线程 → 桥再调 Initialize, 两路竞争,
 *   且线程在 loader lock 边缘运行 → 桥后续阶段崩溃(0xC0000005, 见 §47/§48)。
 * v1.2.4 重构:
 *   - DllMain 只 DisableThreadLibraryCalls, 不做任何其他事(合规);
 *   - 官方路径: 桥调 AradPluginInitializeV1 → jp_start(host) 内做全部初始化;
 *   - 注入路径(仅调试用): 由注入器在 LoadLibraryA 之后自行调用
 *     AradPluginInitializeV1(NULL) —— 见 inject_x86.c/loader_jp.c 已支持。 */
BOOL WINAPI DllMain(HINSTANCE hInst, DWORD reason, LPVOID reserved)
{
    (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(hInst);   /* 唯一允许的 DllMain 动作 */
    } else if (reason == DLL_PROCESS_DETACH) {
        g_running = 0;
    }
    return TRUE;
}

