/* ============================================================
 * 90JP (ARAD.exe "终末之光：前") 手柄震动采集插件
 * ============================================================
 * 架构承自 90US dfovib.c; 但构建/加载路径改为 90JP:
 *   - 构建: llvm-mingw x86, -nostdlib, 只依赖 KERNEL32(KERNEL32 单依赖)
 *           ⇒ 不用 CRT stdio, 日志自己拼字符串走 WriteFile。
 *   - 加载: 官方插件 ABI(AradPluginInitializeV1 / AradPluginShutdownV1),
 *           桥 arad_client_bridge.dll 扫描 arad-extend-dll\ 后调用。
 *   - DllMain 只做 DisableThreadLibraryCalls(官方规范: 不建线程/不加载模块);
 *           初始化在 AradPluginInitializeV1 内做。
 *
 * 采集模型(与 90US 同): 轻 hook + 重轮询 + 聚合冲刷。
 * 共享内存协议与 90US 完全一致(Local\DfoVibrationShm), 宿主无需改动。
 * ============================================================ */
#include <windows.h>
#include <stdarg.h>
#include "arad_user_plugin.h"
#include "hooks.h"
#include "common/vib_protocol.h"

/* ---------------- 自备 mem 原语(避免链接 CRT) ---------------- */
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

/* 浮点 -> "int.frac"(frac 取 N 位); 不引入 CRT */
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

/* 格式化器: 只支持 %s %c %p %d %i %u %x %X %f %.Nf %%, 可选 '-'/'0'/宽度 */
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
                    if (v < 0 && pad == '0' && !left) {
                        int n;
                        jp_ltoa(num, -v);
                        n = (int)jp_len(num);
                        out[o++] = '-';
                        for (n = n + 1; n < w && o < cap - 1; n++) out[o++] = '0';
                        jp_str(out + o, cap - o, num); o += (int)jp_len(num);
                        fmt++; continue;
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

/* 与 90US 源码兼容的日志入口(带 tick 前缀) */
void dll_log2(const char *fmt, ...)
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

static void jp_log(const char *fmt, ...)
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

/* ---------------- 共享内存(与 90US 同协议) ---------------- */
static HANDLE  g_hMap = NULL;
static VibShm *g_shm  = NULL;
volatile LONG  g_ringReady = 0;
static volatile LONG g_running = 0;
static volatile LONG g_started = 0;
static HANDLE  g_hCollector = NULL;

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

extern int hooks_probe_skip(int idx);
extern int hooks_keep_mask(void);

static int shm_open(void)
{
    g_hMap = CreateFileMappingA(INVALID_HANDLE_VALUE, NULL, PAGE_READWRITE,
                                0, sizeof(VibShm), VIB_SHM_NAME);
    if (!g_hMap) { jp_log("shm create failed %lu", (unsigned long)GetLastError()); return 0; }
    g_shm = (VibShm *)MapViewOfFile(g_hMap, FILE_MAP_ALL_ACCESS, 0, 0, sizeof(VibShm));
    if (!g_shm) { jp_log("shm map failed %lu", (unsigned long)GetLastError()); CloseHandle(g_hMap); g_hMap = NULL; return 0; }
    /* 只有 magic 无效(全新块)才初始化; 附着到宿主已持有的旧块时绝不动 head/tail */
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
 * -nostdlib ⇒ 不能用 64 位除法(会拉 __divdi3 链接失败);
 * QPC 耗时换算全部走 32 位数学(频率先降到 DWORD 再除)。 */
static DWORD WINAPI collector_thread(LPVOID p)
{
    DWORD tick = 0;
    LARGE_INTEGER qf, q0, q1;
    DWORD ticksPerUs = 1;
    DWORD acc = 0, worst = 0, perfN = 0, perfLast = 0;
    DWORD startTick = GetTickCount();
    DWORD readySince = 0;
    int   hookTryState = 0;
    (void)p;
    if (QueryPerformanceFrequency(&qf) && qf.QuadPart > 1000000) {
        ticksPerUs = (DWORD)qf.QuadPart / 1000000u;
        if (!ticksPerUs) ticksPerUs = 1;
    }
    perfLast = GetTickCount();
    while (g_running) {
        DWORD us = 0;
        /* v3.0.0: 延迟到进程启动稳定且玩家对象出现后再装 hook,
         * 避开加载/登录阶段高频调用与代码页正在被改写的窗口。 */
        if (!hookTryState) {
            DWORD nowh = GetTickCount();
            if (nowh - startTick >= 2500) {
                DWORD pl = 0;
                SIZE_T got = 0;
                if (ReadProcessMemory(GetCurrentProcess(),
                                      (LPCVOID)(UINT_PTR)JP_PLAYER_OBJ,
                                      &pl, sizeof(pl), &got) && got == sizeof(pl) &&
                    pl >= 0x10000u && pl != 0xFFFFFFFFu && !(pl & 3u)) {
                    if (!readySince) readySince = nowh;
                    if (nowh - readySince >= 1000) {
                        int n = hooks_install(g_hookTargets, HOOK_COUNT);
                        jp_log("[HOOK] stable install result=%d active=%d", n, hooks_active());
                        hookTryState = 1;
                    }
                } else {
                    readySince = 0;
                }
            }
        }
        QueryPerformanceCounter(&q0);
        /* ① 聚合冲刷(FONT 六位计数桶, count=真实累计) */
        vib_flush_counts();
        /* ② 评分轮询(带门禁; 零 hook) */
        vib_flush_rank();
        vib_flush_rank_extra();
        /* ②b 评分槽诊断快照(默认 JP_SLOT_DIAG=0 -> 空函数, 零开销) */
        vib_diag_slot_snapshot();
        /* ③ 移动: 明文坐标差分 */
        vib_poll_move();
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
                extern volatile LONG g_emitKill, g_emitTgtDie, g_emitFinalKill;
                jp_log("[PERF] iters=%lu work_avg=%lu us work_max=%lu us "
                       "emit KILL=%ld TGTDIE=%ld FINALKILL=%ld",
                       (unsigned long)perfN,
                       (unsigned long)(perfN ? acc / perfN : 0),
                       (unsigned long)worst,
                       (long)InterlockedExchange((LONG volatile *)&g_emitKill, 0),
                       (long)InterlockedExchange((LONG volatile *)&g_emitTgtDie, 0),
                       (long)InterlockedExchange((LONG volatile *)&g_emitFinalKill, 0));
                acc = 0; worst = 0; perfN = 0; perfLast = nowp;
            }
        }
        /* gamePid 保活(宿主 connected=process_alive(gamePid)) */
        if (g_shm && g_ringReady && (tick % 833 == 0))
            g_shm->gamePid = GetCurrentProcessId();
        Sleep(6);
    }
    return 0;
}

