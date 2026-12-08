#ifndef S4A21_ADDRS_H
#define S4A21_ADDRS_H
/* ============================================================
 * S4A21_CN (DNF.exe) 锚点表  R2
 * ------------------------------------------------------------
 * 换客户端版本时【只改这个文件】, 别的地方不许出现裸地址。
 *
 * 目标: <GAME_DIR>\DNF.exe
 *   磁盘 28,398,592 B / SHA256 1f8244d3...b00dd / ImageBase 0x400000
 *   非 LAA / DllCharacteristics 0x8100 (无 DYNAMIC_BASE => 无 ASLR, VA==运行期地址)
 *   前 12 个节 rawsize=0 (壳), 密文载荷在最后 3 节(0x5998000 起, 约 28MB)
 *
 * 分析镜像: <LX>\DfoVibration_S4A21\EXE备份\dnf.unpacked.crtfix.exe
 *   89,735,168 B / SHA256 de421aab...918e9 / SizeOfImage 0x5594000
 *   ★ 已证: 加壳 EXE 的节表 VA/VSize 与脱壳镜像【逐节一致】(仅节名被换成
 *     .code/.eI4/.vmp0/.vmp1 等, 且 raw 被清零)。因此下面的 VA 在
 *     运行期与脱壳镜像里是同一个地址, 不需要重定位。
 *
 * 证据等级(必须显式标注, 不允许"看起来对就装"):
 *   EV_SRV  3  服务端 NOTI 枚举 ↔ 客户端注册表 imm32 ↔ 函数字节签名   三证
 *   EV_SDK  3  官方 SDK 补丁源码地址 ↔ 字节签名 ↔ 函数尾 ret 常量      三证
 *   EV_RE   2  本项目静态逆向: 有唯一调用点/唯一常量/指令边界证据
 *   EV_CAND 1  候选: 结构像、但没有充分证据锁定语义
 *              >>> EV_CAND 的事件源【永远不发事件】, 只写日志。
 *              >>> 要升级必须改本文件的等级并提交, 让升级动作留在 git 历史里。
 * ============================================================ */
#include <windows.h>

#define S4A21_IMAGE_BASE   0x00400000u
#define S4A21_CODE_BASE    0x00401000u
#define S4A21_CODE_END     0x03029000u   /* .text 末尾 */

/* ---- 模块身份: 比任何单个锚点都稳, 用来挡"注错客户端" ----
 * 2026-12-09 实机: DNF.exe pid 25516, base 0x400000,
 * SizeOfImage 0x0746E000, TimeDateStamp 0x58458972。
 * ★ 只要这两项对上, 就是同一个构建; 锚点差异应解释为"被别的插件改过"。 */
#define S4A21_IMAGE_SIZE      0x0746E000u
#define S4A21_IMAGE_TIMESTAMP 0x58458972u

/* 锚点投票门槛: 10 个锚点(9 个函数签名 + 1 个尾串)中至少几个要对上才算同一构建。
 * 实测本机客户端: 9/10 命中, 唯一不符的是 S4_DMG_AGGREGATOR ——
 * 该位置已被别的插件改成 `E9 rel32`(接力钩), 不是版本不符。 */
#define S4A21_ANCHOR_MIN      7

#define EV_CAND  1
#define EV_RE    2
#define EV_SDK  3
#define EV_SRV  3

/* ---------------- 1. 命中: 伤害聚合器 ----------------
 * 来源: S4A21ClientPatch SDK (DpsMeter) 已验证地址
 * 约定: thiscall(record, nameObj, int64 damage, int timestamp); ret 0x10
 * 复核(本轮线性反汇编): 入口 122 条指令, 尾 `mov esp,ebp / pop ebp / ret 0x10`
 *   => 4 个栈 dword (nameObj + damage 低/高 + ts), 与 SDK 注释一致。
 * 钩长 5 = push ebp / mov ebp,esp / push -1, 恰好落在指令边界。 */
