/* ============================================================
 * vib_crash.c —— 崩溃取证
 * ------------------------------------------------------------
 * 目的: 游戏进程死掉时, 能把"死在哪个地址、属于哪个模块、最后进了哪个探针"
 *       落到日志里, 而不是只留一个 1 字节的 CrashDNF2.cra。
 *
 * 约束:
 *   1) 运行在异常上下文里, 绝不能调用可能阻塞的东西:
 *      - 不用 vib_log (它带临界区, 万一崩在持锁期间会死锁)
 *      - 不用 fopen/printf (CRT 可能正在不一致状态)
 *      => 只做: 独立句柄 WriteFile + wsprintfA 拼串
 *   2) 只记录, 不吞异常: 一律 CONTINUE_SEARCH, 让游戏自己的处理器照常工作。
 *   3) 去重 + 限量, 防止被游戏用 AV 做流程控制时刷爆日志。
 * ============================================================ */
#include <windows.h>
#include "hooks.h"

extern const wchar_t *vib_log_path_w(void);

#define CRASH_MAX_LINES   96
#define CRASH_PROBE_MAX   16

static HANDLE g_ch     = INVALID_HANDLE_VALUE;   /* 独立句柄, 不参与日志锁 */
static LONG   g_nlines = 0;
static LONG   g_in_hdl = 0;
static DWORD  g_last_code = 0;
static DWORD  g_last_addr = 0;
static LONG   g_dup = 0;

/* 最近一次进入的探针 (由 hooks.c 的 dispatch 入口写) */
static volatile LONG  g_probe_hits[CRASH_PROBE_MAX];
static volatile DWORD g_probe_last_tick[CRASH_PROBE_MAX];
static volatile LONG  g_probe_cur = -1;

static const char *const kProbeName[CRASH_PROBE_MAX] = {
    "hit", "back", "die", "rank", "hp", "move", "startmap", "camset", "dstr",
    "?", "?", "?", "?", "?", "?", "?"
};

void vib_dbg_probe(int idx)
{
    if (idx < 0 || idx >= CRASH_PROBE_MAX) return;
    g_probe_cur = idx;
    g_probe_last_tick[idx] = GetTickCount();
    InterlockedIncrement(&g_probe_hits[idx]);
}

LONG vib_dbg_probe_hits(int idx)
{
    if (idx < 0 || idx >= CRASH_PROBE_MAX) return 0;
    return g_probe_hits[idx];
}

static void cwrite(const char *s)
{
    DWORD wr = 0;
    if (g_ch == INVALID_HANDLE_VALUE) return;
    WriteFile(g_ch, s, (DWORD)lstrlenA(s), &wr, NULL);
}

static void cflush(void)
{
    if (g_ch != INVALID_HANDLE_VALUE) FlushFileBuffers(g_ch);
}

/* "00401234 [DNF.exe+1234]" */
static void addr_info(DWORD addr, char *out, int cap)
{
    char mod[MAX_PATH];
    HMODULE h = NULL;
    DWORD off = addr;

    mod[0] = '-'; mod[1] = 0;
    if (GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS |
                           GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                           (LPCSTR)addr, &h) && h) {
        if (!GetModuleFileNameA(h, mod, MAX_PATH)) mod[0] = 0;
        off = addr - (DWORD)(DWORD_PTR)h;
    }
    wsprintfA(out, "%08lX (%s+%lX)", (unsigned long)addr, mod, (unsigned long)off);
    (void)cap;
}

