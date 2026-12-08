#ifndef S4A21_HOOKS_H
#define S4A21_HOOKS_H
/* ============================================================
 * 采集层接口: inline hook 引擎 + 事件源
 * ------------------------------------------------------------
 * 分工(与 90JP 一致):
 *   hooks.c      —— 找地址、验签名、装钩、把游戏里的动作翻译成 VibEvent
 *   dfovib.c     —— 日志 / 共享内存 / 环 / 采集线程 / 导出 / DllMain
 *   本文件只声明两边交界处的东西, 不放实现细节。
 * ============================================================ */
#include <windows.h>
#include "s4a21_addrs.h"

/* ---- 日志等级 ---- */
#define LOG_ERR   1
#define LOG_INFO  2
#define LOG_DIAG  3

/* ---- 由 dfovib.c 提供 ---- */
void  vib_log(int level, const char *fmt, ...);
void  vib_emit(int type, DWORD strength, DWORD count);   /* 写共享内存环 */

extern int   g_cfg_emit;        /* 1 = 上报事件, 0 = 只写日志 */
extern int   g_cfg_loglevel;    /* 0..3 */
extern DWORD g_cfg_local_actor; /* 本机 actorId, 0 = 未知(此时不发位置/掉血事件) */
extern int   g_cfg_hooks;       /* 1 = 装钩(默认), 0 = 只加载不装钩(隔离测试用) */
extern DWORD g_cfg_probe_mask;  /* bit i = 第 i 个探针是否安装(默认 0x3FF 全开) */
extern int   g_cfg_aerial;      /* 1 = 发 VEV_AERIAL(18); 默认 0(90JP 已停发) */

/* ---- 由 vib_crash.c 提供: 崩溃取证 ---- */
void  vib_crash_install(void);
void  vib_dbg_probe(int idx);           /* dispatch 入口调用, 记录"最后进了哪个探针" */
LONG  vib_dbg_probe_hits(int idx);
DWORD vib_dbg_probe_age(int idx);       /* 距上次进入多少 ms, 没进过返回 0xFFFFFFFF */

/* ---- 由 hooks.c 提供, 供汇编桩调用 ----
 * 注意: 这些函数跑在游戏线程里, 只允许做定长运算 + 一次环写入,
 *       不允许 Sleep / 文件 I/O / 加锁等待。 */
void  __cdecl vib_dispatch_hit(DWORD rec, DWORD nameObj, DWORD dmgLo, DWORD dmgHi, DWORD ts);
void  __cdecl vib_dispatch_back(DWORD actor);   /* PEEK: 背击判定被调用 */
void  __cdecl vib_dispatch_die(void);
void  __cdecl vib_dispatch_rank(void);
void  __cdecl vib_dispatch_hp(void);
void  __cdecl vib_dispatch_move(void);
void  __cdecl vib_dispatch_startmap(void);
void  __cdecl vib_dispatch_shake(DWORD str_bits, DWORD dur_ms, DWORD prio,
                                 DWORD enable, DWORD fscale_bits,
                                 DWORD retaddr, DWORD cam);
void *__cdecl vib_dispatch_dstr(const char *enc, int charset);
void  __cdecl vib_dispatch_font(DWORD bits, DWORD retaddr);

/* ---- 采集层生命周期 ---- */
int   hooks_install(void);
void  hooks_uninstall(void);
void  hooks_tick(DWORD now);      /* 采集线程周期调用: 只做保活/统计, 不发事件 */
void  hooks_poll_rank(void);      /* 轮询战斗中评分等级(0=SSS..8), 采集线程调用 */
void  hooks_poll_slots(void);     /* 轮询槽评分(命中第一击/破甲), 采集线程调用 */

#endif /* S4A21_HOOKS_H */