#define S4_DMG_AGGREGATOR        0x01054030u
#define S4_DMG_AGG_SIG           {0x55,0x8B,0xEC,0x6A,0xFF}
#define S4_DMG_AGG_SIG_LEN       5
#define S4_DMG_AGG_HOOK_LEN      5
#define S4_DMG_AGG_SEH           0x02EC1F18u  /* +5 push 的 SEH 表 */
#define S4_DMG_AGG_COOKIE        0x0399CEE0u  /* +20 引用的 __security_cookie */
#define S4_DMG_AGG_TAIL          0x01054180u  /* 8B E5 5D C2 10 00 CC CC */

/* nameObj 是客户端 28 字节字符串: +20=len, +24=cap;
 * cap<8 数据在 +4(内联), 否则 *(wchar_t**)(+4)。 */
#define S4_NAME_OBJ_LEN_OFF      0x14u
#define S4_NAME_OBJ_CAP_OFF      0x18u
#define S4_NAME_OBJ_BUF_OFF      0x04u
#define S4_NAME_INLINE_MAX       8u

/* ---------------- 2. 背击判定 ----------------
 * thiscall(ecx=actor) -> bool, 无栈参(`ret` 无立即数, 全文 8 条指令 17 字节)。
 * 唯一调用点 0x0105DB29, 在伤害入队(0x01054420)之前 => 每次命中调一次。
 * ★ R2 改法: 用"整函数替换"桩, 先经 trampoline 跑原函数, 读 al 再决定上报。
 *   (旧版在下标里注释"拿不到 EAX", 于是把"被调用"当成"背击成立" —— 语义错误)
 * 钩长 8 = push ebp / mov ebp,esp / call rel32, 含一条相对位移, 必须重定位。 */
#define S4_FN_IS_BACK_ATTACK     0x0104AA50u
#define S4_FN_IS_BACK_ATTACK_SIG {0x55,0x8B,0xEC,0xE8}
#define S4_FN_IS_BACK_ATTACK_SIG_LEN 4
#define S4_FN_IS_BACK_ATTACK_HOOK_LEN 8
#define S4_FN_IS_BACK_ATTACK_RELOC_OFF 3   /* E8 在钩区内的偏移 */
#define S4_FN_IS_BACK_ATTACK_RELOC_LEN 4   /* rel32 */

/* ---------------- 3. 怪物死亡 ----------------
 * NOTI 0x26 DIE_MONSTER 的处理函数。本轮独立复核:
 *   扫描 `6A 00 / 68 <handler> / 6A <id> / 8B CE / E8 -> 0x0163C4A0` 共 200 条注册,
 *   0x26 全表【只有】 0x01154840 一个 handler(注册点 0x0115F5E4)。
 * 入口无 this 语义(ecx 直接被覆盖), 受害者由包体 monsterSeqId 内部查表得到。
 *   => 不要给它套 [this+0x258] 之类的门。
 * 钩长 5 = push ebp / mov ebp,esp / push -1。 */
#define S4_DIE_MONSTER           0x01154840u
#define S4_DIE_MONSTER_SIG       {0x55,0x8B,0xEC,0x6A,0xFF}
#define S4_DIE_MONSTER_SIG_LEN   5
#define S4_DIE_MONSTER_HOOK_LEN  5
#define S4_NOTI_ID_DIE_MONSTER   0x0026u

/* ---------------- 4. 结算评级 ----------------
 * NOTI 0x22 PLAY_RESULT，注册点 0x0115F5C4。
 * 包体读序与服务端 BuildPlayResult 对齐: u8 rankIndex | u32 clearTimeMs | ...
 * 宿主 VEV_RANKING.strength 期望 1..8, 客户端 rankIndex 从 0 起 => 发 +1。
 * 钩长 9 = push ebp / mov ebp,esp / mov ecx,[imm32]。 */
#define S4_PLAY_RESULT           0x01149C30u
#define S4_PLAY_RESULT_SIG       {0x55,0x8B,0xEC,0x8B,0x0D}
#define S4_PLAY_RESULT_SIG_LEN   5
#define S4_PLAY_RESULT_HOOK_LEN  9
#define S4_NOTI_ID_PLAY_RESULT   0x0022u
#define S4_PKT_RANK_OFF          0u

/* ---------------- 5. 受击掉血 ----------------
 * NOTI 0x88 CHANGE_HP, 注册点 0x0115F7A2。包体: u16 actorId + u32 value。
 * 钩长 6 = push ebp / mov ebp,esp / sub esp,0xC。 */
