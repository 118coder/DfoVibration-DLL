#ifndef S4A21_ADDRS_H
#define S4A21_ADDRS_H
/* ============================================================
 * S4A21_CN (DNF.exe) 手柄震动采集 — 锚点总表  v0.1 标定版
 * ============================================================
 * 目标客户端: <GAME_DIR> (S4A21 一键端)
 *   磁盘 28,398,592 B = 壳(全节 rawsize=0, SizeOfImage 0x746E000)
 *   运行镜像 x86, ImageBase 0x400000, 非 LAA
 *   分析基准: EXE备份\dnf.unpacked.crtfix.exe (89,735,168 B, 脱壳内存镜像)
 *     .text 0x401000..0x2C29000  .rdata 0x2C29000..0x355E000
 *     .data 0x355E000..0x4A2A000  SizeOfImage(镜像) 0x5594000
 *
 * 锚点分级:
 *   [SDK] 来自 S4A21ClientPatch-master 官方补丁源码(work\sdk\), 作者已
 *         在该客户端上验证过字节级签名 —— 可信度最高
 *   [S]   本项目静态逆向(work\sa.py), 有唯一常量/AOB 证据, 待实机确认
 *   [T]   推断/待标定 —— 只做日志, 绝不发事件
 *
 * 换客户端版本时【只改这一个文件】。
 * ============================================================ */
#include <windows.h>

#define S4A21_IMAGE_BASE     0x00400000u
/* 下面都是 VA(= ImageBase + RVA); .text RVA 0x1000..0x2C29000 */
#define S4A21_CODE_BEGIN     0x00401000u
#define S4A21_CODE_END       0x03029000u   /* .text 末尾(VA) */
#define S4A21_RDATA_BEGIN    0x03029000u
#define S4A21_DATA_END       0x04E2A000u   /* .data 末尾(VA) */

/* ---------- [SDK] DpsMeter 已验证: 伤害聚合器 ----------
 * thiscall(record, nameObj, int64 damage, int timestamp); ret 0x10
 * 入口 55 8B EC 6A FF 68 18 1F EC 02 64 A1 00 00 00 00 50 83 EC 4C ...
 * 5 字节 hook 覆盖 push ebp / mov ebp,esp / push -1, 恰好落在指令边界。
 * nameObj = 28 字节客户端字符串: +20=len, +24=cap,
 *           cap<8 时数据在 +4(内联), 否则 *(wchar_t**)(+4) (DpsMeter.cpp:613-658) */
#define S4_DMG_AGGREGATOR        0x01054030u
#define S4_DMG_AGG_SIG_HEAD      {0x55,0x8B,0xEC,0x6A,0xFF}
#define S4_DMG_AGG_SIG_BODY_OFF  10u
#define S4_DMG_AGG_SIG_BODY      {0x64,0xA1,0x00,0x00,0x00,0x00,0x50,0x83,0xEC,0x4C}
#define S4_DMG_AGG_SEH           0x02EC1F18u      /* +5 处 push 的 SEH 表地址 */
#define S4_DMG_AGG_COOKIE        0x0399CEE0u      /* +20 处 mov eax,[cookie] */
#define S4_DMG_AGG_TAIL          0x01054180u      /* 函数尾 8B E5 5D C2 10 00 CC CC */

/* ---------- [SDK] 角色与用户(裸调/读内存, 不 hook) ---------- */
#define S4_CHAR_GLOBAL           0x03B3DFB8u   /* *global = 当前角色对象 */
#define S4_USER_MANAGER_GLOBAL   0x03A5C980u   /* *global = 用户管理器 */
#define S4_PARTY_FACE_GLOBAL     0x03A5C990u   /* 组队头像栏 */
#define S4_WINDOW_MANAGER_GLOBAL 0x03A5C9B8u   /* 窗口/聊天管理器 */
#define S4_SCENE_GLOBAL          0x03998E28u   /* 当前场景指针(ImeFix.cpp:713) */

