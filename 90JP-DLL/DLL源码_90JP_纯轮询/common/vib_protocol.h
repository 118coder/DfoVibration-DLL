#ifndef VIB_PROTOCOL_H
#define VIB_PROTOCOL_H
/* ============================================================
 * DFO 手柄震动插件 - 共享协议定义 v2
 * ============================================================ */
#include <windows.h>

#pragma pack(push, 1)

#ifndef VIB_SHM_NAME
#define VIB_SHM_NAME       "Local\\DfoVibrationShm"
#endif
#define VIB_SHM_MAGIC      0x564F4656
#define VIB_SHM_VERSION    2
#define VIB_RING_SIZE      (256 * 1024)

/* ---- 事件类型(共享内存) ---- */
enum VibEventType {
    VEV_ATTACK      = 0,
    VEV_DAMAGE      = 1,
    VEV_TARGET_DIE  = 2,
    VEV_RESET_COMBO = 3,
    VEV_START_BATTLE= 4,
    VEV_ACTION_END  = 5,
    VEV_SHAKE_INPUT = 6,
    VEV_HP_LOST     = 7,
    VEV_RATING      = 8,   /* 评分特效: strength=幅度0-100(暴击/破招/背击/评级等) */
    VEV_COMBO       = 9,   /* 连击计数: 引擎叠加 10->60 */
    VEV_FONT        = 10,  /* 飘字事件: strength = a6 类型标志位(见下) */
    VEV_RANKING     = 11,  /* 评分等级写入: strength=评分等级(2~8, 8=特殊动作) */
    VEV_KILLPOINT   = 12,  /* 击杀点/评分点: strength=点数 */
    VEV_DODGE       = 13,  /* 极限闪避: strength=1 */
    VEV_CRIT        = 14,  /* 暴击: strength=1 */
    VEV_BREAK       = 15,  /* 破招: strength=1 */
    VEV_BACK        = 16,  /* 背击: strength=1 */
    VEV_FINAL_KILL  = 17,  /* 最终击杀: strength=击杀数 */
    VEV_AERIAL      = 18,  /* 凌空追击: strength=1 */
    VEV_ARMOR_BREAK = 19,  /* 破甲: strength=1 */
    VEV_BUFF_STACK  = 20,  /* 增益叠加: strength=层数 */
    VEV_KILL        = 21,  /* 释放技能: strength=次数 (n2500[5747]) */
    VEV_SHAKE_SCREEN= 22,  /* 真镜头震动 [shake screen]: strength=强度0-100, count=时间ms */
    VEV_MOVE        = 23,  /* 移动: strength=速度映射0-100(0=停止), 持续型 */
    VEV_SKILL_HIT   = 24,  /* 技能震动: strength=强度0-100, count=时间ms (技能释放/命中) */
    VEV_CRIT_SHAKE  = 25,  /* 暴击/击杀特写震屏: strength=强度0-100, count=时间ms */
};

/* 飘字 a6 类型标志位(源自 E03210 调用者) */
#define FONT_FLAG_PLAYER_ATTACK 0x01   /* 玩家攻击 */
#define FONT_FLAG_PLAYER_HIT    0x02   /* 玩家受击 */
#define FONT_FLAG_EFFECT        0x04   /* 特效飘字(随机偏移) */
#define FONT_FLAG_STATE         0x08   /* 状态类(无敌/霸体) */
#define FONT_FLAG_SPECIAL       0x10   /* 特殊(受击状态) */
#define FONT_FLAG_HP            0x20   /* HP数值飘字(双行) */
#define FONT_FLAG_OTHER         0x40   /* 其他/未知位 */

typedef struct {
    DWORD type;
    DWORD strength;
    DWORD tick;
    DWORD reserved;
} VibEvent;

typedef struct {
    volatile DWORD head;
    volatile DWORD tail;
    DWORD capacity;
    BYTE  data[VIB_RING_SIZE];
} VibRing;

typedef struct {
    DWORD magic;
    DWORD version;
    DWORD gamePid;
    DWORD flags;
    volatile DWORD seq;
    volatile DWORD lastTick;
    DWORD apiVersion[7];
    VibRing ring;
} VibShm;

#pragma pack(pop)

/* ---------------- 配置(TOML) ---------------- */
#define VIB_TOML_FILE      "DfoVibration.toml"
#define VIB_INI_FILE       "DfoVibration.ini"

