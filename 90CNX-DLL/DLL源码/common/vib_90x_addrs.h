#ifndef VIB_90X_ADDRS_H
#define VIB_90X_ADDRS_H
/* ============================================================
 * 90 系新版 (90CNX / 95CN) 震动锚点表  —— 90JP 对标修补版
 * 通过 -DVIB_PROFILE_90CNX 或 -DVIB_PROFILE_95CN 选择剖面
 *
 * 定位方法（可复现，不依赖 IDA 库）：
 *   1) 通知表还原：push 0; push handler; push id; mov ecx,esi; call
 *   2) 结构签名：以 90CN 已知函数为模板，遮蔽绝对地址后做通配符扫描
 *   3) 逐条反汇编核对参数布局（work/jp_audit.py，只读 EXE）
 *
 * ★90JP 对标新增(VX_SEASON_SHAKE / VX_CAM_SETTER / VX_RANKDMG_VSLOT 等):
 *   证据见 研究文档/90JP对标_*_覆盖与差异.md，全部为 EXE 字节级实测。
 *   不确定的通道一律只登记地址，不默认发射。
 * ============================================================ */

#if defined(VIB_PROFILE_90CNX)
/* ---------------- 90CNX  DNF.exe (112,930,816B, TP 保护, 94 段) ---------------- */
#define VIB_PROFILE_NAME        "90CNX"

#define VX_DAMAGE_FONT          0x01691C70u   /* 飘字 initializer(thiscall); initializer arg5 = creator arg6 = 类型位 */
#define VX_DAMAGE_FONT_SIG      { 0x55,0x8B,0xEC,0x6A,0xFF,0x68,0x5F,0xC5 }
#define VX_DAMAGE_FONT_SIG10    { 0x55,0x8B,0xEC,0x6A,0xFF,0x68,0x5F,0xC5,0x01,0x04 }
#define VX_FONT_CREATOR         0x01693F50u   /* cdecl creator; 唯一直接调用 initializer @0x01694100, 29 调用点 */
#define VX_SHAKE_CONVERGE       0x02907630u   /* =90JP idx5 shakeCore; [ebp+24] 标志位; 90JP 零发射, 仅日志 */
#define VX_SHAKE_CONV_SIG       { 0x55,0x8B,0xEC,0x8A,0x45,0x24,0x56,0x8B }
#define VX_SHAKE_CONV_SIG11     { 0x55,0x8B,0xEC,0x8A,0x45,0x24,0x56,0x8B,0xF1,0x84,0xC0 }
#define VX_DIE_MONSTER          0x01FFF730u   /* 通知 0x26 DIE_MONSTER handler; 帧 0x574 */
#define VX_DIE_MONSTER_SIG      { 0x55,0x8B,0xEC,0x6A,0xFF,0x68,0x20,0x5E }
#define VX_DIE_MONSTER_SIG10    { 0x55,0x8B,0xEC,0x6A,0xFF,0x68,0x20,0x5E,0x0F,0x04 }
#define VX_USER_POSITION        0x01FC43A0u   /* 通知 0x16 USER_POSITION handler; 帧 0x214 */
#define VX_USER_POS_SIG         { 0x55,0x8B,0xEC,0x81,0xEC,0x14,0x02 }
#define VX_USER_POS_SIG9        { 0x55,0x8B,0xEC,0x81,0xEC,0x14,0x02,0x00,0x00 }

#define VX_ARG_SHIFT            0             /* 栈参相对 90CN 的 4 字节位移 */
#define VX_TEXT_LO              0x00401000u
#define VX_TEXT_HI              0x071682DFu
#define VX_SHAKE_FIELD_OFF      0x7B4

