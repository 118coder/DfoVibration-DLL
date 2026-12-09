/* ============================================================
 * 自写 ijl15.dll 代理 (插件 ini 驱动) — 2026-09-17  v2 (no-CRT)
 * 行为基准 = 服务端原版代理 (md5 e9365dd7, 二进制+ijl15_proxy.log 实证):
 *   attach 日志(self/exe/cmdline/cwd) -> LoadLibraryW(ijl15_real.dll)
 *   -> 解析 6 个 IJL 导出 -> LoadLibraryW(90CN.dll) -> done
 * 本版差异: 90CN.dll 加载改为 **ini 插件列表驱动** (ijl15_plugins.ini):
 *   - ini 存在且有 [plugins] 条目 -> 逐条 LoadLibraryW (失败仅记日志, 不阻断)
 *   - ini 缺失/无条目 -> 回退只加载 90CN.dll (原版行为, 服务端流程永不破)
 *   - 列表里没有 90CN.dll 时打 warn 行
 * 硬约束: **-nostdlib, 唯一导入 = kernel32** (与原版一致, 不引入 UCRT 依赖);
 *   CRT 功能(格式化/宽字符)全部自实现; thunk = FF 25 abs32 内存间接跳转。
 * 编码: 路径全 W API (中文游戏目录安全); 日志沿用 ijl15_proxy.log 同名同格式。
 * ============================================================ */
#include <windows.h>
#include <stdarg.h>

/* thunk 槽位 (proxy_thunks.s 定义, 此处填充) */
extern void *g_slot1;   /* ord1 ijlGetLibVersion */
extern void *g_slot2;   /* ord2 ijlInit */
extern void *g_slot3;   /* ord3 ijlFree */
extern void *g_slot4;   /* ord4 ijlRead */
extern void *g_slot5;   /* ord5 ijlWrite */
extern void *g_slot6;   /* ord6 ijlErrorStr */

#define PROXY_BUILD_TAG "vib-pluginhost-1"
#define INI_NAME_ASCII  "ijl15_plugins.ini"
#define INI_NAME        L"ijl15_plugins.ini"
#define REAL_IJL        L"ijl15_real.dll"
#define HOOK_DEFAULT    L"90CN.dll"
#define PLUGINS_MAX     32

static WCHAR g_dirW[MAX_PATH] = L"";
static int   g_dirOK = 0;

/* ---------------- no-CRT 基础符号 ----------------
 * clang 会把手写循环识别成 memset/strlen/wcslen/memcpy 库调用 (loop idiom),
 * -nostdlib 下必须由本模块提供; 配合 -fno-builtin 防自递归。 */
typedef unsigned int sz_t;
void *memset(void *d, int c, sz_t n)
{
    BYTE *p = (BYTE *)d;
    while (n--) *p++ = (BYTE)c;
    return d;
}
void *memcpy(void *d, const void *s, sz_t n)
{
    BYTE *p = (BYTE *)d;
    const BYTE *q = (const BYTE *)s;
    while (n--) *p++ = *q++;
    return d;
}
sz_t strlen(const char *s) { sz_t n = 0; while (s[n]) n++; return n; }
sz_t wcslen(const WCHAR *s) { sz_t n = 0; while (s[n]) n++; return n; }

/* ---------------- 窄串助手 ---------------- */
static int s_len(const char *s) { int n = 0; while (s[n]) n++; return n; }

static void s_copy(char *d, int cap, const char *s)
{
    int i = 0;
    if (cap <= 0) return;
    while (s[i] && i < cap - 1) { d[i] = s[i]; i++; }
    d[i] = 0;
}

static void s_cat(char *d, int cap, const char *s)
{
    int n = s_len(d), i = 0;
    while (s[i] && n < cap - 1) { d[n++] = s[i++]; }
    d[n] = 0;
}

/* ---------------- 宽串助手 (CRT-free) ---------------- */
static int w_len(const WCHAR *s) { int n = 0; while (s[n]) n++; return n; }

