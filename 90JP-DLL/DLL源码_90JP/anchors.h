#ifndef VIB_ANCHORS_H
#define VIB_ANCHORS_H
/* ============================================================
 * 90JP (ARAD.exe, "终末之光：前") 震动采集锚点表
 * ============================================================
 * 目标客户端: <GAME_DIR>
 *   PE: x86 PE32, ImageBase 0x400000, SizeOfImage 0x56FC000
 *       TimeDateStamp 1510107643, 原始镜像 89,706,496 B
 *       (磁盘带壳 91,209,728 B; 段名被篡改 '   '/'.paim'/...</nxywxgyn'
 *        但 .idata/.import 正常, 代码段 R/W/X, 非强壳)
 *   官方插件机制: arad-extend-dll\  (桥 arad_client_bridge.dll 扫描加载,
 *        入口导出 AradPluginInitializeV1 / AradPluginShutdownV1)
 *
 * 【锚点来源分级】(实机标定前，全部按此分级使用)
 *   [A] 结构与 90US 同源，但地址未在 90JP 上反汇编验证 —— 一律先试
 *   [B] 需要运行期扫描/探测才能确定的地址 —— 走 probe_* 结果
 *   [C] 编译期常量(与游戏无关): IAT 槽、结构偏移、段范围 —— 直接沿用
 *
 * ⚠ 90US 的绝对地址在 90JP 上【不可直接用】。本表先放 90US 值作为
 *    "候选起点"，全部经 g_addr[] 运行期校验后才会被使用；校验不过的
 *    一律不发事件，并在日志里明确写出"锚点无效"。
 * ============================================================ */

/* ---------------- [C] 编译期常量: 与游戏无关 ---------------- */

/* 玩家/相机/评分对象等全局变量自身的"槽位偏移"由 probe 阶段扫描确定 */

/* 90JP 磁盘文件大小(校验用, 防对错版本) */
#define JP_EXE_SIZE          91209728u
/* 90JP 原始(解壳后)镜像大小 —— 桥日志 original_image_size=89706496 */
#define JP_ORIGINAL_IMAGE    89706496u
/* 代码段范围(来自 PE 节表; 运行期用 VirtualQuery 再验一次) */
#define JP_CODE_BEGIN        0x00401000u
#define JP_CODE_END          0x050D5000u     /* 0x1000 + 0x4FC4000 */

/* 90JP 磁盘镜像 md5 (对照 ARAD.exe) */
/* 00d3c4aaa46c9d9430e5a9b4864f3094 ---- 见 README.md */

/* ---------------- 90US 候选锚点(仅作搜索起点, 未验证) ---------------- */

/* 全局指针槽 (90US) */
#define US_N2500_PTR         0x04294CE8u   /* 玩家角色对象 n2500 */
#define US_SCORE_PTR         0x04187B54u   /* 评分对象 dword_4187B54 */
#define US_UI_MGR_PTR        0x04189AC0u   /* UI 管理器 */
#define US_DAMAGE_FONT       0x0415D2B4u   /* 飘字容器全局 */
#define US_AI_MANAGER        0x0415C5D8u   /* 行为管理器单例 */
#define US_POS_OBJ           0x0418A458u   /* n964 位置对象 */
#define US_CAM_OBJ           0x04158A38u   /* 相机对象 */
#define US_DECODE_TBL        0x042D43E0u   /* 加密表基址 DecodeAdr */

/* 函数锚点 (90US) */
#define US_FN_FONT_INIT      0x00E010E0u   /* 飘字对象初始化(唯一入口) */
#define US_FN_MONSTER_DIE    0x00F20BF0u   /* 怪物死亡(HP<=0 确认后) */
#define US_FN_SHAKE_MERGE    0x01E25540u   /* 相机震动汇聚点 */
#define US_FN_SHAKE_SCREEN   0x01E268F0u   /* 真 [shake screen] 唯一收口 */
#define US_FN_SHAKE_READ     0x01E25760u   /* 读条结束震屏 setter */
#define US_FN_SHAKE_DIRECT   0x01E26F00u   /* 直接写相机震屏字段 */
#define US_FN_RANK_DMG       0x01DD4D60u   /* thiscall(score) -> 当前伤害 */
#define US_FN_RANK_LEVEL     0x01DD2100u   /* thiscall(score,dmg) -> 等级 */
#define US_FN_SLOT_SCORE     0x01DD3900u   /* thiscall(score,slotbits,idx) */

/* 行为 hook 表 (90US, 实测对玩家攻击不触发 —— 保留作参考) */
#define US_HOOK_ON_ATTACK       0x007885A0u
#define US_HOOK_ON_DAMAGE       0x00788480u
#define US_HOOK_ON_START_BATTLE 0x00788730u
#define US_HOOK_ON_RESET_COMBO  0x00788700u
#define US_HOOK_ON_ACTION_END   0x00788760u
#define US_HOOK_ON_TARGET_DIE   0x007884C0u
#define US_HOOK_ON_SHAKE_INPUT  0x02AFADB0u

/* ---------------- 运行期解析后的实际地址(由 anchors_init 填充) ---------------- */
typedef struct {
    /* 全局指针槽 */
    DWORD n2500_ptr;      /* 玩家对象全局 */
    DWORD score_ptr;      /* 评分对象全局 */
    DWORD ui_mgr_ptr;     /* UI 管理器全局 */
    DWORD damage_font;    /* 飘字容器全局 */
    DWORD pos_obj;        /* 位置对象全局 */
    DWORD cam_obj;        /* 相机对象全局 */
    DWORD decode_tbl;     /* 加密表基址 */

    /* 函数地址 */
    DWORD fn_font_init;
    DWORD fn_monster_die;
    DWORD fn_shake_merge;
    DWORD fn_shake_screen;
    DWORD fn_shake_read;
    DWORD fn_shake_direct;
    DWORD fn_rank_dmg;
    DWORD fn_rank_level;
    DWORD fn_slot_score;

    /* 行为 hook 表(7) */
    DWORD hook_targets[7];

    /* 各锚点是否通过校验 */
    DWORD valid_mask;
} VibAnchors;

/* valid_mask 位 */
#define AV_N2500         (1u<<0)
#define AV_SCORE         (1u<<1)
#define AV_UI_MGR        (1u<<2)
#define AV_FONT_GLOBAL   (1u<<3)
#define AV_POS           (1u<<4)
#define AV_CAM           (1u<<5)
#define AV_DECODE        (1u<<6)
#define AV_FN_FONT_INIT  (1u<<7)
#define AV_FN_DIE        (1u<<8)
#define AV_FN_SHAKES     (1u<<9)
#define AV_HOOKTBL       (1u<<10)

extern VibAnchors g_anchors;

/* 初始化: 先用 90US 候选值 + 运行期校验, 再对失败项跑启发式扫描 */
void anchors_init(void);
/* 扫描结果日志(供人工核对) */
void anchors_dump(void);
/* 校验一个地址是否指向"函数入口"(可执行且首字节不是陷阱) */
int anchors_is_code(DWORD addr);

#endif /* VIB_ANCHORS_H */
