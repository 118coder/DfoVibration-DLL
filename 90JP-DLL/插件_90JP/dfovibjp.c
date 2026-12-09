/* ============================================================
 * 90JP (ARAD.exe) 手柄震动采集插件  v0.1-probe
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

static void jp_write(const char *line)
{
    DWORD wr;
    if (g_logH == INVALID_HANDLE_VALUE) return;
    if (g_logCsInit) EnterCriticalSection(&g_logCs);
    WriteFile(g_logH, line, (DWORD)jp_len(line), &wr, NULL);
    WriteFile(g_logH, "\r\n", 2, &wr, NULL);
    if (g_logCsInit) LeaveCriticalSection(&g_logCs);
}

/* 格式化器: 只支持本项目用到的 %s %d %ld %u %lu %x %08X %p %c %%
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
            /* 可选 '-' 左对齐 + '0' 填充 + 宽度; 后接 s/d/i/u/x/X */
            char pad = ' '; int left = 0, w = 0, wn = 0;
            char width[4] = {0};
            if (*fmt == '-') { left = 1; fmt++; }
            if (*fmt == '0') { pad = '0'; fmt++; }
            while (*fmt >= '0' && *fmt <= '9' && wn < 3) width[wn++] = *fmt++;
            { int k; for (k = 0; k < wn; k++) w = w * 10 + (width[k] - '0'); }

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

/* 兼容 90US 源码里的日志宏名 */
void dll_log2(const char *fmt, ...)
{
    char buf[JPBUF];
    va_list ap;
    va_start(ap, fmt);
    jp_vformat(buf, sizeof(buf), fmt, ap);
    va_end(ap);
    jp_write(buf);
    if (g_host && g_host->log) g_host->log(ARAD_LOG_INFO, buf);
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
    if (g_host && g_host->log) g_host->log(ARAD_LOG_INFO, buf);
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
    g_shm->magic = VIB_SHM_MAGIC;
    g_shm->version = VIB_SHM_VERSION;
    g_shm->gamePid = GetCurrentProcessId();
    g_shm->ring.capacity = VIB_RING_SIZE;
    g_shm->ring.head = 0;
    g_shm->ring.tail = 0;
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

/* ---------------- 采集线程 ---------------- */
static DWORD WINAPI collector_thread(LPVOID p)
{
    DWORD tick = 0;
    (void)p;
    while (g_running) {
        collector_poll();
        /* 每 30s 打一次心跳, 便于确认插件在跑 */
        if (++tick % 5000 == 0)
            jp_log("[HB] alive tick=%lu ringReady=%ld", tick, (long)g_ringReady);
        Sleep(6);
    }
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

    g_host = host;
    InitializeCriticalSection(&g_logCs);
    g_logCsInit = 1;

    /* 客户端根目录: 优先用宿主给的 client_dir, 否则从 ARAD.exe 路径推 */
    dir[0] = 0;
    if (host && host->client_dir) {
        jp_str(dir, sizeof(dir), host->client_dir);
    } else {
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

    jp_log("========== DfoVibrationJP v0.2 init ==========");
    jp_log("client_dir=%s log=%s", dir, g_logPathA);
    jp_log("host=%p struct_size=%lu abi=%lu",
           (void *)host, host ? (unsigned long)host->struct_size : 0UL,
           host ? (unsigned long)host->abi_version : 0UL);

    /* 宿主 ABI 结构大小核对: 匹配不上时不读 host 的后续字段 */
    if (host && host->struct_size < 16) {
        jp_log("WARN host struct_size=%lu 偏小, 只使用 log 之前的字段",
               (unsigned long)host->struct_size);
    }
    jp_log("arad.exe=%p", (void *)GetModuleHandleA(NULL));

    anchors_init();
    g_running = 1;
    if (shm_open())
        jp_log("shm ok (Local\\DfoVibrationShm) pid=%lu",
               (unsigned long)GetCurrentProcessId());

    /* 标定阶段: 只采集+打日志, 不发事件。标定完成后把 emit 打开。 */
    collector_set_emit(0);

    g_hCollector = CreateThread(NULL, 0, collector_thread, NULL, 0, NULL);
    jp_log("collector thread=%p (emit=0, 探针模式)", (void *)g_hCollector);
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

/* ---------------- 注入自启 (MOD 机制不可用时的挂载路径) ----------------
 * 被 LoadLibrary 注入时, 桥不会调用 AradPluginInitializeV1 → 由 DllMain 自启。
 * DllMain 里只 CreateThread(不在 loader lock 窗口内做重活);
 * 新线程先 Sleep 1000ms 避开 loader lock, 再执行 jp_start(NULL)。
 * 若稍后官方桥又调 AradPluginInitializeV1, CAS(g_started) 使其成为空操作。 */
static DWORD WINAPI bootstrap_thread(LPVOID p)
{
    (void)p;
    Sleep(1000);                 /* 避开 DllMain loader lock 窗口 */
    jp_start(NULL);
    jp_log("bootstrap: 注入自启完成 (无官方 host)");
    return 0;
}

BOOL WINAPI DllMain(HINSTANCE hInst, DWORD reason, LPVOID reserved)
{
    (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(hInst);
        /* 官方 ABI 路径由桥调用 Initialize; 注入路径则自启(两者 CAS 互斥) */
        CreateThread(NULL, 0, bootstrap_thread, NULL, 0, NULL);
    } else if (reason == DLL_PROCESS_DETACH) {
        g_running = 0;
    }
    return TRUE;
}