static void w_copy(WCHAR *d, int cap, const WCHAR *s)
{
    int i = 0;
    if (cap <= 0) return;
    while (s[i] && i < cap - 1) { d[i] = s[i]; i++; }
    d[i] = 0;
}

static void w_cat(WCHAR *d, int cap, const WCHAR *s)
{
    int n = w_len(d), i = 0;
    while (s[i] && n < cap - 1) { d[n++] = s[i++]; }
    d[n] = 0;
}

static const WCHAR *w_rchr(const WCHAR *s, WCHAR c)
{
    const WCHAR *hit = 0;
    while (*s) { if (*s == c) hit = s; s++; }
    return hit;
}

static const WCHAR *w_chr(const WCHAR *s, WCHAR c)
{
    while (*s) { if (*s == c) return s; s++; }
    return 0;
}

/* 仅 ASCII 大小写不敏感比较 (("[plugins]"/"90CN.dll") 足够) */
static int w_ieq_ascii(const WCHAR *a, const WCHAR *b)
{
    while (*a && *b) {
        WCHAR x = *a, y = *b;
        if (x >= L'A' && x <= L'Z') x += 32;
        if (y >= L'A' && y <= L'Z') y += 32;
        if (x != y) return 0;
        a++; b++;
    }
    return *a == 0 && *b == 0;
}

/* ---------------- 迷你格式化器 ----------------
 * 支持: %s(窄) %d %u %lu(同%u) %x %p(0x+8hex) %0Nu(十进制补零)
 * 不支持的指示符原样拷贝。 */
static void u_to_dec(unsigned long v, char *d, int width, char pad)
{
    char tmp[12];
    int n = 0, i = 0, padn;
    if (v == 0) tmp[n++] = '0';
    while (v) { tmp[n++] = (char)('0' + (v % 10)); v /= 10; }
    padn = width - n;
    while (padn-- > 0 && i < 30) d[i++] = pad;
    while (n > 0) d[i++] = tmp[--n];
    d[i] = 0;
}

static void u_to_hex(unsigned long v, char *d, int width, char pad)
{
    static const char hexd[] = "0123456789abcdef";
    char tmp[12];
    int n = 0, i = 0, padn;
    if (v == 0) tmp[n++] = '0';
    while (v) { tmp[n++] = hexd[v & 0xF]; v >>= 4; }
    padn = width - n;
    while (padn-- > 0 && i < 30) d[i++] = pad;
    while (n > 0) d[i++] = tmp[--n];
    d[i] = 0;
}

static void vfmt(char *out, int cap, const char *fmt, va_list ap)
{
    int o = 0, f = 0;
    if (cap <= 0) return;
    while (fmt[f] && o < cap - 1) {
        if (fmt[f] != '%') { out[o++] = fmt[f++]; continue; }
        {
            char tmp[16];
            int  width = 0, padZero = 0;
            f++;
            if (fmt[f] == '0') { padZero = 1; f++; }
            while (fmt[f] >= '0' && fmt[f] <= '9') { width = width * 10 + (fmt[f] - '0'); f++; }
            if (fmt[f] == 'l') f++;
            switch (fmt[f]) {
            case 's': {
                const char *s = va_arg(ap, const char *);
                if (!s) s = "(null)";
                while (*s && o < cap - 1) out[o++] = *s++;
                f++;
                break;
            }
            case 'd': {
                int v = va_arg(ap, int);
                if (v < 0) { if (o < cap - 1) out[o++] = '-'; u_to_dec((unsigned long)(-v), tmp, width, padZero ? '0' : ' '); }
                else        u_to_dec((unsigned long)v, tmp, width, padZero ? '0' : ' ');
                s_copy(out + o, cap - o, tmp); o += s_len(tmp);
                f++;
                break;
            }
            case 'u': {
                u_to_dec(va_arg(ap, unsigned long), tmp, width, padZero ? '0' : ' ');
                s_copy(out + o, cap - o, tmp); o += s_len(tmp);
                f++;
                break;
            }
            case 'x': {
                u_to_hex(va_arg(ap, unsigned long), tmp, width, padZero ? '0' : ' ');
                s_copy(out + o, cap - o, tmp); o += s_len(tmp);
                f++;
                break;
            }
            case 'p': {
                void *pv = va_arg(ap, void *);
                unsigned long v = (unsigned long)pv;
                if (o < cap - 1) out[o++] = '0';
                if (o < cap - 1) out[o++] = 'x';
                u_to_hex(v, tmp, 8, '0');
                s_copy(out + o, cap - o, tmp); o += s_len(tmp);
                f++;
                break;
            }
            case '%': out[o++] = '%'; f++; break;
            default:
                if (o < cap - 1) out[o++] = '%';
                if (fmt[f] && o < cap - 1) out[o++] = fmt[f];
                if (fmt[f]) f++;
                break;
            }
        }
    }
    out[o] = 0;
}