#define S4_FN_GET_CHARACTER_NAME 0x018A8030u   /* thiscall(char)->wchar_t*, mov eax,[ecx+0x374] */
#define S4_FN_GET_LOCAL_USER     0x019E3290u   /* thiscall(mgr)->user */
#define S4_FN_GET_USER_INFO      0x027C6F20u   /* thiscall(user)->info(user+0x14) */

#define S4_CHAR_NAME_PTR_OFF     0x374u        /* 角色 +0x374 = 角色名 wchar_t* */
#define S4_USER_INFO_JOB_OFF     4u            /* info+4 = 职业 0..13 */
#define S4_CHAR_STAT_HP_OFF      0x31B8u       /* HP 上限(加密前的读法见 CombatPower) */
#define S4_CHAR_STAT_MP_OFF      0x31BCu       /* MP 上限 */
#define S4_CHAR_PROFESSION_OFF   0x389Cu       /* 职业名 std::wstring */
#define S4_TEXT_CAPTURE_FLAG     0x04C6D016u   /* 官方"文本输入态"全局(打字中不震) */

/* ---------- [S] 本项目静态逆向 ---------- */
/* 赛季/场景震屏候选: 全镜像唯一 68 EE 02 00 00 6A 04 (push 750; push 4)
 * 候选函数, 4 个 cdecl 栈参, 事件派发 id 0x12304。hookLen=6 覆盖
 * 55 8B EC 83 EC 68 (push ebp / mov ebp,esp / sub esp,0x68)。 */
#define S4_SHAKE_SEASON          0x0063B8C0u
#define S4_SHAKE_SEASON_SIG      {0x55,0x8B,0xEC,0x83,0xEC,0x68,0x68,0xEE,0x02,0x00,0x00,0x6A,0x04}
#define S4_SHAKE_SEASON_LEN      6u

/* gdi32!TextOutW 的 EXE IAT 槽(静态导入, 文本/评分/暴击诊断用) */
#define S4_IAT_TEXTOUTW          0x03029064u

/* ---------- [S+] dstr 字符串表解码入口(与 90JP 算法同族, 字节级验证) ----------
 * 证据链:
 *   - 全 .text 唯一 `or esi, 0x9A714CA0` 于 0x027BAC40(90JP 的 key 基逐字节同)
 *   - 0x027BACA0 用 `cmp cl, 0xA1` 分派 1 字节字符集;
 *     0x027BACC0 用 `mov edx,0x2CA1; cmp cx,dx` 分派 2 字节字符集(90JP 的 magic)
 *   - 两者都转到 0x027BAB90(公共解码体); 入口 `55 8B EC 83 EC 14 83 3D`
 *     (push ebp/mov ebp,esp/sub esp,0x14) = 6 字节, 干净无 SEH, hookLen=6
 * 语义: cdecl(const char* enc, int charset) -> 明文指针(先查缓存表, 命中不解密)
 * 用途: 暴击/背击/破招/评级/技能名等客户端文字 → 对应的震动通道 */
#define S4_DSTR_UNWRAP           0x027BAB90u
#define S4_DSTR_SIG              {0x55,0x8B,0xEC,0x83,0xEC,0x14,0x83,0x3D}
#define S4_DSTR_WRAP_A1          0x027BACA0u   /* 1 字节字符集包装(A1 前缀) */
#define S4_DSTR_WRAP_2CA1        0x027BACC0u   /* 2 字节字符集包装(2CA1 前缀) */

