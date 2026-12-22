#ifndef VIB_HOOKS_H
#define VIB_HOOKS_H

/* ============================================================
 * 90JP(ARAD.exe) inline hook 引擎 + 采集分发接口
 * 架构承自 90US hooks.c; 地址/序言/hookLen 全部换成 JP 实测值。
 * ============================================================ */
#include <windows.h>

#define VIB_MAX_HOOKS 16

/* 安装 hook: targets 为目标函数地址数组。
 * 每个目标按 JP 探针表(probe 描述)取 sig 与 hookLen, 校验通过才装。
 * 返回: 成功安装的数量 */
int  hooks_install(const DWORD *targets, int count);

/* 全部卸载(还原原始字节) */
void hooks_uninstall(void);

/* 是否已安装 */
int  hooks_active(void);

/* ---------------- 采集分发(汇编 stub 调用, 游戏线程上下文, 必须极短) ----------------
 * 分发器一律先做计数器原子自增(纳秒级), 由采集线程 vib_flush_counts 冲刷,
 * 与 90US 的"hook 只计数 / 聚合冲刷"模型一致。 */

/* 飘字创建入口(cdecl): obj=creator arg1, a2=creator arg5, a3=creator arg2,
 * a6 = creator arg6 = 类型标志位(位掩码), retaddr = 返回地址 */
void __cdecl vib_dispatch_common_hit(void *obj, DWORD a2, DWORD a3, DWORD a6, DWORD retaddr);

/* 震屏核心 / 震屏收口(idx5/6): 参数为强度/时间位模式 */
void __cdecl vib_dispatch_shake(int idx, DWORD str_bits, DWORD time_ms, DWORD retaddr);

/* 怪物死亡上报(thiscall): obj = 怪物对象 */
void __cdecl vib_dispatch_targetdie(void *obj);

/* 赛季震屏 setter: 原生振幅 4 / 时长 750ms -> VEV_KILL(21) */
void __cdecl vib_dispatch_season(void *obj, DWORD amp, DWORD dur);

/* 相机写 setter(词条震屏): 强度/标志位(诊断保留, 发布版零发射) */
void __cdecl vib_dispatch_camsetter(void *obj, DWORD flag, DWORD str_bits);

/* BOSS 击杀震屏 -> VEV_FINAL_KILL(17) */
void __cdecl vib_dispatch_bosskill(void *obj, DWORD is_self, DWORD retaddr);

/* 评分等级写入分发(轮询侧已直接发事件, 此函数保留供 hook 扩展) */
void __cdecl vib_dispatch_rank(void *obj, DWORD level);

/* ---------------- 轮询采集(采集线程调用, 只读/门禁后裸调) ---------------- */
void vib_flush_rank(void);        /* 评分等级(rank_dmg+rank_level, 带门禁) */
void vib_flush_rank_extra(void);  /* 评分点累加器 + 槽评分 */
void vib_poll_move(void);         /* 移动: 明文坐标差分 -> VEV_MOVE */
void vib_flush_counts(void);      /* FONT 六位计数桶冲刷(6ms) */

/* 评分槽诊断快照: 8 类 × 17 槽全量打日志(仅 JP_SLOT_DIAG=1 时有效, 否则空函数) */
void vib_diag_slot_snapshot(void);

/* 供汇编引用的每-hook trampoline 地址(见 hooks.c 的 g_probeVars) */
extern void *vib_tramp_0;
extern void *vib_tramp_1;
extern void *vib_tramp_2;
extern void *vib_tramp_3;
extern void *vib_tramp_4;
extern void *vib_tramp_5;
extern void *vib_tramp_6;

#endif /* VIB_HOOKS_H */
