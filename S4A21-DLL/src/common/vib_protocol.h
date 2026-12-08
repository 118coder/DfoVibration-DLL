#ifndef VIB_PROTOCOL_H
#define VIB_PROTOCOL_H
/* ============================================================
 * DFO 手柄震动插件 - DLL/宿主 共享 ABI  v2
 * ------------------------------------------------------------
 * 本文件是【唯一的跨进程契约】。改动规则:
 *   1. VibShm / VibRing / VibEvent 的字段顺序与大小不可改;
 *      确需扩展时只能往 apiVersion[] 挪, 并同时升 VIB_SHM_VERSION。
 *   2. 只放 DLL 也需要的东西。宿主专有的结构 (VibSettings / VibPreset /
 *      按键映射 / XInput id 表) 不进本文件 —— 它们与 DLL 无关,
 *      混进来会让"改宿主"看起来像"改协议"。
 *   3. 事件语义: DLL 负责【识别事件 + 强度归一化到 0..100】,
 *      宿主负责【强度 -> 马达输出 / 模式 / 增益 / 持续时间】。
 *      这就是 90JP 的路线: DLL 只上报, 宿主转译。
 * ============================================================ */
#include <windows.h>

#pragma pack(push, 1)

#define VIB_SHM_NAME       "Local\\DfoVibrationShm"
#define VIB_SHM_MAGIC      0x564F4656u   /* 'VFOV' */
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
    VEV_RATING      = 8,
    VEV_COMBO       = 9,
    VEV_FONT        = 10,
    VEV_RANKING     = 11,   /* strength = 评级 1..8 */
    VEV_KILLPOINT   = 12,
    VEV_DODGE       = 13,
    VEV_CRIT        = 14,
    VEV_BREAK       = 15,
    VEV_BACK        = 16,   /* strength = 100, count = 1 */
    VEV_FINAL_KILL  = 17,
    VEV_AERIAL      = 18,
    VEV_ARMOR_BREAK = 19,
    VEV_BUFF_STACK  = 20,
    VEV_KILL        = 21,
    VEV_SHAKE_SCREEN= 22,   /* strength = 强度 0..100, count = 时长 ms */
    VEV_MOVE        = 23,   /* strength = 速度 0..100 (0=停) */
    VEV_SKILL_HIT   = 24,
    VEV_CRIT_SHAKE  = 25,
};

typedef struct {
    DWORD type;       /* VEV_* */
    DWORD strength;   /* 0..100, 含义随 type */
    DWORD tick;       /* GetTickCount() */
    DWORD reserved;   /* 随 type: 计数 / 时长 ms / actorId 等 */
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
    DWORD flags;          /* bit0 = DLL 已附着, bit1 = ring 就绪 */
    volatile DWORD seq;
    volatile DWORD lastTick;
    DWORD apiVersion[7];  /* 探针地址自证, 宿主可据此核对客户端版本 */
    VibRing ring;
} VibShm;

#pragma pack(pop)

#define VIB_FLAG_ATTACHED  0x1u
#define VIB_FLAG_RINGREADY 0x2u

/* 布局不变量: 宿主按这个布局直读, 任何一条不成立都必须立刻停下 */
#ifndef __cplusplus
#if defined(__STDC_VERSION__) && __STDC_VERSION__ >= 201112L
_Static_assert(sizeof(VibEvent) == 16, "VibEvent 必须 16 字节");
_Static_assert(sizeof(VibRing) == 12 + VIB_RING_SIZE, "VibRing 头必须 12 字节");
_Static_assert(sizeof(VibShm) == 64 + VIB_RING_SIZE, "VibShm 布局变了, 宿主会读错");
#endif
#endif

#endif /* VIB_PROTOCOL_H */