/* ---------------- 插件生命周期 ---------------- */
static uint32_t jp_start(const AradPluginHostV1 *host)
{
    char dir[MAX_PATH];
    DWORD n;

    if (InterlockedCompareExchange(&g_started, 1, 0) != 0)
        return 0;                                    /* 幂等 */
    /* host 整体不信任(官方扩展也不读 host 字段/不调宿主日志回调):
     * 只从 ARAD.exe 路径推导客户端根目录, 走自有文件日志。 */
    (void)host;                       /* 不读其任何字段 */
    InitializeCriticalSection(&g_logCs);
    g_logCsInit = 1;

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
        } else {
            CloseHandle(probe);
        }
        g_logH = CreateFileA(g_logPathA, GENERIC_WRITE, FILE_SHARE_READ, NULL,
                             OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
        if (g_logH != INVALID_HANDLE_VALUE) SetFilePointer(g_logH, 0, NULL, FILE_END);
    }

    jp_log("========== DfoVibrationJP v3.0.2-hook-stable init ==========");
    jp_log("client_dir=%s log=%s", dir, g_logPathA);
    jp_log("arad.exe=%p keep_mask=0x%02X", (void *)GetModuleHandleA(NULL), hooks_keep_mask());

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
    hooks_uninstall();
    g_ringReady = 0;
    shm_close();
    jp_log("shutdown done in %lu ms", (unsigned long)(GetTickCount() - t0));
    return 0;
}

/* 注入器兼容导出(仅调试路径; 官方路径走 AradPluginInitializeV1) */
__declspec(dllexport) void __cdecl VibPluginLoaded(void)
{
    jp_start(NULL);
}
__declspec(dllexport) void __cdecl VibPluginDeinit(void)
{
    g_running = 0;
}

/* ============================================================
 * 启动路径(2026-10-27 新增自举)
 * ------------------------------------------------------------
 * 新版登录器(1.2.26 实测)对本 MOD 的加载方式是
 *   USER_DLL_LOADED mode=third_party_load_only
 * 即只 LoadLibrary, **不调用任何导出**(mods.md 2026-10-17 起:
 * 第三方 DLL 不检查/不调用自有插件生命周期接口)。
 * 旧加载器(VibLoader)才会调 AradPluginInitializeV1。
 *
 * 因此初始化改为两条路径都能触发, 靠 g_started CAS 保证只跑一次:
 *   ① DllMain -> 自举线程(延迟 250ms) -> jp_start     ← 新版 bridge 路径
 *   ② AradPluginInitializeV1 -> jp_start              ← 旧注入器路径
 *   ③ VibPluginLoaded -> jp_start                     ← 调试路径
 *
 * 自举线程安全性: 本 DLL 仅依赖 KERNEL32, 不在 DllMain 里做
 * 任何需要加载器锁的事(不 LoadLibrary/不取模块); 自举线程先
 * Sleep 避开 DllMain 临界期, 再做文件 IO + CreateThread + hook。
 * ============================================================ */
static DWORD WINAPI vib_bootstrap(LPVOID p)
{
    (void)p;
    /* 250ms: 让 bridge 的批量 LoadLibrary 与游戏当帧走完,
     * 避开 DllMain 临界期; 对用户无感知。 */
    Sleep(250);
    jp_start(NULL);
    return 0;
}

/* 官方规范: DllMain 只做最少工作。
 * 这里只创建自举线程(不等待/不加载模块), 真正的初始化在
 * collector 线程里, 且有 g_started 幂等保护, 与旧路径互斥。 */
BOOL WINAPI DllMain(HINSTANCE hInst, DWORD reason, LPVOID reserved)
{
    (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) {
        HANDLE h;
        DisableThreadLibraryCalls(hInst);
        h = CreateThread(NULL, 0, vib_bootstrap, NULL, 0, NULL);
        if (h) CloseHandle(h);          /* 句柄不需保留, 线程自己跑 */
        /* 若 CreateThread 失败(极罕见), 旧路径 AradPluginInitializeV1
         * 仍可被调用者手动触发; 不在此重试。 */
    } else if (reason == DLL_PROCESS_DETACH) {
        g_running = 0;
    }
    return TRUE;
}