#define S4_CHANGE_HP             0x0114A800u
#define S4_CHANGE_HP_SIG         {0x55,0x8B,0xEC,0x83,0xEC,0x0C}
#define S4_CHANGE_HP_SIG_LEN     6
#define S4_CHANGE_HP_HOOK_LEN    6
#define S4_NOTI_ID_CHANGE_HP     0x0088u

/* ---------------- 6. 单位位置 ----------------
 * NOTI 0x16 USER_POSITION。包体: u16 actorId | i16 x | i16 y | u8 dir | u16 speed。
 * ⚠ 本轮发现 0x16 有【两个】注册点(0x01122240 与 0x0118D150)。本表取后者,
 *   因为它是副本域簇(与 0x26/0x22/0x23 同簇)。另一个属于另一套分发器,
 *   如实测无数据再切换 —— 这是已知未决项, 不假装确定。
 * 钩长 6 = push ebp / mov ebp,esp / sub esp,0x1C。 */
#define S4_USER_POSITION         0x0118D150u
#define S4_USER_POSITION_SIG     {0x55,0x8B,0xEC,0x83,0xEC,0x1C}
#define S4_USER_POSITION_SIG_LEN 6
#define S4_USER_POSITION_HOOK_LEN 6
#define S4_NOTI_ID_USER_POSITION 0x0016u

/* ---------------- 7. 进图/换房间 ----------------
 * NOTI 0x1D START_MAP, 注册点 0x0115F564。只用来复位去重状态, 不发事件。
 * 钩长 10 = push ebp / mov ebp,esp / push -1 / push imm32(SEH 表)。 */
#define S4_START_MAP             0x01157B30u
#define S4_START_MAP_SIG         {0x55,0x8B,0xEC,0x6A,0xFF,0x68}
#define S4_START_MAP_SIG_LEN     6
#define S4_START_MAP_HOOK_LEN    10
#define S4_NOTI_ID_START_MAP     0x001Du

/* ---------------- 8. 屏幕震动 (相机震动 setter) ----------------
 * ★ 地址来自"成功基线" round3 的真实运行日志(不是静态猜的):
 *     [HOOK] idx1 OK target=0198F580 len=9 tramp=09BE0000
 *     [SHK] this=3B2C1E00 a1=3FC00000 a2=00000064 a3=00000096 a4=0000037B
 *     [HB] alive=12 dmg=1529 shake=321          <- 6 分钟内 321 次, 战斗期高频
 *
 * 本轮静态复核(逐条对得上):
 *   - 入口 55 8B EC 8A 45 24 56 8B F1 = 9 字节, 全在指令边界, 无 rel32
 *   - thiscall(ecx=相机管理对象), 尾部 `ret 0x28` => 10 个栈 dword
 *   - 10 个参数槽 [ebp+8 .. ebp+0x2C] 全部被函数读取
 *   - 40 个真实调用点(按函数入口逐个反汇编统计) => 每次技能/打击都用它
 *   => 这就是"真镜头震动"的唯一收口, 对应事件 VEV_SHAKE_SCREEN(22)。
 *
 * ★ 实参语义(2026-12-09 逐条反汇编函数体核定):
 *   a1  [ebp+8]     float 强度     -> 乘 a10 后写 [cam+0x798]
 *   a2  [ebp+0xC]   int   时长 ms  -> 写 [cam+0x79C]  (实测 100)
 *   a3  [ebp+0x10]  int   优先级   -> 写 [cam+0x7A0]  (实测 150, max 合并)
 *   a7  [ebp+0x20]  byte  叠加模式 (决定 cam+0x7B4 = 1/2)
 *   a8  [ebp+0x24]  byte  使能     (0 = 关闭, 函数直接 return)
 *   a10 [ebp+0x2C]  float 幅度系数
 *   旧版把 a3 当时长发出去, 持续时间一直是 150; 现按 a2 发。
 *
 * 简化版入口 0x0198F770 —— thiscall(camera, u8 enable, float strength),
 *   函数体 `movss [esi+0x7E0], strength / mov byte [esi+0x7B0], 1`, ret 8。
 *   全镜像只有 3 个调用点: 0x019908D9(关震屏, enable=0, strength=1.0f)、
 *   0x019A5807(每帧从设置对象取倍率, enable=1)、0x0267D3C8。
 *   => 它是"全局震屏强度倍率"的写入口, 不是每发震动入口。因此不装钩,
 *      每发震动时直接读 cam+0x7E0 作为倍率即可, 少一个钩少一份风险。
 * 强度归一化: f * (cam+0x7E0) / 1.5 * 100, 即"游戏震屏倍率"同步生效。 */
