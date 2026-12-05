#ifndef VIB_TARGET_OLD_H
#define VIB_TARGET_OLD_H
/* ============================================================
 * Version anchors - S2A3 (pure bytecode profile)
 * S2A3 (DNF-S2A3.exe 53,215,232B unpacked) - BYTECODE-ONLY EXPERIMENTAL profile.
 * All state strings are encrypted/obfuscated: no VICTORY_UP_LOOP/HK_STYLE in ASCII or UTF-16.
 * SENDER 0x479E60 [HIGH] 1047 E8 callers (#1 by far), 62B, same entry shape as S1A12.
 * CAMSHAKE 0x5B4730 [MID] Family-A template variant, 172 callers.
 * DMGFONT 0x4F1AA0 [HIGH, 2026-12-04 实机纠错] 1121B/18 callers. 旧值 0x46B590
 *   是个类构造函数(__thiscall), hook 读栈参数全是垃圾 -> [f] a5 出现 102F6CA 之类
 *   指针值, 伤害飘字通道实际瞎了(实机"没啥震动"的根因)。
 *   0x4F1AA0 与 ACT1 真值 sub_470ED0 逐指令同构: 懒初始化 + stosd 1Eh + 建 208h
 *   对象 + 读同一个 UI 管理全局(ACT1 0xB5DCE0 / S2A3 0x1999B94)。
 *   ★S2A3 比 ACT1 多一个前置参数: ACT1 arg_C/arg_10 -> S2A3 arg_10/arg_14,
 *   所以 stub8 取参整体后移 4 字节(详见 hooks_old_asm.s)。
 * BROADCAST 0x5B78B0 [EXPERIMENTAL] 1249B/13 callers, entry matches ACT5
 *   broadcast shape 558BEC83EC0C8B4508535633DB; but ALL state strings are
 *   wiped (0 hits) so NO xref confirmation - verify in-game before trusting.
 * ENC (2026-12-03 IDA): key global 0x01BF8EF4, ctx global 0x01BF8EF0 (key=ctx+4,
 *   same layout as ACT1/ACT5/A12); keymix sub_F583A0 0xA1B2C3D4^(rand<<16|rand).
 *   key 0x1BF8EF4 also = monster-seq key cited in S2A3 docs (cross-confirmed).
 * VIB_STR_WIDE=0 and strings wiped -> SENDER hook counts only, no name classification.
 * EXPERIMENTAL DLL: verify in-game before production use.
 * UNRESOLVED(0) = skip explicitly; 8-byte signature check before hook.
 * ============================================================ */

#define VIB_TARGET_S2A3 90
#ifndef VIB_TARGET
#define VIB_TARGET VIB_TARGET_S2A3
#endif

#define VIB_ANCHOR_UNRESOLVED  0UL
#define VIB_ANCHOR_IS_SET(x)   ((x) != VIB_ANCHOR_UNRESOLVED)
#define VIB_HOOK_COUNT         13

#define VIB_TARGET_NAME "S2A3"
#define VIB_STR_WIDE 0
#define VIB_IMAGE_LO 0x00401000UL
#define VIB_IMAGE_HI 0x036BF17CUL
#define VIB_HIT_MERGE_MS 35
#define VIB_HIT_PROBE 0

#define TGT_HOOK_SENDER      0x00479E60UL
#define TGT_HOOK_BROADCAST   0x005B78B0UL  /* EXPERIMENTAL: shape-only, no string xref; verify in-game */
#define TGT_HOOK_ACCUM       VIB_ANCHOR_UNRESOLVED
#define TGT_HOOK_VOICE       0x005B9940UL  /* 技巧语音层(HK播报), 与ACT1 sub_4E8520 相似度0.740 */
#define TGT_HOOK_RESULT      0x005B44E0UL  /* 结算震动实体, 与ACT1 sub_4E3B40 相似度1.000 */
#define TGT_HOOK_FINALE      VIB_ANCHOR_UNRESOLVED
#define TGT_HOOK_ATHIT       VIB_ANCHOR_UNRESOLVED
#define TGT_HOOK_COMBOUI     VIB_ANCHOR_UNRESOLVED
#define TGT_HOOK_DMGFONT     0x004F1AA0UL  /* 伤害数字生成, 与 ACT1 sub_470ED0 同构 */
#define TGT_HOOK_NOTIFY38    0x004503A0UL  /* op38 怪物死亡收包handler(文档+IDA双证); 函数入口直钩, 非mid-hook */
#define TGT_HOOK_STATUSTICK  VIB_ANCHOR_UNRESOLVED
#define TGT_HOOK_CRITEXIT    VIB_ANCHOR_UNRESOLVED
#define TGT_HOOK_CAMSHAKE    0x005B4730UL

