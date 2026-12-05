// world.h — 城镇场景：.map / .til / .ani 解析与绘制（M7b）
#pragma once
#include <array>
#include <cstdint>
#include <utility>
#include <string>
#include <vector>

#include "asset.h"
#include "asset_db.h"
#include "pvf.h"
#include "renderer.h"

struct AniFrameInfo {
    int image = 0;
    int32_t offX = 0, offY = 0;
    uint32_t delayMs = 40;
};

struct Ani {
    std::string imgPath;
    std::vector<AniFrameInfo> frames;
    int family = 0;      // 1=frames, 2=chunks
    bool ok = false;
};

// .map 里的一层图块（.til -> [IMAGE] + 帧号）
struct MapTile {
    std::string til;
    std::string img;
    int frame = 0;
    int assetId = -1;
    Img imgData;
    bool ok = false;
    // .til 的 [pass type]：文本网格（实测 14x23，值为 0/2）。
    // 与图像尺寸(224x203)不成比例，且只有 0/2 两档 —— 判定为**通行/碰撞**数据而非渲染数据，
    // 先原样解析保存，等确认格子->世界坐标的换算再做碰撞。
    int gridW = 0, gridH = 0;
    std::vector<uint8_t> grid;
    int gridWalkable = 0, gridBlocked = 0;
};

// .map [animation] 里的一个对象
struct MapObject {
    std::string ani;
    std::string layer;      // [close] / [normal] / [bottom] / [distantback] ...
    float x = 0, y = 0;
    int rank = 4;
    Ani anim;
    int assetId = -1;
    Img imgData;
};

// 角色：一个 .ani + 它引用的 .img（.ani 的 path 里可能有 %04d，表示分部件图）
struct Actor {
    Ani ani;
    Img imgData;
    int assetId = -1;
    bool Load(const Pvf& pvf, const AssetDb& db, const std::string& aniPath,
              void (*log)(const char* fmt, ...));
    int lastResult = 0;   // 0=画了, 1=无帧, 2=帧越界, 3=空图, 4=无纹理
    // flip=true 时水平镜像（朝向另一边），偏移也一起镜像
    void Draw(SpriteRenderer& r, float camX, float camY, float px, float py, uint32_t timeMs,
              bool flip = false) const;
};

// .map [monster] 里的一只怪：id 模板 + 地图坐标
//   行格式： 19 1 0 453 244 0 1 1 反引号[fixed]反引号 反引号[normal]反引号
struct MapMonster {
    int id = 0;
    float x = 0, y = 0;
};

// NPC 头顶名字（[field name] <表::key> -> npc.chn.str）
struct NpcInfo {
    float x = 0, y = 0;
    int idx = 0;          // .map [NPC] 的 npcIndex（npc.lst 用它找脚本）
    std::string name;
};

class World {
public:
    bool Load(const Pvf& pvf, const AssetDb& db, const std::string& mapPath,
              void (*log)(const char* fmt, ...));
    // mode: "" = 全部, "tiles" = 只画图块, "objects" = 只画对象
    void Draw(SpriteRenderer& r, float camX, float camY, uint32_t timeMs,
              const std::string& mode = std::string());
    // 可走区域（.map [town movable area]，单位：地图像素）
    const std::vector<std::array<float, 4>>& Movable() const { return movable_; }
    // [virtual movable area]（城镇实际可走范围；比 [town movable area] 的窄条更靠谱）
    const std::vector<std::array<float, 4>>& VirtualMovable() const { return virtualMovable_; }
    const std::string& MapPath() const { return mapPath_; }
    bool Loaded() const { return loaded_; }
    // [pathgate pos]：房间的出入口坐标（每行一对 x y）
    const std::vector<std::pair<float, float>>& Pathgates() const { return pathgates_; }
    const std::vector<NpcInfo>& Npcs() const { return npcs_; }
    const std::vector<MapMonster>& Monsters() const { return monsters_; }
    size_t TileCount() const { return tiles_.size(); }
    size_t ObjectCount() const { return objects_.size(); }

private:
    std::string mapPath_;
    std::vector<MapTile> tiles_;
    std::vector<MapObject> objects_;
    std::vector<std::array<float, 4>> movable_;
    std::vector<std::array<float, 4>> virtualMovable_;
    std::vector<std::pair<float, float>> pathgates_;
    std::vector<NpcInfo> npcs_;
    std::vector<MapMonster> monsters_;
    bool loaded_ = false;
};