#define S4_SHAKE_CAM             0x0198F580u
#define S4_SHAKE_CAM_SIG         {0x55,0x8B,0xEC,0x8A,0x45,0x24,0x56,0x8B,0xF1}
#define S4_SHAKE_CAM_SIG_LEN     9
#define S4_SHAKE_CAM_HOOK_LEN    9
#define S4_SHAKE_STRENGTH_REF    1.5f

/* 简化版强度设置入口(只登记, 不装钩) */
#define S4_SHAKE_STR_SET         0x0198F770u
#define S4_SHAKE_STR_SET_SIG     {0x55,0x8B,0xEC,0x51,0x8A,0x45,0x08,0x56,0x8B,0xF1}
/* 相机对象内字段(实机由上面两个函数写) */
#define S4_SHAKE_CAM_EN_OFF      0x07B0u   /* byte  震屏使能 */
#define S4_SHAKE_CAM_STR_OFF     0x07E0u   /* float 震屏强度倍率 / 1.0=默认 */
#define S4_SHAKE_CAM_DUR_OFF     0x079Cu   /* int   本次震动时长 ms */
#define S4_SHAKE_CAM_PRIO_OFF    0x07A0u   /* int   本次震动优先级 */

/* ---------------- 9. 战斗中评分等级 (S/SSS, 零 hook 轮询) ----------------
 * 规律直接照 90JP 的成功实现移植:
 *     等级 = rank_level(score_obj, rank_dmg(score_obj))
 * 90JP 的血泪教训(其注释原文): UI 写入点(评分等级落到 UI 对象上)在 UI 热路径,
 *   hook 会白屏/卡死 => 绝不 hook, 只在采集线程里"裸调"只读函数。
 *
 * S4A21 落点 —— 三条签名对本镜像逐字节 MATCH:
 *   rank_dmg   56 8B F1 8B 0D B8 DF B3 03 (push esi/mov esi,ecx/mov ecx,[角色全局])
 *   rank_level 55 8B EC 8B 81 E8 0B 00 00 (push ebp/mov ebp,esp/mov eax,[ecx+0xBE8])
 * 取等级函数体(逐条反汇编确认):
 *     total = [ecx+0xBE8];  total<=0 -> return 8;
 *     ratio = (float)dmg / (float)total * 100.0f;
 *     ratio < 10 -> 8 | <30 -> 6 | <50 -> 5 | <65 -> 4
 *     ratio < 80 -> 3 | <100 -> 2 | <120 -> 1 | 否则 0
 *   => 0 = 最高(SSS), 8 = 无目标/最低; 没有 7 这一档。
 * 调用一次约 30 条指令 + 一次虚表取场景号, 120ms 一次, 开销可忽略。 */
#define S4_SCORE_OBJ_GLOBAL      0x03A5AD44u  /* *global = 评分对象 */
#define S4_SCORE_RANK_DMG        0x01941A90u  /* thiscall(obj) -> int 伤害 */
#define S4_SCORE_RANK_LEVEL      0x0193F010u  /* thiscall(obj, dmg) -> 0..8 */
#define S4_SCORE_RANK_DMG_SIG    {0x56,0x8B,0xF1,0x8B,0x0D,0xB8,0xDF,0xB3,0x03}
#define S4_SCORE_RANK_LEVEL_SIG  {0x55,0x8B,0xEC,0x8B,0x81,0xE8,0x0B,0x00,0x00}
#define S4_SCORE_FIELD_TOTAL     0xBE8u       /* 目标总伤害(分母) */
#define S4_SCORE_LEVEL_NONE      8            /* 8 = 无目标/占比<10%, 不单独上报 */