#define TGT_HOOKLEN_SENDER      7
#define TGT_HOOKLEN_BROADCAST   6
#define TGT_HOOKLEN_ACCUM       0
#define TGT_HOOKLEN_VOICE       5
#define TGT_HOOKLEN_RESULT      9   /* 56 8B F1 (push esi;mov esi,ecx) + 8B 86 60 07 00 00 (mov eax,[esi+760h]) */
#define TGT_HOOKLEN_FINALE      0
#define TGT_HOOKLEN_ATHIT       0
#define TGT_HOOKLEN_COMBOUI     0
#define TGT_HOOKLEN_DMGFONT     5
#define TGT_HOOKLEN_NOTIFY38    9   /* 55 8B EC (push ebp;mov ebp,esp) + 81 EC 38 04 00 00 (sub esp,438h) */
#define TGT_HOOKLEN_STATUSTICK  0
#define TGT_HOOKLEN_CRITEXIT    0
#define TGT_HOOKLEN_CAMSHAKE    6

#define TGT_SIG_SENDER      { 0x55,0x8B,0xEC,0x56,0x8B,0x75,0x08,0x85 }
#define TGT_SIG_BROADCAST   { 0x55,0x8B,0xEC,0x83,0xEC,0x0C,0x8B,0x45 }
#define TGT_SIG_ACCUM       { 0,0,0,0,0,0,0,0 }
#define TGT_SIG_VOICE       { 0x55,0x8B,0xEC,0x6A,0xFF,0x68,0xB0,0x68 }
#define TGT_SIG_RESULT      { 0x56,0x8B,0xF1,0x8B,0x86,0x60,0x07,0x00 }
#define TGT_SIG_FINALE      { 0,0,0,0,0,0,0,0 }
#define TGT_SIG_ATHIT       { 0,0,0,0,0,0,0,0 }
#define TGT_SIG_COMBOUI     { 0,0,0,0,0,0,0,0 }
#define TGT_SIG_DMGFONT     { 0x55,0x8B,0xEC,0x6A,0xFF,0x68,0x37,0x07 }
#define TGT_SIG_NOTIFY38    { 0x55,0x8B,0xEC,0x81,0xEC,0x38,0x04,0x00 }
#define TGT_SIG_STATUSTICK  { 0,0,0,0,0,0,0,0 }
#define TGT_SIG_CRITEXIT    { 0,0,0,0,0,0,0,0 }
#define TGT_SIG_CAMSHAKE    { 0x55,0x8B,0xEC,0x8B,0x45,0x0C,0x53,0x56 }

/* ---- state name addresses ---- */
#define TGT_STR_VICTORY_UP_LOOP          VIB_ANCHOR_UNRESOLVED
#define TGT_STR_DEFEAT_DOWN_LOOP         VIB_ANCHOR_UNRESOLVED
#define TGT_STR_RESULT_COME              VIB_ANCHOR_UNRESOLVED
#define TGT_STR_RANK_UP                  VIB_ANCHOR_UNRESOLVED
#define TGT_STR_RESULT_SCORE_UP_LOOP     VIB_ANCHOR_UNRESOLVED
#define TGT_STR_R_STAGE_FINALE           VIB_ANCHOR_UNRESOLVED
#define TGT_STR_R_HK2_1GOOD              VIB_ANCHOR_UNRESOLVED
#define TGT_STR_R_HK2_2GOOD              VIB_ANCHOR_UNRESOLVED
#define TGT_STR_R_HK2_3GOOD              VIB_ANCHOR_UNRESOLVED
#define TGT_STR_R_ALL_KILL               VIB_ANCHOR_UNRESOLVED
#define TGT_STR_R_FAINT                  VIB_ANCHOR_UNRESOLVED
#define TGT_STR_HK_STYLE                 VIB_ANCHOR_UNRESOLVED
#define TGT_STR_HK_TECHNIC               VIB_ANCHOR_UNRESOLVED
#define TGT_STR_HK_ATTACKED              VIB_ANCHOR_UNRESOLVED

/* ---- polling globals (all UNRESOLVED for new versions) ---- */
#define TGT_STUB_DMGFONT           vib_stub_13
#define TGT_PLAYER_OBJ             VIB_ANCHOR_UNRESOLVED  /* ★已静态定案 0x01A00438:
   *   由 0x5E7710 "创建本地玩家" 写入(与 ACT5 sub_577CF0 同构: new(0x960)->ctor(0x40CF90)
   *   ->FIELD_DECODE(0xF56CA0) 取角色 id -> cmp [esi+8] -> mov dword_1A00438,[esi+2E4h])。
   *   暂不启用: 坐标偏移未定(写入器被 VMProtect 虚拟化, 虚表 slot9 指向 .tvmp 桩),
   *   待 [posmove] 采样确认 XOFF/YOFF 后与下面两项一起打开。 */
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
#define TGT_ENC_TABLE_BASE         0x01BF8EF0UL  /* ctx 全局 (sub_F57DA0 写入, key-4) */
#define TGT_ENC_KEY_ADDR           0x01BF8EF4UL  /* 运行时 key (sub_F583A0); = 文档怪物seq key */
#define TGT_FIELD_DECODE           VIB_ANCHOR_UNRESOLVED  /* 候选 sub_4010C0/401390 批, 待确认 */
#define TGT_PLAYER_HIT_ENTRY       VIB_ANCHOR_UNRESOLVED
#define TGT_PLAYER_HIT_PUSH        VIB_ANCHOR_UNRESOLVED

#endif /* VIB_TARGET_OLD_H */
