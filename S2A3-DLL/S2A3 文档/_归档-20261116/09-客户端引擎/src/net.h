// net.h — Winsock + DNF entrance 握手（M5a）
#pragma once
#include <cstdint>
#include <string>
#include <vector>

struct EntranceResult {
    bool ok = false;
    std::string key;        // 32 字节会话密钥
    std::string gameIp;
    int gamePort = 0;
    std::string scriptHash; // 脚本压缩包大小等摘要
    std::string error;
};

struct BagItem {
    uint8_t slot = 0;
    uint32_t itemId = 0;
    uint16_t count = 1;
};
extern std::vector<BagItem> g_bagItems;   // noti13 listType=0 收到的真实物品

// noti2 subtype0 解析结果（自己/单个角色）
struct OwnChar {
    bool ok = false;
    uint16_t actorId = 0;
    std::string name;
    std::string guild;
    struct Equip { uint8_t slot; uint32_t itemId; uint8_t flags; uint32_t avatar; uint32_t enchant; };
    std::vector<Equip> equips;
};
extern OwnChar g_ownChar;

// noti24 TOWN_USERS：区域里的用户列表
// 布局：u8 town | u8 area | u16 count | count x (u16 id | u16 x | u16 y | u8 dir | u8 state)
struct TownUser {
    uint16_t id = 0;
    uint16_t x = 0, y = 0;
    uint8_t dir = 0, state = 0;
};
extern std::vector<TownUser> g_townUsers;

// 副本：op28 DUNGEON_INFO / op29 START_MAP
//   op28: u16 副本号 | u8 难度 | u8 迷宫号 | u8 bossX | u8 bossY
//   op29: u8 roomX | u8 roomY | u32 场景种子 | u8 深渊难度 | u8 深渊已出现 | u8 mode
//         mode in (1,2) 时: u16 地图号 | u8 怪物数 | 每只 14B | u8 物件数 | 物件 | u8 收尾
struct DungeonInfo {
    uint16_t id = 0;
    uint8_t difficulty = 0, maze = 0, bossX = 0, bossY = 0;
};
struct RoomMonster {
    uint16_t spawn = 0, seq = 0, monId = 0;
    uint8_t level = 0, type = 0;
};
extern DungeonInfo g_dungeon;
extern std::vector<RoomMonster> g_roomMonsters;
extern uint8_t g_roomX, g_roomY;
extern uint16_t g_roomMapIndex;
extern uint8_t g_roomMode;
extern unsigned g_roomVersion;   // 每收到一次 noti29 自增（换房检测）
// 上行 op48 MOVE_MAP：u8 目标房间 x | u8 目标房间 y
void NetSendMoveMap(uint8_t x, uint8_t y);
// 上行 op297 FINISH_LOADING：明文固定 01 02 07 01 28 04 2d d1 + 8 个 0（16B）
void NetSendFinishLoading();
extern unsigned g_moveFail;      // op48 被拒次数（失败包 2 字节）
extern unsigned g_moveFail;      // op48 被拒次数（失败包 2 字节）
extern uint16_t g_lastDeathSeq;   // 最近一次 noti38 的怪物编号
// 商店购买应答（下行 op21）：u8 ok | u32 金币 | u32 | u32 | u32 | u16 槽 | u32 物品 | u32 数量 | …
extern uint32_t g_gold;
extern unsigned g_buyEvents;
// 下行 noti37 EXP：u8 等级 | u32 总经验 | u32 | u32 | 4×u16 | 2×u32 | u8（30B）
// 下行 noti36 疲劳：u16 总 | u16 上限 | u16 已用 | u16 成长buff（8B）
extern uint8_t g_ownLevel;
extern uint32_t g_ownExp, g_expDelta;
extern uint16_t g_fatigue, g_fatigueMax;
// 最近一次购买成功的目标（引擎本地背包合并用，不依赖服务端补发 noti13）
extern uint16_t g_lastBuySlot;
extern uint32_t g_lastBuyItem, g_lastBuyCount;
extern unsigned g_deathEvents;