/* ---------------- 9b. 槽评分 (命中第一击/破甲、浮空追击) ----------------
 * 90JP `slot_score 0x01E78380` 在本镜像的同构落点(唯一常量 0x124 + 8 字节步长):
 *   0x01940800: thiscall(ecx=评分对象, [ebp+8]=槽位 0..0x10, [ebp+0xC]=场景槽号 0..7)
 *   序言 55 8B EC 8B 55 08 83 FA FF ... ; idx>=8 或 slot>=0x11 会走 CRT
 *   非法参数处理器(0xC0000417 直接终止进程) —— 调用前必须自己门禁。
 * 槽位来源: 游戏自身条件码 8/9 (0x00E5263F / 0x00E526A3) 分别 push slot 5 / 4,
 *   即"破招 / 破甲"两个独立槽。90JP 把 4+5 的增量作为 VEV_ARMOR_BREAK(19),
 *   宿主侧该通道的注释语义是"命中第一击"。
 * 浮空: 90JP 用 10+14, 但实测"每次释放技能都增量"(与释放技能同频) → 已停发;
 *   本版照做: 默认只记日志, ini Aerial=1 才发 VEV_AERIAL(18)。 */
#define S4_SCORE_SLOT            0x01940800u
#define S4_SCORE_SLOT_SIG        {0x55,0x8B,0xEC,0x8B,0x55,0x08,0x83,0xFA,0xFF}
#define S4_SCORE_SLOT_SIG_LEN    9
#define S4_SCORE_SLOT_ARMOR      4u
#define S4_SCORE_SLOT_BREAK      5u
#define S4_SCORE_SLOT_AERIAL_A   10u
#define S4_SCORE_SLOT_AERIAL_B   14u

/* ---------------- 9. 字符串表解码 (诊断用) ----------------
 * ★ 2026-12-09 起【默认禁用】: 它不产生任何事件, 只用于标定加密文本,
 *   历史上还因 cdecl 参数压反崩过。要启用就把下面的 S4_ENABLE_DSTR 改成 1,
 *   重新编译并在 ini 打开 Probes bit8(0x2FF -> 0x3FF)。
 *   代码全部保留, 只是探针表里 va=0(不装钩)。
 * cdecl(const char* enc, int charset) -> 明文指针, `ret` 无立即数。
 * 与 90JP 同族算法: `or esi,0x9A714CA0` 唯一出现在 0x027BAC40;
 * 0x027BACA0(cmp cl,0xA1) / 0x027BACC0(mov edx,0x2CA1) 两个包装都转到本函数。
 * 钩长 6 = push ebp / mov ebp,esp / sub esp,0x14。
 * R2 只用来记录"哪些文本被解出来了", 为后续暴击/破招标定留证据, 不发事件。 */
#define S4_ENABLE_DSTR           0     /* 0 = 禁用 dstr 探针(默认); 1 = 启用 */
#define S4_DSTR_UNWRAP           0x027BAB90u
#define S4_DSTR_SIG              {0x55,0x8B,0xEC,0x83,0xEC,0x14}
#define S4_DSTR_SIG_LEN          6
#define S4_DSTR_HOOK_LEN         6

/* ---------------- 未接入, 只登记 ----------------
 * 已定位但没有可信语义, R2 不装钩。要接必须先在下面补证据。
 *   0x01149950  NOTI 0x1F ENABLE_CLEAR_DUNGEON (无包体)
 *   0x0115CF80  NOTI 0x23 CLEAR_DUNGEON_REWARD (41 处读包字段)
 *   0x0114F420  NOTI 0x20 DIE_STATE (u16 actorId + u8 state + u8 flag)
 *   0x011485B0  NOTI 0x21 通关失败
 *   0x0105DAB0  伤害应用 (7 个调用者) —— 拿暴击/破招的落点候选
 *   0x027BC0F0  数值解密 thiscall(enc) -> plain (21551 个 call 点)
 *
 * 已判定为【误判】并撤下:
 *   0x0063B8C0  旧表叫它 S4_SHAKE_SEASON。本轮反汇编证明它是
 *               "投递 tag=0x12304 的效果记录"(push 0x2EE; push 4;
 *                取对象; 写 4 个 dword 到栈上记录; call 0x162D2F0),
 *               中间还顺手用残留栈参调了 0x0198CEF0。
 *               => 不是震屏, 不再装钩, 也不再挂在震动通道上。 */