/* ---------- [SRV] 服务端源码交叉验证的通知处理函数 ----------
 * 来源: work\sdk\ServerS4A21-master\Server\DfoServer\Network\Core\PacketTypesA21.cs
 *       (enum NotiPacketTypeA21) + Network\Builders\Dungeon\DungeonNotificationBuilder.cs
 * 客户端侧: 全镜像扫注册模式 `push 0; push <handler>; push <id>; mov ecx,esi; call 0x163C4A0`
 *           提取 935 条 (id -> handler)，与服务端枚举逐个对齐 —— 三重交叉验证:
 *   ① 服务端文档明写 "A21 NOTI 0x0026 body length = 3 + dropCount*48 + 4"、"A21 的 DIE_MONSTER reader…"
 *   ② 同注册簇(@0115F)里 0x1c→0x1151E10 / 0x1d→0x1157B30 与服务端 DUNGEON_INFO/START_MAP 对应
 *   ③ 0x1154840 反汇编: 标准 SEH 帧 + 开头调 dstr 解码(0x27BACC0, 串 id 0x1314) + 用包体
 *      monsterSeqId(u16, 读入 [ebp-0x4E4]) 反查怪物/掉落 —— 语义吻合
 * DIE_MONSTER 全表只有这一个处理函数(无第二注册簇), 无歧义。 */
#define S4_DIE_MONSTER           0x01154840u
#define S4_DIE_MONSTER_SIG       {0x55,0x8B,0xEC,0x6A,0xFF}
#define S4_DIE_MONSTER_SEH       0x02D73E50u   /* +6 处 push 的 SEH 表 */
#define S4_DIE_MONSTER_COOKIE    0x0399CEE0u   /* +21 处引用 __security_cookie */
#define S4_NOTI_ID_DIE_MONSTER   0x0026u

/* ---------- 包体游标(第十轮定案, work\ida_recheck.md) ----------
 * 通知处理函数全部【无栈参数】, 包体在全局游标里顺序读。
 * 进入 handler 时 *S4_PKT_CURSOR 正指向该通知的包体首字节。
 * 只读窥视不会干扰 handler(读指针由它自己推进)。
 *   读指针 0x03BAAE38 / 剩余长度 0x03BAAE3C / 基址 0x03BAAE40 / 末尾 0x03BAAE44 */
#define S4_PKT_CURSOR            0x03BAAE38u
#define S4_PKT_REMAIN            0x03BAAE3Cu
#define S4_PKT_BASE              0x03BAAE40u
#define S4_PKT_END               0x03BAAE44u
#define S4_FN_PKT_READ_U8        0x027C5230u
#define S4_FN_PKT_READ_U16       0x027C52A0u
#define S4_FN_PKT_READ_U32       0x027C5310u

/* 备档(下一轮可按需插桩, 语义见服务端枚举 + 第十轮对账):
 *   PLAY_RESULT(0x22)            -> 0x01149C30  pkt[0]=rankIndex(u8), pkt[1..4]=clearTimeMs(i32) …
 *                                   ※ 读取序列与服务端 BuildPlayResult 逐字段吻合(§4.6.4)
 *   DIE_STATE(0x20)              -> 0x0114F420  u16 actorId + u8 state + u8 flag
 *   ENABLE_CLEAR_DUNGEON(0x1F)   -> 0x01149950  无包体(服务端只发 1 字节 0x00), 客户端不读游标
 *   CLEAR_DUNGEON_REWARD(0x23)   -> 0x0115CF80  41 处读取调用(字段最多)
 *   DUNGEON_INFO(0x1C)           -> 0x01151E10 / START_MAP(0x1D) -> 0x01157B30 */

/* 备档: 数值解密(与 dstr 字符串解码是两套)
 *   0x027BC0F0: plain = ((w<<16)|w) ^ value, w = [*(*(0x03B89618 + (key>>16)*4 + 0x24) + (key&0xFFFF)*4 + 0x2114)] & 0xFFFF
 *   已与 CombatPower.cpp DecryptOfficialValue 逐条吻合 */
#define S4_FN_DECRYPT_VALUE      0x027BC0F0u
#define S4_DECRYPT_TABLE         0x03B89618u

/* ---------- 受击 HP(第十轮定案) ----------
 * 服务端不发 CHANGE_HP(全码库无发送点), 但客户端【副本域 NOTI 表】里注册了它,
 * 说明另有来源(单机/P2P/本地预测)。handler 读: u16 actorId + u32 value。
 * 链路: 0x0114A800 读包 -> 0x19E2EF0(actorId) 找对象 -> 0x19DF190 取角色
 *       -> 0x1783690(value) 写 [角色 + 0xE3C]
 * 若该通道实测无数据(单机下可能确实不发), 则改用【差分扫描】标定当前 HP,
 * 再轮询 [*S4_CHAR_GLOBAL + 当前HP偏移] 比较前后值 -> VEV_HP_LOST。 */