/* ---- ★90JP idx8 等价：赛季额外震屏 setter ----
 * 90CNX 调用点 0x0142BA43: push 750(0x2EE); push 4; call 单例 -> mov ecx,eax
 *   -> call 0x2524FB0 -> mov ecx,eax -> call 0x02904F00。
 * 函数体写 [esi+0x114]/[esi+0x118]=振幅, [esi+0x11C]=时长, 与 90JP
 *   0x01EC95E0 写 [scene+0x118]/[+0x11C]/[+0x120] 逐指令同构。
 * 序言 55 8B EC 8B 45 0C 53 56 8B F1 (10 字节完整指令边界, 下一条 57)。 */
#define VX_SEASON_SHAKE         0x02904F00u
#define VX_SEASON_SIG10         { 0x55,0x8B,0xEC,0x8B,0x45,0x0C,0x53,0x56,0x8B,0xF1 }
/* ---- ★90JP idx7 相机直接写 setter（诊断专用，发布版不装）----
 * 0x029078C0: 55 8B EC 51 8A 45 08 56 8B F1 3A 86 E1 07 00 00
 *   cmp al,[esi+0x7E1] — 与 JP +0x7E5 同类词条标志位。 */
#define VX_CAM_SETTER           0x029078C0u
#define VX_CAM_SETTER_SIG10     { 0x55,0x8B,0xEC,0x51,0x8A,0x45,0x08,0x56,0x8B,0xF1 }

/* ---- 评分系统（RATING/RANKING/KILLPOINT 通道）----
 * 定位路径：RANK_LEVEL 调用点里 `mov ecx,ds:[G]` 即评分对象全局。 */
#define VX_SCORE_PTR            0x056A1B74u   /* 镜像 20+ 处 mov ecx,[..] 实证 */
#define VX_FN_SCORE_DMG         0x028B35B0u   /* 56 8B F1 E8 28 DB 0A 00 85 C0 ... */
#define VX_FN_RANK_LEVEL        0x028B0820u   /* 55 8B EC 8B 81 E8 0B 00 00 85 C0 ... */
#define VX_FN_SLOT_SCORE        0x028B2140u   /* 55 8B EC 8B 55 08 83 FA FF 0F 84 ... */
#define VX_RANKDMG_VSLOT        0xC80u        /* rank_dmg 内部虚槽 @0x028B35C7: 8B 82 80 0C 00 00 */
#define VX_SCORE_DMG_SIG10      { 0x56,0x8B,0xF1,0xE8,0x28,0xDB,0x0A,0x00,0x85,0xC0 }
#define VX_RANK_LEVEL_SIG10     { 0x55,0x8B,0xEC,0x8B,0x81,0xE8,0x0B,0x00,0x00,0x85 }
#define VX_SLOT_SCORE_SIG10     { 0x55,0x8B,0xEC,0x8B,0x55,0x08,0x83,0xFA,0xFF,0x0F }

/* ---- 震屏簇（SCREEN/DIRECT 零发射，仅登记不安装）---- */
#define VX_SHAKE_SCREEN         0x02908D30u   /* =90JP idx6 shakeScreen: 55 8B EC 8B 45 2C */
#define VX_SHAKE_DIRECT         0x02909350u
#define VX_SHAKE_INPUT          0x036371C0u   /* [shake screen] 词条执行器 */

/* ---- ★BOSS 专用信号（用户决策：只登记，不接 VEV_FINAL_KILL）----
 * 6 个调用点 push 30/push 6000 + BOSS 门禁 cmp byte [obj+0x784],0:
 *   0x01CA7212 / 0x02691F29 / 0x0269D993 / 0x0278F82C / 0x0280581D / 0x0312A5D1
 * 前 4 个 -> 0x02047360(单例 getter) -> 0x02046F10 -> 0x02907E80(VM 跳板)
 * 后 2 个 -> 0x02907E80 直接。VM 跳板在 .rebuild 段内二次跳转, 不做函数入口 hook。 */
#define VX_BOSS_SIGNAL_OBS      0x01CA7212u   /* 观测点(调用点), 非函数入口 */
#define VX_BOSS_SIGNAL_COUNT    6