static void dump_ctx(const char *tag, EXCEPTION_POINTERS *ep)
{
    EXCEPTION_RECORD *er = ep->ExceptionRecord;
    CONTEXT *c = ep->ContextRecord;
    char line[640], a1[300], a2[300];
    int cur = (int)g_probe_cur;
    DWORD acc[2] = {0, 0};

    if (InterlockedExchange(&g_in_hdl, 1) != 0) return;   /* 已在处理中, 防重入 */
    if (g_nlines >= CRASH_MAX_LINES) { InterlockedExchange(&g_in_hdl, 0); return; }

    if (er->ExceptionCode == EXCEPTION_ACCESS_VIOLATION &&
        er->NumberParameters >= 2) {
        acc[0] = er->ExceptionInformation[0];
        acc[1] = (DWORD)er->ExceptionInformation[1];
    }

    addr_info((DWORD)(DWORD_PTR)er->ExceptionAddress, a1, sizeof(a1));
    wsprintfA(line, "[%lu] [CRASH] %s code=%08lX at %s ",
              (unsigned long)GetTickCount(), tag,
              (unsigned long)er->ExceptionCode, a1);
    cwrite(line);

    if (er->ExceptionCode == EXCEPTION_ACCESS_VIOLATION) {
        wsprintfA(line, "op=%s addr=", acc[0] == 0 ? "read" : (acc[0] == 1 ? "write" : "exec"));
        cwrite(line);
        addr_info(acc[1], a2, sizeof(a2));
        cwrite(a2);
        cwrite(" ");
    }
    cwrite("\r\n");

    if (c) {
        addr_info((DWORD)(DWORD_PTR)c->Eip, a1, sizeof(a1));
        wsprintfA(line, "[%lu] [CRASH]   eip=%s esp=%08lX ebp=%08lX eax=%08lX "
                        "ebx=%08lX ecx=%08lX edx=%08lX esi=%08lX edi=%08lX\r\n",
                  (unsigned long)GetTickCount(), a1,
                  (unsigned long)c->Esp, (unsigned long)c->Ebp, (unsigned long)c->Eax,
                  (unsigned long)c->Ebx, (unsigned long)c->Ecx, (unsigned long)c->Edx,
                  (unsigned long)c->Esi, (unsigned long)c->Edi);
        cwrite(line);
    }

    wsprintfA(line, "[%lu] [CRASH]   最后探针=%s(%d) 距现在=%lu ms\r\n",
              (unsigned long)GetTickCount(),
              (cur >= 0 && cur < CRASH_PROBE_MAX) ? kProbeName[cur] : "none", cur,
              (unsigned long)(cur >= 0 ? GetTickCount() - g_probe_last_tick[cur] : 0));
    cwrite(line);

    /* 各探针命中次数, 判断"崩之前动过哪些钩子" */
    {
        int i, n = 0;
        char part[48];
        wsprintfA(line, "[%lu] [CRASH]   探针计数:", (unsigned long)GetTickCount());
        cwrite(line);
        for (i = 0; i < 9; i++) {
            if (!g_probe_hits[i]) continue;
            wsprintfA(part, " %s=%ld", kProbeName[i], (long)g_probe_hits[i]);
            cwrite(part);
            n++;
        }
        cwrite(n ? "\r\n" : " (一个都没进)\r\n");
    }

    /* 栈回溯: 沿 ESP 往上扫, 挑出落在模块里的候选返回地址。
     * EIP 掉进空闲页时, 光看寄存器没用, 只有返回地址链能说明"从哪跳过来的"。 */
    if (c) {
        DWORD *sp = (DWORD *)(DWORD_PTR)c->Esp;
        int i, found = 0;
        char a3[300];
        MEMORY_BASIC_INFORMATION mbi;

        if (VirtualQuery((LPCVOID)c->Esp, &mbi, sizeof(mbi)) && mbi.State == MEM_COMMIT) {
            wsprintfA(line, "[%lu] [CRASH]   栈回溯(ESP=%08lX):", (unsigned long)GetTickCount(),
                      (unsigned long)c->Esp);
            cwrite(line);
            for (i = 0; i < 96 && found < 6; i++) {
                DWORD v = sp[i];
                HMODULE hm = NULL;
                if (v < 0x10000) continue;
                if (!GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS |
                                        GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                                        (LPCSTR)(DWORD_PTR)v, &hm) || !hm) continue;
                addr_info(v, a3, sizeof(a3));
                wsprintfA(line, " [+%02X]%s", (unsigned)i * 4, a3);
                cwrite(line);
                found++;
            }
            cwrite(found ? "\r\n" : " (没有候选返回地址, 栈可能已损坏)\r\n");
        }
    }

    InterlockedIncrement(&g_nlines);
    cflush();
    InterlockedExchange(&g_in_hdl, 0);
}

