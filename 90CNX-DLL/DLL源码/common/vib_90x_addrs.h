#ifndef VIB_90X_ADDRS_H
#define VIB_90X_ADDRS_H
/* ============================================================
 * 90 系新版 (90CNX / 95CN) 震动锚点表
 * 通过 -DVIB_PROFILE_90CNX 或 -DVIB_PROFILE_95CN 选择剖面
 *
 * 定位方法（可复现，不依赖 IDA 库）：
 *   1) 通知表还原：push 0; push handler; push id; mov ecx,esi; call
 *      -> noti_export.py 输出 id->handler（带 A21 服务端枚举名）
 *   2) 结构签名：以 90CN 已知函数为模板，遮蔽绝对地址后做通配符扫描
 *      -> sig_hunt.py，90CN 上 4/4 精确回中，再套到新版
 *   3) 逐条反汇编核对参数布局（quick_disasm.py，13 秒/113MB，不需全量建库）
 * ============================================================ */

#if defined(VIB_PROFILE_90CNX)
/* ---------------- 90CNX  DNF.exe (112,930,816B, TP 保护, 94 段) ---------------- */
#define VIB_PROFILE_NAME        "90CNX"

#define VX_DAMAGE_FONT          0x01691C70u   /* 伤害飘字创建; 帧 0x270; 参数 ebp+28/24/2C; retn 4 */
#define VX_DAMAGE_FONT_SIG      { 0x55,0x8B,0xEC,0x6A,0xFF,0x68,0x5F,0xC5 }
#define VX_SHAKE_CONVERGE       0x02907630u   /* 相机震动汇聚; [ebp+24] 标志位; retn 28h; 字段 [esi+7B4h] */
#define VX_SHAKE_CONV_SIG       { 0x55,0x8B,0xEC,0x8A,0x45,0x24,0x56,0x8B }
#define VX_DIE_MONSTER          0x01FFF730u   /* 通知 0x26 DIE_MONSTER handler; 帧 0x574 */
#define VX_DIE_MONSTER_SIG      { 0x55,0x8B,0xEC,0x6A,0xFF,0x68,0x20,0x5E }
#define VX_USER_POSITION        0x01FC43A0u   /* 通知 0x16 USER_POSITION handler; 帧 0x214 */
#define VX_USER_POS_SIG         { 0x55,0x8B,0xEC,0x81,0xEC,0x14,0x02 }

#define VX_ARG_SHIFT            0             /* 栈参相对 90CN 的 4 字节位移 */
#define VX_TEXT_LO              0x00401000u
#define VX_TEXT_HI              0x071682DFu
#define VX_SHAKE_FIELD_OFF      0x7B4

/* ---- 评分系统（RATING/RANKING 通道，对标 90US 最高频事件 VEV_RATING）----
 * 定位路径：RANK_LEVEL 签名命中 -> 反查其调用点 -> 调用点里 `mov ecx,ds:[G]` 即评分对象全局，
 *           `call X` 的 X 即"取当前伤害"函数。调用点 0x01F330E9 / 0x01F33169。
 * RANK_LEVEL(this, dmg) 语义：level = f(dmg / [this+0xBE8])，返回 0~8（越大越差，8=最低）。 */
#define VX_SCORE_PTR            0x056A1B74u   /* 评分对象全局 */
#define VX_FN_SCORE_DMG         0x028B35B0u   /* thiscall(score) -> 当前伤害 */
#define VX_FN_RANK_LEVEL        0x028B0820u   /* thiscall(score,dmg) -> 等级 0~8 */
#define VX_FN_SLOT_SCORE        0x028B2140u   /* thiscall(score,slot,idx) -> 槽值 double */

/* ---- 震屏簇（90CN 实测 SCREEN/DIRECT 零调用，仅登记不安装）---- */
#define VX_SHAKE_SCREEN         0x02908D30u
#define VX_SHAKE_DIRECT         0x02909350u
#define VX_SHAKE_INPUT          0x036371C0u   /* [shake screen] 词条执行器 */

/* ---- 玩家对象访问器（走路/速度用）----
 * 0x029610E0: mov eax,[0x57B6FB4] / test / jnz / mov eax,[0x57B6FB0] / retn
 * 定位路径：SCORE_DMG 开头 `call 0x29610E0` -> 该函数就是"取本地玩家"（两全局兜底）。
 * 直接调用它比自己选全局更稳（游戏自己维护优先级）。 */