#define MAP_MAX            64
#define MAP_TARGET_MAX     8

/* 触发源 */
enum {
    TRIG_XINPUT = 0,      /* XInput 标准键/摇杆方向, xid 有效 */
    TRIG_RAW    = 1,      /* RawInput 扩展键(背键/圆盘/滚轮), rawId 有效 */
};

/* 目标动作(每映射一个目标: 键盘组 或 鼠标动作) */
enum {
    TGT_KEYS   = 0,       /* targetKeys[0..n] 键盘 VK 序列 */
    TGT_MOUSEBTN = 1,     /* 鼠标按键: mouseId 1=左 2=右 3=中 4=X1 5=X2 */
    TGT_MOUSE_MOVE = 2,   /* 鼠标 8 向移动: moveDir 1-8, moveSpeed 像素/帧 */
    TGT_MOUSE_SCROLL = 3, /* 滚轮: scrollDir 1=上 2=下 */
};

typedef struct {
    DWORD src;              /* TRIG_XINPUT / TRIG_RAW */
    DWORD xid;              /* XInput 按钮 id (0x01-0x16, 见下) */
    ULONGLONG rawId;        /* RawInput button_id (u64, Sorahk 兼容) */
    DWORD targetType;       /* TGT_* */
    DWORD targetKeys[MAP_TARGET_MAX];
    DWORD mouseId;          /* TGT_MOUSEBTN */
    DWORD moveDir;          /* TGT_MOUSE_MOVE: 1=上 2=上右 3=右 4=下右 5=下 6=下左 7=左 8=上左 */
    DWORD moveSpeed;        /* 移动速度(像素/帧) */
    DWORD scrollDir;        /* TGT_MOUSE_SCROLL */
    int   turbo;            /* 连发间隔 ms, 0=关闭 */
    int   duration;         /* 单次按键持续 ms */
    int   enabled;
    wchar_t note[40];
} VibMapEntry;

/* XInput 按钮 id (与 Sorahk xinput.rs 编号一致) */
enum {
    XID_A = 0x01, XID_B = 0x02, XID_X = 0x03, XID_Y = 0x04,
    XID_LB = 0x05, XID_RB = 0x06, XID_LS_CLICK = 0x07, XID_RS_CLICK = 0x08,
    XID_LT = 0x09, XID_RT = 0x0A, XID_DPAD_UP = 0x0B, XID_DPAD_DOWN = 0x0C,
    XID_DPAD_LEFT = 0x0D, XID_DPAD_RIGHT = 0x0E, XID_BACK = 0x0F, XID_START = 0x10,
    XID_LS_UP = 0x11, XID_LS_DOWN = 0x12, XID_LS_LEFT = 0x13, XID_LS_RIGHT = 0x14,
    XID_RS_UP = 0x15, XID_RS_DOWN = 0x16, XID_RS_LEFT = 0x17, XID_RS_RIGHT = 0x18,
};

/* 震动参数 */
typedef struct {
    int   enabled;
    int   autostart;
    int   attackGain;
    int   damageGain;
    int   shakeGain;
    int   moveGain;
    int   maxStrength;
    int   decayMs;
    int   hitBoost;
    int   startPulse;
    int   killPulse;
    int   killGain;          /* 怪物死亡震动 (VEV_KILL) */
    int   shakeScreenGain;   /* 镜头震动 [shake screen] (VEV_SHAKE_SCREEN) */
} VibSettings;

#define VIB_SETTINGS_DEFAULT { 1, 1, 40, 60, 80, 20, 100, 180, 15, 35, 50, 60, 60 }

/* ---------------- 旧版配置(兼容 DLL 与 ini 工具) ---------------- */
enum {
    VIB_PAD_X = 0, VIB_PAD_A, VIB_PAD_B, VIB_PAD_Y, VIB_PAD_LB, VIB_PAD_RB,
    VIB_PAD_LT, VIB_PAD_RT, VIB_PAD_BACK, VIB_PAD_START, VIB_PAD_LEFT,
    VIB_PAD_RIGHT, VIB_PAD_UP, VIB_PAD_DOWN, VIB_PAD_LS, VIB_PAD_RS
};