static LONG CALLBACK on_veh(EXCEPTION_POINTERS *ep)
{
    DWORD code = ep->ExceptionRecord->ExceptionCode;
    DWORD addr = (DWORD)(DWORD_PTR)ep->ExceptionRecord->ExceptionAddress;

    /* 只关心真正的错误; 调试输出(0x4001xxxx)/C++异常 一律放过 */
    if (code < 0xC0000000u) return EXCEPTION_CONTINUE_SEARCH;
    if (code == 0xE06D7363u) return EXCEPTION_CONTINUE_SEARCH;

    /* 去重: 同一个地址反复 AV (游戏用 SEH 探测指针) 只记第一次 + 累计数 */
    if (code == g_last_code && addr == g_last_addr) {
        if (++g_dup != 32) return EXCEPTION_CONTINUE_SEARCH;
        g_dup = 0;
        {
            char line[128];
            wsprintfA(line, "[%lu] [CRASH] (同一地址再次触发 32 次, 计数归零)\r\n",
                      (unsigned long)GetTickCount());
            cwrite(line);
        }
        return EXCEPTION_CONTINUE_SEARCH;
    }
    g_last_code = code;
    g_last_addr = addr;
    g_dup = 0;

    dump_ctx("first-chance", ep);
    return EXCEPTION_CONTINUE_SEARCH;
}

static LONG WINAPI on_uef(EXCEPTION_POINTERS *ep)
{
    dump_ctx("UNHANDLED(进程即将终止)", ep);
    return EXCEPTION_CONTINUE_SEARCH;   /* 交给 BugTrap / 系统继续处理 */
}

void vib_crash_install(void)
{
    const wchar_t *p = vib_log_path_w();

    if (p && p[0] && g_ch == INVALID_HANDLE_VALUE) {
        g_ch = CreateFileW(p, FILE_APPEND_DATA, FILE_SHARE_READ | FILE_SHARE_WRITE,
                           NULL, OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    }
    if (g_ch == INVALID_HANDLE_VALUE) return;
    SetFilePointer(g_ch, 0, NULL, FILE_END);

    SetUnhandledExceptionFilter(on_uef);
    AddVectoredExceptionHandler(1, on_veh);

    {
        /* 记下自己的模块范围: 崩溃时一眼看出"是不是崩在我们 DLL 里" */
        HMODULE self = NULL;
        char line[192];
        if (GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS |
                               GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                               (LPCSTR)(DWORD_PTR)&vib_crash_install, &self) && self) {
            wsprintfA(line, "[CRASH] 本 DLL: base=%08lX 到 %08lX (EIP 落在此区间即为我们的代码)",
                      (unsigned long)(DWORD_PTR)self,
                      (unsigned long)((DWORD_PTR)self + 0x20000));
            vib_log(LOG_INFO, "%s", line);
        }
    }

    vib_log(LOG_INFO, "[CRASH] 取证已启用 (VEH+UEF), 崩溃会写进本日志");
}

/* 给采集线程用: 判断某探针是否在最近 ms 内进过 */
DWORD vib_dbg_probe_age(int idx)
{
    if (idx < 0 || idx >= CRASH_PROBE_MAX) return 0xFFFFFFFFu;
    if (!g_probe_last_tick[idx]) return 0xFFFFFFFFu;
    return GetTickCount() - g_probe_last_tick[idx];
}
