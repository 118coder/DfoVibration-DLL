#ifndef VIB_TARGET_OLD_H
#define VIB_TARGET_OLD_H
/* ============================================================
 * Version anchors - S1A12 (pure bytecode profile)
 * S1A12 (DNF.exe 46,264,320B) - bytecode-located profile, no IDB.
 * SENDER 0x4561E0 [HIGH] 816 E8 callers (#1 by far); 7 settle wide-strings converge.
 * BROADCAST 0x569D30 [HIGH] IDA-verified: HK_STYLE+HK_TECHNIC xrefs into this
 *   1119B/12-caller func; entry matches ACT5 broadcast shape 558BEC83EC0C8B4508535633DB.
 *   (OLD 0x569B90 was WRONG - byte-template false hit; replaced 2026-12-03.)
 * CAMSHAKE 0x566BA0 [HIGH] IDA-verified func entry, 75B, 131 callers.
 * DMGFONT 0x44A6C0 [HIGH] IDA-verified func entry, 662B, 20 callers, sig match.
 * ENC (2026-12-03 IDA): key global 0x013CAC9C, ctx global 0x013CAC98 (key=ctx+4,
 *   same layout as ACT1/ACT5); keymix sub_CA6FA0 writes 0xA1B2C3D4^(rand<<16|rand).
 * Strings are UTF-16LE (VIB_STR_WIDE=1).
 * UNRESOLVED(0) = skip explicitly; 8-byte signature check before hook.
 * ============================================================ */

#define VIB_TARGET_S1A12 90
#ifndef VIB_TARGET
#define VIB_TARGET VIB_TARGET_S1A12
#endif

#define VIB_ANCHOR_UNRESOLVED  0UL
#define VIB_ANCHOR_IS_SET(x)   ((x) != VIB_ANCHOR_UNRESOLVED)
#define VIB_HOOK_COUNT         13

#define VIB_TARGET_NAME "S1A12"
#define VIB_STR_WIDE 1
#define VIB_IMAGE_LO 0x00401000UL
#define VIB_IMAGE_HI 0x01C6E8E0UL
#define VIB_HIT_MERGE_MS 35
#define VIB_HIT_PROBE 0

#define TGT_HOOK_SENDER      0x004561E0UL
#define TGT_HOOK_BROADCAST   0x00569D30UL
#define TGT_HOOK_ACCUM       VIB_ANCHOR_UNRESOLVED
#define TGT_HOOK_VOICE       0x0056BE30UL  /* 技巧语音层(HK播报): 由 S2A3 0x5B9940 指纹匹配, jac 0.829, callers=1 与 S2A3 一致 */
#define TGT_HOOK_RESULT      0x005670E0UL  /* 结算震动实体: 由 S2A3 0x5B44E0 指纹匹配, jac=1.000, 尺寸同为 159B */
#define TGT_HOOK_FINALE      VIB_ANCHOR_UNRESOLVED
#define TGT_HOOK_ATHIT       VIB_ANCHOR_UNRESOLVED
#define TGT_HOOK_COMBOUI     VIB_ANCHOR_UNRESOLVED
#define TGT_HOOK_DMGFONT     0x004B9AE0UL  /* 伤害数字生成, 与 ACT1 sub_470ED0 同构 */
/* 通知 38 (DIE_MONSTER 怪物死亡) —— 2026-12-04 定案并启用
 * 依据链（四重，互相独立）：
 *   ① ACT12 服务端 proto/wire.cpp:21 —— "dispatcher sub_42AD5A, jump table 0x444990, default 0x444963"
 *   ② ACT12 服务端 handlers/combat.cpp:279 —— 注释原文 "A12 case 38 (0x43691A, drop loop head 0x436AD6)"
 *   ③ S1A12.i64 验证 —— sub_42AD5A 起点 0x42AD5A 大小 57379B(单巨型 switch);
 *      jmp ds:jpt_42ADC9[edi*4], opcode=u16@帧头+1, 上限 0x11F;
 *      跳表 0x444990: [0]=0x42ADD0(紧接 jmp 后) [0x19]=0x444963(=注释的 default 块) [0x26]=0x43691A
 *   ④ 独占性 —— 跳表 288 项/230 个不同目标, 指向 0x43691A 的编号**只有 0x26 一个**
 *      (58 个未注册编号共用 default 块, 不存在多个 opcode 落到同一 case 的情况)
 * 报文对齐: 客户端读 u16 key + u8 count, 服务端 combat.cpp:276 正是 U16 + U8, 零掉落两边都 6 字节。
 * hook 方式: 6 字节 patch (lea edx,[ebp-270h] 是完整指令), 该 case 只由 jmp 进入, 无顺序落入风险。 */