// noti21 QUEST_LIST：u8 等级 | u16 条数 | 条数 x u16 questId
// 掉落：noti38 的掉落行 / noti39 的拾取回执
//   noti38: u16 seq | u8 n | n x 22B(itemNo u16 | itemId u32 | count u32 | ... )
//   noti39: u16 itemNo | u16 picker | ...
struct DropItem { uint16_t itemNo = 0; uint32_t itemId = 0; uint32_t count = 0; };
extern std::vector<DropItem> g_newDrops;      // 自上次消费以来新增的掉落
extern std::vector<uint16_t> g_pickedUp;      // 自上次消费以来被捡走的 itemNo
extern uint16_t g_lastDeathSeq;
void NetSendPickup(uint16_t itemNo);
// 上行 op21（CMD21 BUY_ITEM）：u32 物品号 | u32 数量 | u32 店号 | u32 0
void NetSendBuyItem(uint32_t itemId, uint32_t count, uint32_t shopNo);
// 上行 op24（CMD24 SELL_ITEM）：u8 容器 | u16 槽 | u16 数量
void NetSendSellItem(uint8_t container, uint16_t slot, uint16_t count);
extern unsigned g_sellEvents;
extern uint16_t g_lastSellSlot;
extern uint16_t g_lastSellCount;

// noti19 SKILLINFO：两页，每页 u16 技能点 | u8 N | N x (u8 A,u8 B,u8 C,u8 M + M x u8) | u8 P | P x (u8 id,u16 val)
// B = 技能号，C = 等级
struct SkillEntry { uint8_t id = 0, level = 0; };
extern std::vector<SkillEntry> g_skills;
extern uint16_t g_skillPoints;
extern std::vector<uint16_t> g_questIds;
extern uint8_t g_questLevel;
extern uint8_t g_townId, g_townArea;

struct GameResult {
    bool ok = false;
    int frames = 0;
    int loginBytes = 0;
    std::string items;   // noti13 汇总："type0=25 type1=0 ..."
    std::string chars;   // noti2 汇总
    std::string error;
};

// 上行 op37（CMD 37 SET_USER_POSITION）：x u16 | y u16 | dir u8，其余补 0 到 16B。
// 布局依据：模拟服务端 _handle_report_position 的读取顺序 + 真实客户端进城必报这一包。
void NetSendPosition(uint16_t x, uint16_t y, uint8_t dir);
// 上行 op16（选副本）：u16 dungeonIndex | u8 difficulty | u8 type
void NetSendSelectDungeon(uint16_t index, uint8_t difficulty = 0, uint8_t type = 0);
// 上行 op422（CMD42 DIE_MONSTER）：明文信封 + 混淆载荷，**不做 AES 补块**
//   信封 17B: u32 n(=总长-4) | u8 0 | u16 n | u16 0x0010 | u32 nonce | u8 0,0,0 | u8 selector(1..19)
void NetSendKillReport();

class DnfNet {
public:
    bool Init();
    void Shutdown();
    // 完整跑一遍 entrance 握手（0x0B→0x0C→0x05→0x06→token→0x09→0x0A→0x11→0x12→0x01→0x03）
    bool ConnectEntrance(const std::string& host, int port, EntranceResult& out,
                         void (*log)(const char* fmt, ...) = nullptr);
    // 游戏服登录（M5b）：op1 → op4 选角 → 读回 noti13/noti2
    bool GameLogin(const std::string& host, int port, GameResult& out,
                   void (*log)(const char* fmt, ...) = nullptr);

private:
    using Sock = uintptr_t;
    static const int kHdrLen = 11;

    Sock Connect(const std::string& host, int port, std::string& err);
    bool SendFrame(Sock s, uint8_t op, const std::vector<uint8_t>& payload);
    bool RecvFrame(Sock s, uint8_t& op, std::vector<uint8_t>& payload, int timeoutMs = 5000);
    bool RecvExact(Sock s, uint8_t* buf, int n, int timeoutMs);
    bool SendAll(Sock s, const uint8_t* buf, int n);
    void Close(Sock s);
};
