#ifndef VIB_HOOKS_90X_H
#define VIB_HOOKS_90X_H
/* ============================================================
 * 90 系新版 hook 引擎接口
 *   insn_len 完整版（含 SIB 修复，90CN 四轮实测沿用）
 *   VirtualProtect 写还原；未知 opcode 拒绝安装
 *   stub 顺序固定: 0=FONT 1=SHAKE_CONVERGE 2=DIE_MONSTER 3=USER_POSITION
 * ============================================================ */
#include <windows.h>

#define VIB_MAX_HOOKS 4

int  hooks_install(const DWORD *targets, int count);
void hooks_uninstall(void);
int  hooks_active(void);
int  hooks_count(void);

/* ---- stub 0: 伤害飘字 ---- */
void __cdecl vib_dispatch_font_hit(void *obj, DWORD a2, DWORD a3, DWORD a4,
                                   DWORD a5, DWORD a6, int type);
/* ---- stub 1: 相机震动汇聚 ---- */
void __cdecl vib_dispatch_shake(void *obj, DWORD strength_bits, DWORD time_ms,
                                DWORD retaddr, int type);
/* ---- stub 2: 怪物死亡（通知 0x26 handler） ---- */
void __cdecl vib_dispatch_die(void *obj, int type);
/* ---- stub 3: 用户位置包（通知 0x16 handler）---- */
void __cdecl vib_dispatch_walk(void *obj, int type);

/* 行走停止判定（collector 线程每 10ms 调用） */
void vib_poll_walk_stop(void);

/* 评分等级轮询（collector 线程调用，内部 50ms 节流）-> VEV_RANKING */
void vib_poll_rank(void);

/* v0.3 字段轮询：释放技能 / 评分点 / 破甲 / 凌空（内部自带节流）
 *   释放技能  pl+0x5DA0 上升沿     -> VEV_KILL
 *   评分点    score+0xC0C 上升沿   -> VEV_KILLPOINT
 *   破甲/凌空 vt[0xC54] 槽号 + SLOT_SCORE -> VEV_ARMOR_BREAK / VEV_AERIAL */
void vib_poll_skill(void);
void vib_poll_killpoint(void);
void vib_poll_armor_aerial(void);
void vib_poll_fields(void);

/* 诊断计数 */
void vib_get_counts(LONG *font, LONG *shake, LONG *die, LONG *walk);
void vib_get_counts_ex(LONG *rank);
void vib_get_counts_fields(LONG *skill, LONG *kp, LONG *armor, LONG *aerial);

extern void *vib_tramp_0;
extern void *vib_tramp_1;
extern void *vib_tramp_2;
extern void *vib_tramp_3;

#endif