#define TGT_HOOK_NOTIFY38    0x0043691AUL
#define TGT_HOOK_STATUSTICK  VIB_ANCHOR_UNRESOLVED
#define TGT_HOOK_CRITEXIT    VIB_ANCHOR_UNRESOLVED
#define TGT_HOOK_CAMSHAKE    0x00566BA0UL

#define TGT_HOOKLEN_SENDER      7
#define TGT_HOOKLEN_BROADCAST   6
#define TGT_HOOKLEN_ACCUM       0
#define TGT_HOOKLEN_VOICE       5   /* 55 8B EC (push ebp;mov ebp,esp) + 6A FF (push -1) */
#define TGT_HOOKLEN_RESULT      9   /* 56 8B F1 (push esi;mov esi,ecx) + 8B 86 48 07 00 00 (mov eax,[esi+748h]) */
#define TGT_HOOKLEN_FINALE      0
#define TGT_HOOKLEN_ATHIT       0
#define TGT_HOOKLEN_COMBOUI     0
#define TGT_HOOKLEN_DMGFONT     5
#define TGT_HOOKLEN_NOTIFY38    6   /* 8D 95 90 FD FF FF = lea edx,[ebp-270h], 指令边界完整 */
#define TGT_HOOKLEN_STATUSTICK  0
#define TGT_HOOKLEN_CRITEXIT    0
#define TGT_HOOKLEN_CAMSHAKE    6

#define TGT_SIG_SENDER      { 0x55,0x8B,0xEC,0x56,0x8B,0x75,0x08,0x85 }
#define TGT_SIG_BROADCAST   { 0x55,0x8B,0xEC,0x83,0xEC,0x0C,0x8B,0x45 }
#define TGT_SIG_ACCUM       { 0,0,0,0,0,0,0,0 }
#define TGT_SIG_VOICE       { 0x55,0x8B,0xEC,0x6A,0xFF,0x68,0x30,0x68 }
#define TGT_SIG_RESULT      { 0x56,0x8B,0xF1,0x8B,0x86,0x48,0x07,0x00 }
#define TGT_SIG_FINALE      { 0,0,0,0,0,0,0,0 }
#define TGT_SIG_ATHIT       { 0,0,0,0,0,0,0,0 }
#define TGT_SIG_COMBOUI     { 0,0,0,0,0,0,0,0 }
#define TGT_SIG_DMGFONT     { 0x55,0x8B,0xEC,0x6A,0xFF,0x68,0x07,0x0F }
#define TGT_SIG_NOTIFY38    { 0x8D,0x95,0x90,0xFD,0xFF,0xFF,0x52,0x88 }
#define TGT_SIG_STATUSTICK  { 0,0,0,0,0,0,0,0 }
#define TGT_SIG_CRITEXIT    { 0,0,0,0,0,0,0,0 }
#define TGT_SIG_CAMSHAKE    { 0x55,0x8B,0xEC,0x8B,0x45,0x0C,0x53,0x8B }