/* ---- 玩家对象访问器（走路/速度用）----
 * 0x029610E0: mov eax,[0x57B6FB4] / test / jnz / mov eax,[0x57B6FB0] / retn */
#define VX_PLAYER_ACC           0x029610E0u
#define VX_PLAYER_ACC_SIG12     { 0xA1,0xB4,0x6F,0x7B,0x05,0x85,0xC0,0x75,0x05,0xA1,0xB0,0x6F }
#define VX_PL_XOFF              0xD0          /* float X */
#define VX_PL_YOFF              0xD4
#define VX_PL_HP_OFF            0xCD8         /* 90JP 单位当前 HP（本版结构同族，log-only） */

#elif defined(VIB_PROFILE_95CN)
/* ---------------- 95CN  DNF95__h2_20261003.exe (106,881,024B, TP, .tvm0 VM 段) ---------------- */
#define VIB_PROFILE_NAME        "95CN"

#define VX_DAMAGE_FONT          0x019F0D00u   /* 飘字 initializer; flag 在 [ebp+0x1C](arg6) */
#define VX_DAMAGE_FONT_SIG      { 0x55,0x8B,0xEC,0x6A,0xFF,0x68,0x61,0x03 }
#define VX_DAMAGE_FONT_SIG10    { 0x55,0x8B,0xEC,0x6A,0xFF,0x68,0x61,0x03,0xC1,0x04 }
#define VX_FONT_CREATOR         0x019F3150u   /* cdecl creator; 唯一直接调用 initializer @0x019F3315 */
#define VX_SHAKE_CONVERGE       0x02D23F20u   /* =90JP idx5 shakeCore；写 [esi+0x7F0] */
#define VX_SHAKE_CONV_SIG       { 0x55,0x8B,0xEC,0x8A,0x45,0x24,0x56,0x8B }
#define VX_SHAKE_CONV_SIG11     { 0x55,0x8B,0xEC,0x8A,0x45,0x24,0x56,0x8B,0xF1,0x84,0xC0 }
#define VX_DIE_MONSTER          0x02395310u   /* 通知 0x26 handler */
#define VX_DIE_MONSTER_SIG      { 0x55,0x8B,0xEC,0x6A,0xFF,0x68,0x11,0x0D }
#define VX_DIE_MONSTER_SIG10    { 0x55,0x8B,0xEC,0x6A,0xFF,0x68,0x11,0x0D,0xCF,0x04 }
#define VX_USER_POSITION        0x023552A0u   /* 通知 0x16 handler */
#define VX_USER_POS_SIG         { 0x55,0x8B,0xEC,0x81,0xEC,0x14,0x02 }
#define VX_USER_POS_SIG9        { 0x55,0x8B,0xEC,0x81,0xEC,0x14,0x02,0x00,0x00 }

#define VX_ARG_SHIFT            1             /* 比 90CN 多一个 4 字节栈参 */
#define VX_TEXT_LO              0x00401000u
#define VX_TEXT_HI              0x07B0F000u
#define VX_SHAKE_FIELD_OFF      0x7F0

/* ---- ★90JP idx8 等价：赛季额外震屏 setter ----
 * 95CN 调用点 0x0173C7EB: push 750; ...; push 4; -> 0x02330FF0(单例)
 *   -> 0x028F9E20 -> 0x02D21580。函数体写 [esi+0x114]/[+0x118]/[+0x11C]。
 * 序言与 90CNX / 90JP 逐字节相同。 */
#define VX_SEASON_SHAKE         0x02D21580u
#define VX_SEASON_SIG10         { 0x55,0x8B,0xEC,0x8B,0x45,0x0C,0x53,0x56,0x8B,0xF1 }
#define VX_CAM_SETTER           0x02D241C0u   /* cmp al,[esi+0x81D]（诊断专用，发布版不装） */
#define VX_CAM_SETTER_SIG10     { 0x55,0x8B,0xEC,0x51,0x8A,0x45,0x08,0x56,0x8B,0xF1 }

