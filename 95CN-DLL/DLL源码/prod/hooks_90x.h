#ifndef VIB_HOOKS_90X_H
#define VIB_HOOKS_90X_H
/* ============================================================
 * 90 系新版 hook 引擎接口 —— 90JP 对标修补版
 *   stub 顺序固定:
 *     0=FONT  1=SHAKE_CONVERGE(Camera.Event)  2=DIE_MONSTER  3=USER_POSITION
 *     4=SEASON_SHAKE(VEV_KILL)  5=SHAKE_SCREEN(仅日志)  6=CAM_SETTER(仅诊断)
 *   装钩前逐字节签名门禁；hookLen 由 capstone 离线审计(work/audit_hooklen.py)
 *   + 运行时指令边界校验双重保证；含 rel32 的序言拒绝安装。
 * ============================================================ */
#include <windows.h>

#define VIB_MAX_HOOKS 7

int  hooks_install(const DWORD *targets, int count);
void hooks_uninstall(void);
int  hooks_active(void);
int  hooks_count(void);

/* ---- stub 0: 伤害飘字（90JP idx4, arg6 单一主分类 + 6ms 冲刷）---- */
void __cdecl vib_dispatch_font_hit(void *obj, DWORD a2, DWORD a3, DWORD a4,
                                   DWORD a5, DWORD a6, int type);
/* 冲刷线程每 6ms 调一次；把 6 个分类桶按 count 聚合发出 */
void vib_flush_font(void);
/* stub 0 在 hook 内捕获 retaddr（写全局，不打日志） */
extern volatile DWORD g_vibFontRet;

/* ---- stub 1: 相机震动汇聚（Camera.Event）---- */
void __cdecl vib_dispatch_shake(void *obj, DWORD strength_bits, DWORD time_ms,
                                DWORD retaddr, DWORD enable, DWORD layer, DWORD overrideFlag);
/* ---- stub 2: 怪物死亡（通知 0x26 handler, 90JP idx9 同族）---- */
void __cdecl vib_dispatch_die(void *obj, int type);
/* ---- stub 3: 用户位置包（通知 0x16 handler）---- */
void __cdecl vib_dispatch_walk(void *obj, int type);
/* ---- stub 4: 赛季额外震屏 setter（90JP idx8）-> VEV_KILL(21) ---- */
void __cdecl vib_dispatch_season_shake(void *obj, DWORD amp, DWORD dur, DWORD retaddr);
/* ---- stub 5: [shake screen] 收口（90JP idx6，仅日志）---- */
void __cdecl vib_dispatch_shake_screen(void *obj, DWORD strength_bits, DWORD time_ms, DWORD retaddr);
/* ---- stub 6: 相机直接写 setter（90JP idx7，诊断专用，仅日志）---- */
void __cdecl vib_dispatch_cam_setter(void *obj, DWORD flag, DWORD strength_bits);

/* 行走停止判定（collector 线程每 6ms 调用） */
void vib_poll_walk_stop(void);

/* 评分等级轮询（collector 线程调用，内部 50ms 节流）-> VEV_RANKING */
void vib_poll_rank(void);

/* 字段轮询：释放技能 / 评分点 / 破甲 / 凌空 */
void vib_poll_skill(void);
void vib_poll_killpoint(void);
void vib_poll_armor_aerial(void);
void vib_poll_fields(void);

/* ---- 90JP 对标配置开关（dfovib_90x.c 从同目录 DfoVibration.ini 读取）----
 * 默认全部关闭 = 90JP 发布版行为；需要校准时打开。 */
extern int g_vxDiag;          /* 诊断日志，等价于 90JP g_jp_diag 哨兵 */
extern int g_cameraEvent;
extern int g_vxLegacyShake;   /* 1 = 恢复 shakeCore -> VEV_CRIT_SHAKE(25) */
extern int g_vxFinalKill;     /* 1 = BOSS 信号 -> VEV_FINAL_KILL(17)（用户默认不接）*/
extern int g_vxAerial;        /* 1 = 槽10+14 -> VEV_AERIAL(18)（90JP 停发）*/
extern int g_vxSelfStateFilt; /* 1 = 按 retaddr 整条丢弃自身状态流 */
extern DWORD g_vxSelfStateRet;/* 待实测填入本版等价 retaddr（0=未定位，不启用） */

/* 诊断计数 */
void vib_get_counts(LONG *font, LONG *shake, LONG *die, LONG *walk);
void vib_get_counts_ex(LONG *rank);
void vib_get_counts_fields(LONG *skill, LONG *kp, LONG *armor, LONG *aerial);
void vib_get_counts_new(LONG *season, LONG *cam, LONG *screen);

extern void *vib_tramp_0, *vib_tramp_1, *vib_tramp_2, *vib_tramp_3,
             *vib_tramp_4, *vib_tramp_5, *vib_tramp_6;

#endif