#define VX_PLAYER_ACC           0x029610E0u
#define VX_PL_XOFF              0xD0          /* float X（0x014931F0 getter 实证） */
#define VX_PL_YOFF              0xD4

#elif defined(VIB_PROFILE_95CN)
/* ---------------- 95CN  DNF95__h2_20261003.exe (106,881,024B, TP, .tvm0 VM 段) ---------------- */
#define VIB_PROFILE_NAME        "95CN"

#define VX_DAMAGE_FONT          0x019F0D00u   /* 帧 0x25C; 参数 ebp+2C/28/30 = 比 90CN 整体 +4 */
#define VX_DAMAGE_FONT_SIG      { 0x55,0x8B,0xEC,0x6A,0xFF,0x68,0x61,0x03 }
#define VX_SHAKE_CONVERGE       0x02D23F20u   /* [ebp+24] 标志位; retn 30h; 字段 [esi+7F0h] */
#define VX_SHAKE_CONV_SIG       { 0x55,0x8B,0xEC,0x8A,0x45,0x24,0x56,0x8B }
#define VX_DIE_MONSTER          0x02395310u   /* 通知 0x26 handler（副本域主表 0x2398171 注册） */
#define VX_DIE_MONSTER_SIG      { 0x55,0x8B,0xEC,0x6A,0xFF,0x68,0x11,0x0D }
#define VX_USER_POSITION        0x023552A0u   /* 通知 0x16 handler（主表 0x237BF82 注册） */
#define VX_USER_POS_SIG         { 0x55,0x8B,0xEC,0x81,0xEC,0x14,0x02 }

#define VX_ARG_SHIFT            1             /* 比 90CN 多一个 4 字节栈参 */
#define VX_TEXT_LO              0x00401000u
#define VX_TEXT_HI              0x07B0F000u
#define VX_SHAKE_FIELD_OFF      0x7F0

/* ---- 评分系统（同 90CNX 路径：RANK_LEVEL 调用点 0x022B84B9 / 0x022B8545）---- */
#define VX_SCORE_PTR            0x062EE24Cu
#define VX_FN_SCORE_DMG         0x02CCD500u
#define VX_FN_RANK_LEVEL        0x02CCA710u
#define VX_FN_SLOT_SCORE        0x02CCC050u

/* ---- 震屏簇 ---- */
#define VX_SHAKE_SCREEN         0x02D256A0u   /* 入口带 6A 00 前置 push, 参数与 90CN 同布局 */
#define VX_SHAKE_DIRECT         0x02D25CE0u
#define VX_SHAKE_INPUT          0u            /* 未定位：90CN 的特征指令序列在 95CN 完全不存在 */

/* ---- 玩家对象访问器 ---- */
#define VX_PLAYER_ACC           0x02D82730u   /* mov eax,[0x643A49C] / jnz / mov eax,[0x643A498] / retn */
#define VX_PL_XOFF              0xD0
#define VX_PL_YOFF              0xD4

#else
#error "必须定义 VIB_PROFILE_90CNX 或 VIB_PROFILE_95CN"
#endif

/* ============================================================
 * 玩家/评分对象字段偏移（90CN 四轮实证，两版通用）
 * 静态验证：三个 EXE 里都能搜到对应 disp32 访问
 *   90CN  pl+5DA0: 0x24A18C0 / 0x251DBD4
 *   90CNX pl+5DA0: 0x2362B2D / 0x2362B39
 *   95CN  pl+5DA0: 0x2C7E960 / 0x2C7E9E5
 * 虚表槽 0xC54 是运行时数据偏移（DLL 读 vtable 内容再调），不需要静态出现，
 * 已加 in_text + 0..7 区间双重守卫，槽位不对会静默跳过，不会崩。
 * ============================================================ */
#define VX_PL_KILL_OFF          0x5DA0    /* 释放技能标志 0/1（上升沿 = 一次施放） */
#define VX_PL_SPEED_OFF         0x9A8     /* 移动速度（XOR 加密，本版未启用） */
#define VX_VT_SLOT_OFF          0xC54     /* 玩家虚表：槽号 getter（返回 0~7） */
#define VX_SCORE_KILLPOINT      0xC0C     /* 评分点（累积，满后归零循环） */

#endif /* VIB_90X_ADDRS_H */