/* ---------------- 日志 (ijl15_proxy.log, 原版同格式) ---------------- */
static void log_write(const char *msg)
{
    WCHAR path[MAX_PATH];
    HANDLE h;
    SYSTEMTIME st;
    char line[1700];
    char head[96];
    DWORD n = 0, written = 0;

    if (!g_dirOK) return;
    w_copy(path, MAX_PATH, g_dirW);
    w_cat(path, MAX_PATH, L"ijl15_proxy.log");
    h = CreateFileW(path, FILE_APPEND_DATA, FILE_SHARE_READ | FILE_SHARE_WRITE,
                    NULL, OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (h == INVALID_HANDLE_VALUE) return;
    GetLocalTime(&st);
    {
        char a[8], b[8], c[8], d[8], e[8], f2[8], g[8];
        u_to_dec(st.wYear, a, 4, '0');  u_to_dec(st.wMonth, b, 2, '0');
        u_to_dec(st.wDay, c, 2, '0');   u_to_dec(st.wHour, d, 2, '0');
        u_to_dec(st.wMinute, e, 2, '0');u_to_dec(st.wSecond, f2, 2, '0');
        u_to_dec(st.wMilliseconds, g, 3, '0');
        {
            char pidb[16], tidb[16];
            u_to_dec(GetCurrentProcessId(), pidb, 0, ' ');
            u_to_dec(GetCurrentThreadId(), tidb, 0, ' ');
            s_copy(head, sizeof(head), "[");
            s_cat(head, sizeof(head), a); s_cat(head, sizeof(head), "-");
            s_cat(head, sizeof(head), b); s_cat(head, sizeof(head), "-");
            s_cat(head, sizeof(head), c); s_cat(head, sizeof(head), " ");
            s_cat(head, sizeof(head), d); s_cat(head, sizeof(head), ":");
            s_cat(head, sizeof(head), e); s_cat(head, sizeof(head), ":");
            s_cat(head, sizeof(head), f2); s_cat(head, sizeof(head), ".");
            s_cat(head, sizeof(head), g); s_cat(head, sizeof(head), "] [pid=");
            s_cat(head, sizeof(head), pidb); s_cat(head, sizeof(head), " tid=");
            s_cat(head, sizeof(head), tidb); s_cat(head, sizeof(head), "] ");
        }
    }
    s_copy(line, sizeof(line), head);
    s_cat(line, sizeof(line), msg);
    n = (DWORD)s_len(line);
    if (n == 0 || line[n - 1] != '\n') { line[n] = '\n'; n++; }
    WriteFile(h, line, n, &written, NULL);
    CloseHandle(h);
}

static void logf(const char *fmt, ...)
{
    char buf[1500];
    va_list ap;
    va_start(ap, fmt);
    vfmt(buf, (int)sizeof(buf), fmt, ap);
    va_end(ap);
    log_write(buf);
}

/* 宽 -> UTF-8 (调用方缓冲; 失败返回空串) */
static const char *w_to_utf8(const WCHAR *w, char *buf, int cb)
{
    int need;
    if (!buf || cb <= 0) return "";
    buf[0] = 0;
    if (!w) return buf;
    need = WideCharToMultiByte(CP_UTF8, 0, w, -1, buf, cb, NULL, NULL);
    if (need <= 0) buf[0] = 0;
    return buf;
}

/* ---------------- 插件 ini 解析 ----------------
 * 文件按 UTF-8 (无 BOM) 优先解码, 失败回退 ANSI (GBK); 只认 [plugins] 节,
 * 条目 = "N=名字.dll" (按文件顺序); 注释/空行忽略; 不支持 UTF-16 ini。
 * 返回: 条目数; -1 = 文件不存在/不可读/不可解码 (走回退)。 */
static int ini_read_plugins(WCHAR names[][MAX_PATH], int max)
{
    static WCHAR path[MAX_PATH];
    static BYTE  raw[16384];
    static WCHAR txt[16384];
    HANDLE h;
    DWORD got = 0;
    int   n = 0, inPlugins = 0, wlen;
    WCHAR *p;

    if (!g_dirOK) return -1;
    w_copy(path, MAX_PATH, g_dirW);
    w_cat(path, MAX_PATH, INI_NAME);
    h = CreateFileW(path, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE,
                    NULL, OPEN_EXISTING, 0, NULL);
    if (h == INVALID_HANDLE_VALUE) return -1;
    if (!ReadFile(h, raw, (DWORD)sizeof(raw) - 2, &got, NULL)) { CloseHandle(h); return -1; }
    CloseHandle(h);
    raw[got] = 0; raw[got + 1] = 0;

    if (got >= 2 && raw[0] == 0xFF && raw[1] == 0xFE)
        return -1;                                     /* UTF-16 ini: 不猜, 走回退 */

    wlen = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS,
                               (char *)raw, (int)got, txt,
                               (int)(sizeof(txt) / sizeof(txt[0]) - 1));
    if (wlen <= 0)
        wlen = MultiByteToWideChar(CP_ACP, 0, (char *)raw, (int)got, txt,
                                   (int)(sizeof(txt) / sizeof(txt[0]) - 1));
    if (wlen <= 0) return -1;
    txt[wlen] = 0;

    p = txt;
    while (*p) {
        const WCHAR *eq, *val;
        WCHAR *line, *end;
        while (*p == L'\r' || *p == L'\n' || *p == L' ' || *p == L'\t') p++;
        if (!*p) break;
        line = p;
        end = line;
        while (*end && *end != L'\r' && *end != L'\n') end++;
        *end = 0;
        {
            WCHAR *t = end;
            while (t > line && (t[-1] == L' ' || t[-1] == L'\t')) *--t = 0;
        }
        if (*line == L';' || *line == L'#') { p = end + 1; continue; }
        if (*line == L'[') {
            inPlugins = w_ieq_ascii(line, L"[plugins]");
            p = end + 1;
            continue;
        }
        if (inPlugins && n < max) {
            eq = w_chr(line, L'=');
            if (eq) {
                val = eq + 1;
                while (*val == L' ' || *val == L'\t') val++;
                if (*val) {
                    w_copy(names[n], MAX_PATH, val);
                    n++;
                }
            }
        }
        p = end + 1;
    }
    return n;
}