typedef struct {
    int   enabled;
    int   autostart;
    int   attackGain;
    int   damageGain;
    int   shakeGain;
    int   moveGain;
    int   maxStrength;
    int   decayMs;
    int   hitBoost;
    int   startPulse;
    int   killPulse;
    int   killGain;          /* 怪物死亡震动 (VEV_KILL) */
    int   shakeScreenGain;   /* 镜头震动 [shake screen] (VEV_SHAKE_SCREEN) */
    DWORD padMap[16];
} VibConfig;

#define VIB_CFG_DEFAULT { \
    1, 1, 40, 60, 80, 20, 100, 180, 15, 35, 50, 60, 60, \
    {0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0} }

/* 映射预设组 */
typedef struct {
    wchar_t name[64];
    int     count;
    VibMapEntry maps[MAP_MAX];
} VibPreset;

/* ---------------- 90JP(ARAD.exe "终末之光：前") 锚点表 ----------------
 * 来源: 90US 基线 + US->JP 映射表; 每个 hook 的序言(sig)与覆盖长度(hookLen)
 *       均已对 ARAD.exe(91,209,728 B, ImageBase 0x400000) 反汇编逐字节核对。
 * 注意: 90US 的绝对地址在 90JP 上全部无效, 一律用下面这组。
 * US->JP 对照(用途: US地址 -> JP地址):
 *   飘字创建入口 0x00E010E0 -> 0x00D84500   评分取伤害 0x1DD4D60 -> 0x01E797E0
 *   评分等级判定 0x1DD2100 -> 0x01E76B00    槽评分     0x1DD3900 -> 0x01E78380
 *   玩家对象全局 0x04294CE8 -> 0x043F7050   评分对象全局 0x04187B54 -> 0x042F099C
 *   移动坐标全局 0x0418A458 -> 0x042F32D0   怪物死亡   0x00F20BF0 -> 0x01E0C570
 *   震屏核心     0x1E25540  -> 0x01ECBEE0   震屏收口   0x1E268F0  -> 0x01ECD270
 *   相机写setter 0x1E25760  -> 0x01ECC100   赛季震屏setter 0x1E26F00 -> 0x01EC95E0
 *   BOSS死亡震屏 (US无)      -> 0x01ECC6A0 (hookLen 必须 12)
 *
 * ★ 2026-10-21 逐字节重验证（详见外目录 复核报告_20261021.md）:
 *   - 0x01ECC6A0 不是"击杀事件": 实测 3 参整数 setter (ret 0xC), 6 个调用点,
 *     参数为 (bool isSelf, 30, 6000), 只写 [this+0x7EC/+0x7F0/+0x7F4]。US 侧无此探针。
 *   - 0x01EC95E0 不是"赛季震屏": 实测 2 参 setter (ret 8), 348 个调用点,
 *     只写 [this+0x118/+0x11C/+0x120]。US 侧无此探针。
 *   - 0x01ECD270 不是独立函数: 是 0x1ECBEE0 的纯转发器 (ret 0x28, 10 参原样转发)。
 *   - 0x01ECBEE0 是 10 栈参 (ret 0x28), 不是 2 参; 真身 0x1ECBEE0..0x1ECC100 (150 条)。
 *   - 0x042F32D0 是带 vtable(0x3E2B95C)/ctor(0x2D67A60) 的全局对象, getter 0x117D7B0
 *     返回 obj+4 (x/y/z 连续三个 float, +12 亦有数据)。写入者为 0x1EE0B50 构造的对象,
 *     每帧由 [esi+0x94] 的虚函数 [edx+0x16C] 取位置后写入。★ 不是玩家坐标。 ★
 *   - initializer 0xD823F0 是 thiscall + 9 栈参 (ret 0x28), 不是 cdecl 8 参。
 * 已删除(JP 无同形物 / 宿主不消费):
 *   g_hookTargets[7] 行为 hook 组; TextOutW IAT; 飘字容器轮询;
 *   速度解码表 0x042D43E0; 击杀计数 n2500+0x59CC; 相机轮询 0x04158A38; FN_GET_EXTPOOL
 * ------------------------------------------------------------ */