/* ---- state name addresses ---- */
#define TGT_STR_VICTORY_UP_LOOP          0x00FA6958UL
#define TGT_STR_DEFEAT_DOWN_LOOP         0x00FA6934UL
#define TGT_STR_RESULT_COME              0x00FA691CUL
#define TGT_STR_RANK_UP                  0x00FA6978UL
#define TGT_STR_RESULT_SCORE_UP_LOOP     VIB_ANCHOR_UNRESOLVED
#define TGT_STR_R_STAGE_FINALE           0x00DFF008UL
#define TGT_STR_R_HK2_1GOOD              0x00E084ECUL
#define TGT_STR_R_HK2_2GOOD              VIB_ANCHOR_UNRESOLVED
#define TGT_STR_R_HK2_3GOOD              VIB_ANCHOR_UNRESOLVED
#define TGT_STR_R_ALL_KILL               VIB_ANCHOR_UNRESOLVED
#define TGT_STR_R_FAINT                  VIB_ANCHOR_UNRESOLVED
#define TGT_STR_HK_STYLE                 0x00E08284UL
#define TGT_STR_HK_TECHNIC               0x00E08298UL
#define TGT_STR_HK_ATTACKED              VIB_ANCHOR_UNRESOLVED

/* ---- polling globals (all UNRESOLVED for new versions) ---- */
#define TGT_STUB_DMGFONT           vib_stub_13
#define TGT_PLAYER_OBJ             0x01207E18UL  /* 当前玩家对象指针: 由 S2A3 0x5E7710 同构函数定位.
                                                  * 证据: S1A12 0x58EEE0 (jac 0.850) 内 0x58EF55
                                                  *       `mov dword_1207E18, edx`
                                                  *       与 S2A3 0x5E7792 `mov dword_1A00438, edx` 完全同构 */
#define TGT_TOWN_OBJ               VIB_ANCHOR_UNRESOLVED
#define TGT_PLAYER_XOFF            0x16CUL
#define TGT_PLAYER_YOFF            0x170UL
#define TGT_PLAYER_OWNER_OFF       VIB_ANCHOR_UNRESOLVED
#define TGT_PLAYER_HP_SLOT_OFF     VIB_ANCHOR_UNRESOLVED
#define TGT_PLAYER_MP_SLOT_OFF     VIB_ANCHOR_UNRESOLVED
#define TGT_PLAYER_FRENZY_OFF      VIB_ANCHOR_UNRESOLVED
#define TGT_FRENZY_VT              VIB_ANCHOR_UNRESOLVED
#define TGT_HIT_COUNT              VIB_ANCHOR_UNRESOLVED
#define TGT_DAMAGE_TOTAL           VIB_ANCHOR_UNRESOLVED
#define TGT_SCORE_OBJ              VIB_ANCHOR_UNRESOLVED
#define TGT_SCORE_TOTAL_OFF        0
#define TGT_MONSTER_REMAIN         VIB_ANCHOR_UNRESOLVED
#define TGT_BATTLE_CORE            VIB_ANCHOR_UNRESOLVED
#define TGT_BATTLE_CORE_CTX_OFF    0x200010UL
#define TGT_CTX_LAYERMGR_OFF       0x000000B0UL
#define TGT_LAYER_VEC_BEGIN_OFF    0x00000010UL
#define TGT_LAYER_VEC_END_OFF      0x00000014UL
#define TGT_NUMOBJ_VFTABLE         VIB_ANCHOR_UNRESOLVED
#define TGT_NUMOBJ_CRIT_OFF        0
#define TGT_NUMOBJ_TYPE_OFF        0
#define TGT_NUMOBJ_OWNER_OFF       0
#define TGT_NUMOBJ_LIVE_CNT        VIB_ANCHOR_UNRESOLVED
#define TGT_ENC_TABLE_BASE         0x013CAC98UL  /* ctx 全局 (sub_CA69A0 写入, key-4) */
#define TGT_ENC_KEY_ADDR           0x013CAC9CUL  /* 运行时 key (sub_CA6FA0: 0xA1B2C3D4^rand) */
#define TGT_FIELD_DECODE           VIB_ANCHOR_UNRESOLVED  /* 候选 sub_402360 批, 待解算器特征确认 */
#define TGT_PLAYER_HIT_ENTRY       VIB_ANCHOR_UNRESOLVED
#define TGT_PLAYER_HIT_PUSH        VIB_ANCHOR_UNRESOLVED

#endif /* VIB_TARGET_OLD_H */