/* ---------------- attach 主流程 ---------------- */
static void do_attach(HINSTANCE self)
{
    static const struct { const char *name; void **slot; } ijl[6] = {
        { "ijlGetLibVersion", &g_slot1 },
        { "ijlInit",          &g_slot2 },
        { "ijlFree",          &g_slot3 },
        { "ijlRead",          &g_slot4 },
        { "ijlWrite",         &g_slot5 },
        { "ijlErrorStr",      &g_slot6 },
    };
    static WCHAR names[PLUGINS_MAX][MAX_PATH];
    static WCHAR path[MAX_PATH];
    static char  u8[1100];
    const WCHAR *slash;
    HMODULE real;
    int i, n;

    /* 自身目录 (含尾反斜杠) */
    GetModuleFileNameW(self, path, MAX_PATH);
    path[MAX_PATH - 1] = 0;
    slash = w_rchr(path, L'\\');
    if (slash) { w_copy(g_dirW, MAX_PATH, path); g_dirW[slash - path + 1] = 0; g_dirOK = 1; }

    logf("proxy attach self=%p", self);
    logf("proxy build=%s (ini: %s)", PROXY_BUILD_TAG, INI_NAME_ASCII);
    {
        WCHAR exeW[MAX_PATH], cwdW[MAX_PATH];
        if (GetModuleFileNameW(NULL, exeW, MAX_PATH))
            logf("attach exe=%s", w_to_utf8(exeW, u8, (int)sizeof(u8)));
        if (GetCommandLineW())
            logf("cmdline=%s", w_to_utf8(GetCommandLineW(), u8, (int)sizeof(u8)));
        if (GetCurrentDirectoryW(MAX_PATH, cwdW))
            logf("cwd=%s", w_to_utf8(cwdW, u8, (int)sizeof(u8)));
    }

    /* 1) 真实 IJL + 解析 6 导出 (与原版一致) */
    w_copy(path, MAX_PATH, g_dirW);
    w_cat(path, MAX_PATH, REAL_IJL);
    logf("load real IJL path=%s", w_to_utf8(path, u8, (int)sizeof(u8)));
    real = LoadLibraryW(path);
    if (real) {
        logf("real IJL loaded base=%p", real);
        for (i = 0; i < 6; i++) {
            void *proc = (void *)GetProcAddress(real, ijl[i].name);
            *ijl[i].slot = proc;
            logf("real IJL ordinal=%d proc=%p", i + 1, proc);
        }
    } else {
        logf("load real IJL failed gle=%lu", GetLastError());
    }

    /* 2) 插件列表: ini 驱动; 缺失/空 -> 回退 90CN.dll (原版行为) */
    n = ini_read_plugins(names, PLUGINS_MAX);
    if (n > 0) {
        int k, has90cn = 0;
        for (k = 0; k < n; k++) {
            HMODULE hm;
            w_copy(path, MAX_PATH, g_dirW);
            w_cat(path, MAX_PATH, names[k]);
            logf("plugin[%d] path=%s", k + 1, w_to_utf8(path, u8, (int)sizeof(u8)));
            hm = LoadLibraryW(path);
            if (hm) logf("plugin[%d] loaded base=%p", k + 1, hm);
            else    logf("plugin[%d] failed gle=%lu", k + 1, GetLastError());
            if (w_ieq_ascii(names[k], HOOK_DEFAULT)) has90cn = 1;
        }
        if (!has90cn)
            log_write("warn: 90CN.dll not listed in ijl15_plugins.ini; client-patch features may be absent");
    } else {
        HMODULE hm;
        if (n < 0) log_write("no plugin ini, fallback to default hook");
        else       log_write("plugin ini has no entries, fallback to default hook");
        w_copy(path, MAX_PATH, g_dirW);
        w_cat(path, MAX_PATH, HOOK_DEFAULT);
        logf("load hook path=%s", w_to_utf8(path, u8, (int)sizeof(u8)));
        hm = LoadLibraryW(path);
        if (hm) logf("hook loaded base=%p", hm);
        else    logf("load hook failed gle=%lu", GetLastError());
    }

    log_write("proxy attach done");
}

/* PE 入口 (替代 CRT 的 DllMainCRTStartup; stdcall = 装载机约定) */
__attribute__((stdcall)) int dll_startup(HINSTANCE h, DWORD reason, LPVOID reserved)
{
    (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(h);
        do_attach(h);
    }
    return 1;
}