/* ---- hook 目标函数(含 sig 与指令边界 hookLen) ---- */
#define JP_FN_FONT_CREATE  0x00D84500u  /* 飘字创建入口(cdecl)  sig 55 8B EC 6A FF 68 ..  L=10 */
#define JP_FN_MONSTER_DIE  0x01E0C570u  /* 怪物死亡上报(thiscall) sig 55 8B EC 6A FF 68 .. L=10 */
#define JP_FN_BOSS_KILL    0x01ECC6A0u  /* ⚠非击杀! 3参setter(ret 0xC) sig 55 8B EC 56 8B F1 FF 15 .. L=12 */
#define JP_FN_SEASON_SHAKE 0x01EC95E0u  /* 2参setter(ret 8) 348调用. ★不再 hook 入口, 见 _BODY */
#define JP_FN_SEASON_BODY  0x01EC95F4u  /* ★2026-10-27 探针3实际 hook 点 = setter 体内第一条指令
                                         *   mov [esi+0x118],edi (6B: 89 BE 18 01 00 00)。
                                         *   官方 AradSeasonShake.dll 20B 补丁恰覆盖入口..0x01EC95F3
                                         *   (.rdata 描述表实证), 函数体不碰不校验 ⇒ 体内 hook 与其
                                         *   永不重叠, 双方共存, 无需让位。此刻 ESI=this EDI=amp EAX=dur */
#define JP_FN_SHAKE_CORE   0x01ECBEE0u  /* 震动核心 10栈参(ret 0x28) sig .. 8A 45 24 56 8B F1 84 C0    L=11 */
#define JP_FN_SHAKE_SCREEN 0x01ECD270u  /* =0x1ECBEE0 的转发器(ret 0x28) sig .. 8B 45 2C               L=6  */
#define JP_FN_CAM_SETTER   0x01ECC100u  /* 相机写 setter(thiscall) sig 55 8B EC 51 8A 45 08 56 8B F1 L=10 */

/* ---- 全局指针槽 ---- */
#define JP_PLAYER_OBJ      0x043F7050u  /* 玩家对象全局 */
#define JP_SCORE_OBJ       0x042F099Cu  /* 评分对象全局 */
#define JP_POS_GLOBAL      0x042F32D0u  /* ⚠ 非玩家坐标! 全局对象基址; getter 0x117D7B0 -> obj+4
                                         *   +4/+8/+0xC 为连续三个 float(x/y/z), 由 0x1EE0B50 所有对象
                                         *   每帧写入。语义疑为相机/场景位置, 非角色位置。 */

/* ---- 裸调游戏函数(评分轮询, 调用前有门禁) ---- */
#define JP_FN_RANK_DMG     0x01E797E0u  /* thiscall(评分对象), 0 栈参(ret): -> 伤害值 */
#define JP_FN_RANK_LEVEL   0x01E76B00u  /* thiscall(评分对象) + 1 栈参(ret 4) -> 等级 0..8 */
#define JP_FN_SLOT_SCORE   0x01E78380u  /* thiscall(评分对象) + 2 栈参(ret 8): (slot, idx) -> float
                                         *   ⚠ 不是 3 参; slot>=0x11 或 idx>=8 -> 0xC0000417 终止
                                         *   slot: 对象槽位号 0..0x10 ; idx: 命中类别 0..7
                                         *   取值地址 = obj + idx*0x124 + slot*8 + 0x88 */

/* 玩家对象上的"当前命中类别"虚调用槽(0..7)。
 * 游戏自身用法: mov ecx,[0x43F7050]; mov edx,[ecx]; call [edx+0xC08]  (6 处同形实证)
 * 返回值即 slot_score 的 idx 参数；-1 表示"无当前类别"。
 * IDA 反编译 sub_1342060 case 8/9 直接佐证:
 *     v43 = player->vf(3080) ; slot_score(score, 5u, v43)   // 3080 == 0xC08 */
#define JP_IDX_VSLOT       0x0C08

/* ---- 凌空追击判据(照抄游戏 IsBounce = sub_C5DD70) ----
 * 目标取自 [player + 0x58]（游戏 sub_1EC26A0 = *(this+22)）。
 * 判定: target->vf(0x3C)() != 0 && target->vf(0xE4)() == 4 && target->vf(0x8E4)() == 1 */
#define JP_OFF_TARGET      0x0058      /* 玩家对象 -> 攻击目标指针 */
#define JP_VF_VALID        0x003C      /* 目标: 是否有效(bool) */
#define JP_VF_STATE        0x00E4      /* 目标: 状态枚举(4 = 空中/弹跳) */
#define JP_VF_AIRCNT       0x08E4      /* 目标: 空中连击附加计数(==1 才成立) */
#define JP_STATE_AIR       4           /* 状态码: 空中/弹跳 */