/* ---------------- 共享全局(只读) ---------------- */
/* 通知包体游标组: 进入 handler 时 *(0x03BAAE38) 指向该通知包体首字节。
 * 只读窥视安全; 写回会破坏 handler 自己的解析, 绝对禁止写。 */
#define S4_PKT_CURSOR            0x03BAAE38u
#define S4_PKT_REMAIN            0x03BAAE3Cu
#define S4_CHAR_GLOBAL           0x03B3DFB8u   /* *global = 当前角色 */
#define S4_FN_GET_CHAR_NAME      0x018A8030u   /* getter: mov eax,[ecx+0x374]; ret */
#define S4_CHAR_NAME_PTR_OFF     0x374u        /* 角色 +0x374 = 角色名 wchar_t* */

/* ---------------- 10. 伤害飘字 (fontCreate initializer) ----------------
 * 90JP 的 idx4 fontCreate 在 S4A21 的同构落点(2026-12-08 深度逆向已实证):
 *   creator 0x008814E0 入口被 TP 改成 E9 跳 VM(不钩) -> 唯一 call 0x00881635
 *   -> initializer 0x0087F8C0(序言未被动, 钩这里)。
 *   creator 现场 0x008815B8 `push 0x98; call operator new` = 90US/90JP 的
 *   0x98 字节飘字对象; 0x00881616..0x00881635 压 8 个栈参后 call initializer。
 * initializer 内 [ebp+0x18] = 第 5 个栈参 = 类型标志位, 位测试实证:
 *   0x87FC63 test al,8 / 0x87FC70 test al,4 / 0x87FC7D and ecx,0x14
 *   0x87FC82 test al,1 / 0x87FC91 and dl,2 / 0x87FCB1 test al,0x20
 *   0x87FD0D test byte [ebp+0x18],1 / 0x87FD9A test al,2
 * 入口栈: [esp+0]=ret, [esp+4]=a1 ... [esp+0x14]=a5=类型标志位。
 * hookLen=10 = 55 / 8B EC / 6A FF / 68 imm32, 完整指令边界(imm32 是绝对 SEH
 * 表地址, 无 ASLR, trampoline 内不需要改)。
 *
 * 六位分类与 90JP/90US 完全一致(宿主按位出震动):
 *   0x20 / 0x10 / 0x08 / 0x04 / 0x01 / 0x02, 一次飘字只计一支(优先级序);
 *   0x40 是 dstr 文本位, 不参与分类。 */
#define S4_FONT_INIT             0x0087F8C0u
#define S4_FONT_INIT_SIG         {0x55,0x8B,0xEC,0x6A,0xFF,0x68,0x9A,0x13,0xCF,0x02}
#define S4_FONT_INIT_SIG_LEN     10
#define S4_FONT_INIT_HOOK_LEN    10
#define S4_FONT_TYPE_SLOT        5     /* a5 = [ebp+0x18] */

/* ---------------- 探针序号 ---------------- */
enum {
    PB_HIT = 0,        /* 伤害聚合器            -> VEV_ATTACK   */
    PB_BACK,           /* 背击判定              -> VEV_BACK     */
    PB_DIE,            /* NOTI 0x26 怪物死亡    -> VEV_TARGET_DIE */
    PB_RANK,           /* NOTI 0x22 结算评级    -> VEV_RANKING  */
    PB_HP,             /* NOTI 0x88 掉血        -> VEV_HP_LOST  */
    PB_MOVE,           /* NOTI 0x16 位置        -> VEV_MOVE     */
    PB_STARTMAP,       /* NOTI 0x1D 进图        (内部复位)     */
    PB_SHAKE,          /* 相机震动 setter       -> VEV_SHAKE_SCREEN */
    PB_DSTR,           /* 字符串解码(诊断用)    -> 不发事件     */
    PB_FONT,           /* 飘字 initializer      -> VEV_FONT     */
    PB_COUNT
};

/* 对外 */
DWORD s4_client_addr(DWORD preferredVa);
int   s4_validate_client(void);
int   probe_install(void);
void  probe_uninstall(void);

#endif /* S4A21_ADDRS_H */