#define S4_CHANGE_HP             0x0114A800u
#define S4_CHANGE_HP_SIG         {0x55,0x8B,0xEC,0x83,0xEC,0x0C}
#define S4_NOTI_ID_CHANGE_HP     0x0088u
#define S4_FN_SET_ACTOR_HP       0x01783690u   /* thiscall(actor, newHp); 写 [actor+0xE3C] */
#define S4_ACTOR_HP_OFF          0x0E3Cu        /* 角色/actor 上的当前 HP */

/* ---------- 结算评级(第十轮定案) ----------
 * 0x01149C30 读包顺序与服务端 BuildPlayResult 逐字段吻合:
 *   u8 rankIndex | u32 clearTimeMs | u8 timeBonus | u8 clientRank | u8 questMaze
 *   | u8 memberCount | (u16 userId + u32 clearTimeMs)*N
 * 宿主 VEV_RANKING.strength 期望 1..8, 故发 rankIndex+1。 */
#define S4_PLAY_RESULT           0x01149C30u
#define S4_PLAY_RESULT_SIG       {0x55,0x8B,0xEC,0x8B,0x0D}
#define S4_NOTI_ID_PLAY_RESULT   0x0022u
#define S4_PKT_RANK_OFF          0u

/* ---------- 移动坐标(第十一轮定案) ----------
 * 位置在 **actor 对象** 上, 是 3 个连续 float: +0x24=x, +0x28=y, +0x2C=z。
 * 证据(字节级):
 *   0x0176765D  movss xmm0,[ecx+0x24] → 0x0176766A [+0x28] → 0x01767677 [+0x2C]  (三连读)
 *   0x01776A97  同样三连读
 *   0x006C19A9  [+0x24] 与 0x006C19BF [+0x28] 相邻读入 [ebp-0x70]/[ebp-0x6c] 后送 0x006C1310
 * 写入侧: USER_POSITION(0x16) 处理函数 0x0118D150 读包 (u16 id, i16 x, i16 y, u8 dir, u16 speed)
 *         后经虚槽 [vtable+0x2F8] 调 SetPosition(x,y,dir,speed)。
 * ⚠ actor 对象 ≠ *S4_CHAR_GLOBAL(那是"当前角色"包装)。运行时用差分扫描确认哪个指针带这组 float。 */
#define S4_ACTOR_POS_X_OFF       0x24u
#define S4_ACTOR_POS_Y_OFF       0x28u
#define S4_ACTOR_POS_Z_OFF       0x2Cu
#define S4_NOTI_ID_USER_POSITION 0x0016u
#define S4_USER_POSITION         0x0118D150u   /* NOTI 0x16: u16 id | i16 x | i16 y | u8 dir | u16 speed */
#define S4_USER_POSITION_SIG     {0x55,0x8B,0xEC,0x83,0xEC,0x1C}

/* ---------- 背击判定(第十一轮定案, 字节级确证) ----------
 * 0x0104AA50(actor) -> bool:  "攻击者朝向 == 目标朝向" ⇒ 从背后命中。
 *   0x0104AA7D 取本地用户(call 0x1A6BA40)
 *   0x0104AAC7~0x0104AADF  attacker->vtable[0x32C]() vs target->vtable[0x32C]()
 *   0x0104AAE1  cmp eax,edi; jne -> 0(朝向不同=正面)
 *   末尾再比对 vtable[0x494]() == *0x03B3DFB8 (确认是本机造成)
 * 唯一调用者: 0x0105DB29 (在伤害入队 0x01054420 之前) ⇒ al=1 走"背击"分支 0x0105DA20
 * ⇒ 在 0x0104AA50 入口挂桩, 返回前读 EAX 即可知道本次命中是否背击。
 * ⚠ 注意: 它是"每个命中"调用一次, 需与命中计数配对, 不要独立震动。 */
