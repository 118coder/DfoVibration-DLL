#ifndef S4A21_HOOKS_H
#define S4A21_HOOKS_H
/* ============================================================
 * S4A21 采集: inline hook 引擎 + 探针分发 + 采集线程体
 * ============================================================ */
#include <windows.h>
#include "s4a21_addrs.h"

/* 日志(定义在 vib_dll.c) */
void vib_log(const char *fmt, ...);
/* 事件上报(定义在 vib_dll.c): 写共享内存环形队列 */
void vib_collect(int type, DWORD strength, DWORD tick, DWORD count);

/* 配置(定义在 vib_dll.c) */
extern int g_cfg_emit;      /* 0 = 全静音标定(默认), 1 = 发事件 */
extern int g_cfg_diag;      /* 1 = 诊断日志(锚点转储/文本流/对象快照) */
extern int g_cfg_pdump_sec; /* 对象快照间隔秒, 0=关 */
extern int g_cfg_diff_sec;  /* 差分扫描间隔秒(只报变化的 dword), 0=关 */
extern int g_cfg_mark_enable;  /* 1 = 允许标记键(默认 1) */
extern int g_cfg_mark_key_a;   /* 标记键 A 的 VK 码, 默认 0x78=F9 */
extern int g_cfg_mark_key_b;   /* 标记键 B 的 VK 码, 默认 0x79=F10 */

/* ---- 汇编 stub 入口(probe_stubs.s) ----
 * 参数顺序: (idx, thi, a1..a5, ret) —— thiscall/cdecl 通用 */
void __cdecl vib_ploga(int idx, DWORD thi, DWORD a1, DWORD a2, DWORD a3,
                       DWORD a4, DWORD a5, DWORD ret);

/* ---- 采集线程体(每 ~6ms 调用一次) ---- */
void collector_poll(void);

/* ---- 探针各自的状态日志(人工核对用) ---- */
void probe_dump_status(void);

/* 事件计数(给 [PERF] 心跳用) */
extern volatile LONG g_cnt_dmg;        /* 伤害聚合器调用次数 */
extern volatile LONG g_cnt_dmg_player; /* 其中来源名==本地角色 */
extern volatile LONG g_cnt_shake;      /* 震屏探针命中次数 */
extern volatile LONG g_cnt_text;       /* TextOutW 文本条数 */
extern volatile LONG g_cnt_str;        /* dstr 字符串解码调用次数 */
extern volatile LONG g_cnt_die;        /* 怪物死亡通知次数 */
extern volatile LONG g_cnt_hp;         /* 受击 HP 通知次数 */
extern volatile LONG g_cnt_rank;       /* 结算评级通知次数 */
extern volatile LONG g_cnt_back;       /* 背击判定次数 */
extern volatile LONG g_cnt_move;       /* 位置更新次数 */

#endif /* S4A21_HOOKS_H */