/* ---- 结构偏移(JP 实证, 与 US 不同!) ---- */
#define JP_OFF_HP_LO       0x0CD8       /* 单位当前 HP  lo */
#define JP_OFF_HP_HI       0x0CDC       /* 单位当前 HP  hi */
#define JP_OFF_MAXHP_LO    0x0CE0       /* 单位最大 HP  lo */
#define JP_OFF_MAXHP_HI    0x0CE4       /* 单位最大 HP  hi */
#define JP_OFF_RANK_DMG    0x0BE8       /* 评分对象: 伤害/等级字段 */
#define JP_OFF_RANK_PT     0x0C0C       /* 评分对象: 评分点累加器(读后清零, US=3084) */
#define JP_OFF_DIED_FLAG   0x0258       /* 单位: 死亡上报标记(首次上报时 == 0) */
#define JP_RANKDMG_VSLOT   0x0C08       /* rank_dmg 内部无条件虚调用槽(崩溃风险点) */

/* ---- 场景对象(=震屏管理器, 2026-10-27 定案) ----
 * 所有震屏状态都在同一个对象上: 场景(Scene)。
 * 身份铁证: 0x01EE2740 = Scene::Update(每帧), 它写 0x42F32D0 相机坐标,
 * 尾部直接 mov ecx,esi(场景); call 0x01EC9890(消费 +0x118)。
 * setter 的 this 全部经 [X+0x110]/[x+0x1438]/[管理器+0x54] 等链到达场景;
 * ★ 场景指针无全局根(0x042D416C 只是 malloc(1) 哨兵), 纯轮询不可行。 */
#define JP_SCENE_REQ_AMP   0x0118       /* 场景+0x118: 震屏请求振幅(setter arg1 写入) */
#define JP_SCENE_REQ_DUR   0x0120       /* 场景+0x120: 震屏请求时长(setter arg2 写入) */
#define JP_SCENE_BOSS_T0   0x07EC       /* 场景+0x7EC: BOSS 窗口 GetTickCount(探针2 写入) */
#define JP_SCENE_SHK_AMP   0x07A0       /* 场景+0x7A0: 活跃震动幅度float(shakeCore 写入) */
#define JP_SCENE_SHK_MODE  0x07BC       /* 场景+0x7BC: 活跃震动模式(1/2) */

/* ---------------- hook 索引(与 hooks.c 的 g_probes 顺序一致) ---------------- */
enum {
    JP_HOOK_FONT    = 0,   /* 0x00D84500 飘字创建入口      (发射: FONT 六位) */
    JP_HOOK_MONDIE  = 1,   /* 0x01E0C570 怪物死亡上报      (发射: TARGET_DIE) */
    JP_HOOK_BOSS    = 2,   /* 0x01ECC6A0 BOSS 击杀震屏     (发射: FINAL_KILL) */
    JP_HOOK_SEASON  = 3,   /* 0x01EC95E0 赛季震屏 setter   (发射: KILL) */
    JP_HOOK_SHCORE  = 4,   /* 0x01ECBEE0 震屏核心          (log-only, 默认不装) */
    JP_HOOK_SHSCR   = 5,   /* 0x01ECD270 震屏收口          (log-only, 默认不装) */
    JP_HOOK_CAMSET  = 6,   /* 0x01ECC100 相机写 setter     (log-only, 默认不装) */
    HOOK_COUNT      = 7
};

static const DWORD g_hookTargets[HOOK_COUNT] = {
    JP_FN_FONT_CREATE, JP_FN_MONSTER_DIE, JP_FN_BOSS_KILL, JP_FN_SEASON_BODY,
    JP_FN_SHAKE_CORE,  JP_FN_SHAKE_SCREEN, JP_FN_CAM_SETTER,
};

/* ---------------- Sorahk 兼容常量 ---------------- */
#define RAW_SKIP_BYTES      5
#define RAW_MIN_DATA_SIZE   10
#define FNV32_OFFSET        0x811c9dc5u
#define FNV32_PRIME         0x01000193u
#define FNV64_OFFSET        0xcbf29ce484222325ull
#define FNV64_PRIME         0x100000001b3ull

static inline DWORD fnv1a_u32(DWORD h, DWORD v) { h ^= v; return h * FNV32_PRIME; }
static inline ULONGLONG fnv1a_u64(ULONGLONG h, ULONGLONG v) { h ^= v; return h * FNV64_PRIME; }

#endif /* VIB_PROTOCOL_H */