#define S4_FN_IS_BACK_ATTACK     0x0104AA50u
#define S4_FN_IS_BACK_ATTACK_SIG {0x55,0x8B,0xEC,0xE8}
#define S4_ACTOR_DIR_VFUNC_SLOT  0x32Cu        /* 朝向(朝向比较的虚槽) */
#define S4_ACTOR_SELF_VFUNC_SLOT 0x494u        /* 取"归属自己"的虚槽 */

/* ---------- 伤害应用(暴击/破招 的候选落点) ----------
 * 0x0105DAB0(actorAttacker, ?, base, ?..) 7 个调用者; 内部:
 *   0x0105DB29 call 0x0104AA50  → 0x0105DB31 test al,al; je
 *   ⇒ 真分支 0x0105DB48 call 0x0105DA20 (背击专用伤害路径)
 *   0x0105DB66 call 0x01054420 (伤害入队, 最终会进 idx0 聚合器)
 * ⇒ 在 0x0105DAB0 入口挂桩可同时拿到"本次命中是否背击"。 */
#define S4_FN_APPLY_DAMAGE       0x0105DAB0u
#define S4_FN_APPLY_DAMAGE_SIG   {0x55,0x8B,0xEC,0xA1}
#define S4_FN_BACK_DMG_PATH      0x0105DA20u
#define S4_FN_ENQUEUE_DMG        0x01054420u

/* ---------- 真震屏(第十一轮修正: 0x0063B8C0 不是震屏) ----------
 * code-cc 复核: 0x0063B8C0 是"设置效果对象参数 + 投递 tag=0x12304 的效果记录"。
 * 真震屏候选:
 *   0x0063BC30  跳表 0x0063BD3C, mode 2..11, 10 个全局各自 add [g],1 + mov byte [0x039A6159],1
 *   0x0063B920  把这族全局两两相加写 [esi+0x10..0x2C] (唯一调用者 0x0054B377)
 * ⚠ 尚未在实机确认哪一个对应"屏幕震动"; 保留为观察项。 */
#define S4_SHAKE_REAL_A          0x0063BC30u
#define S4_SHAKE_REAL_B          0x0063B920u
#define S4_SHAKE_MODE_TABLE      0x0063BD3Cu
#define S4_SHAKE_FLAG_BYTE       0x039A6159u

/* ---------- 探针表 ---------- */
enum {
    PROBE_DMG_AGGREGATOR = 0,   /* 命中/伤害(核心) */
    PROBE_SHAKE_SEASON,         /* 震屏候选(标定) */
    PROBE_DSTR,                 /* 字符串表解码(文本通道; 整函数替换式) */
    PROBE_TEXTOUTW,             /* TextOutW IAT(标定, 另一条文本路) */
    PROBE_DIE_MONSTER,          /* 怪物死亡通知 reader(服务端 NOTI 0x26) */
    PROBE_CHANGE_HP,            /* 受击 HP 通知(NOTI 0x88) -> VEV_HP_LOST */
    PROBE_PLAY_RESULT,          /* 结算评级(NOTI 0x22) -> VEV_RANKING */
    PROBE_BACK_ATTACK,          /* 背击判定 0x0104AA50 -> VEV_BACK */
    PROBE_USER_POSITION,        /* 移动坐标(NOTI 0x16) -> VEV_MOVE */
    S4_PROBE_COUNT
};

/* 对外: 把镜像 VA 换算成运行期地址 */
DWORD s4_client_addr(DWORD preferredVa);
/* 客户端身份校验(字节签名), 0=不匹配(禁止装钩) */
int   s4_validate_client(void);
/* 安装/卸载全部探针(签名不过的跳过并记日志) */
int   probe_install(void);
void  probe_uninstall(void);

#endif /* S4A21_ADDRS_H */