/* ---- 评分系统 ---- */
#define VX_SCORE_PTR            0x062EE24Cu   /* BSS 全局；镜像 20+ 处 8B 0D 4C E2 2E 06 实证 */
#define VX_FN_SCORE_DMG         0x02CCD500u   /* 56 8B F1 E8 28 52 0B 00 85 C0 ... */
#define VX_FN_RANK_LEVEL        0x02CCA710u
#define VX_FN_SLOT_SCORE        0x02CCC050u
#define VX_RANKDMG_VSLOT        0xD60u        /* @0x02CCD517: 8B 82 60 0D 00 00 */
#define VX_SCORE_DMG_SIG10      { 0x56,0x8B,0xF1,0xE8,0x28,0x52,0x0B,0x00,0x85,0xC0 }
#define VX_RANK_LEVEL_SIG10     { 0x55,0x8B,0xEC,0x8B,0x81,0xE8,0x0B,0x00,0x00,0x85 }
#define VX_SLOT_SCORE_SIG10     { 0x55,0x8B,0xEC,0x8B,0x55,0x08,0x83,0xFA,0xFF,0x0F }

/* ---- 震屏簇 ---- */
#define VX_SHAKE_SCREEN         0x02D256A0u
#define VX_SHAKE_DIRECT         0x02D25CE0u
#define VX_SHAKE_INPUT          0u            /* 未定位：90CN 的特征指令序列在 95CN 完全不存在 */

/* ---- ★BOSS 专用信号（只登记，不接 VEV_FINAL_KILL）----
 * 9 个调用点 push 30/push 6000: 0x005D4588 / 0x0201CCB2 / 0x02A7FD39 /
 * 0x02A8C2D4 / 0x02B92847 / 0x02C1F41D / 0x02C5CAD7 / 0x02C5CB8F / 0x035446A1
 * 主目标 0x023E3D70(单例 getter) -> 0x02D24780(VM 跳板, 禁止函数入口 hook)。 */
#define VX_BOSS_SIGNAL_OBS      0x0201CCB2u
#define VX_BOSS_SIGNAL_COUNT    9

#define VX_PLAYER_ACC           0x02D82730u
#define VX_PLAYER_ACC_SIG12     { 0xA1,0x9C,0xA4,0x43,0x06,0x85,0xC0,0x75,0x05,0xA1,0x98,0xA4 }
#define VX_PL_XOFF              0xD0
#define VX_PL_YOFF              0xD4
#define VX_PL_HP_OFF            0xCD8

#else
#error "必须定义 VIB_PROFILE_90CNX 或 VIB_PROFILE_95CN"
#endif

/* ============================================================
 * 玩家/评分对象字段偏移（90CN 四轮实证，两版通用）
 * ============================================================ */
#define VX_PL_KILL_OFF          0x5DA0    /* 释放技能标志 0/1（上升沿 = 一次施放） */
#define VX_PL_SPEED_OFF         0x9A8     /* 移动速度（XOR 加密，本版未启用） */
#define VX_VT_SLOT_OFF          0xC54     /* 玩家虚表：槽号 getter（返回 0~7） */
#define VX_SCORE_KILLPOINT      0xC0C     /* 评分点（累积，满后归零循环） */
#define VX_SCORE_DMG_FIELD      0xBE8     /* rank_dmg / rank_level 共同字段 */
#define VX_SCORE_FIELD_C10      0xC10

/* ---- 90JP 单一主分类优先级（单一事实源：FONT_BITS / dispatch / dump 共用）---- */
#define VX_FONT_BIT_DOT         0x20u
#define VX_FONT_BIT_SPC         0x10u
#define VX_FONT_BIT_STATE       0x08u
#define VX_FONT_BIT_FX          0x04u
#define VX_FONT_BIT_HIT         0x01u
#define VX_FONT_BIT_HURT        0x02u
#define VX_FONT_BIT_DSTR        0x40u     /* dstr 文本位，不参与分类 */

#endif /* VIB_90X_ADDRS_H */
