// main.cpp — DNF 5.382 自制引擎（2026-11-14 重写版）
// 说明：上一版被误改损坏（见 RECOVERY-源码损坏记录.md），此文件按同一功能面重写：
//   连服 → 进城镇 → 城镇地图/NPC → 自身角色(身体+武器+动作状态机) → 移动(op37)
//   → 背包/装备/装扮面板 + 图标 + 物品详情 → 小地图 → 属性面板 → op16 进副本
#include <windows.h>
#include <imm.h>
#include <d3d9.h>
#include <cstdio>
#include <cstdarg>
#include <cstring>
#include <cstdlib>
#include <cmath>
#include <string>
#include <vector>
#include <map>
#include <unordered_map>
#include <thread>
#include <algorithm>

#include "asset.h"
#include "asset_db.h"
#include "pvf.h"
#include "renderer.h"
#include "text.h"
#include "ui.h"
#include "world.h"
#include "net.h"

static const int W = 1024, H = 768;

static HWND g_hwnd = nullptr;
static IDirect3D9* g_d3d = nullptr;
static IDirect3DDevice9* g_dev = nullptr;
static SpriteRenderer g_render;
static TextRenderer g_text;
static UiRoot g_ui;
static Pvf g_pvf;
static AssetDb g_assets;
static World g_world;
static volatile bool g_running = true;
static volatile bool g_attackRequest = false;
static volatile bool g_showStats = false;
static volatile bool g_dungeonRequest = false;
static bool g_keyLeft = false, g_keyRight = false, g_keyUp = false, g_keyDown = false;
static float g_mx = -1, g_my = -1;
static bool g_mdown = false;
static bool g_mdownPrev = false;
static bool g_rdown = false;
static bool g_rdownPrev = false;
static float g_px = 474.0f, g_py = 234.0f;   // 自己在地图上的落点
static float g_camX = 0, g_camY = 0;
static float g_fps = 0;
static std::string g_netStatus = "net: connecting...";
static bool g_inDungeon = false;   // 当前是否在副本（决定要不要画副本图块层）
static bool g_showQuests = false;  // Q：可接任务面板
static volatile int g_castRequest = -1;   // 数字键 1..8：技能施放请求
static volatile bool g_shopRequest = false;   // E：和最近 NPC 对话（开店）
static volatile bool g_moveRoomRequest = false;  // F：走门换房（op48）
// HP/MP：初始值来自 swordman.chr 的 [initial value]（HP MAX 180 / MP MAX 140 / MP regen 50.0）
static float g_hp = 180.0f, g_hpMax = 180.0f;
static float g_mp = 140.0f, g_mpMax = 140.0f;
static float g_mpRegen = 50.0f;     // 数值单位未知，引擎按 1% / 秒 处理
static std::string g_toast;         // 最近一条 UI 提示
static DWORD g_toastAt = 0;
static std::string g_logPath;

static void LogLine(const char* fmt, ...) {
    if (g_logPath.empty()) return;
    FILE* f = fopen(g_logPath.c_str(), "a");
    if (!f) return;
    SYSTEMTIME st; GetLocalTime(&st);
    fprintf(f, "[%02d:%02d:%02d.%03d] ", st.wHour, st.wMinute, st.wSecond, st.wMilliseconds);
    va_list ap; va_start(ap, fmt); vfprintf(f, fmt, ap); va_end(ap);
    fputc('\n', f);
    fclose(f);
}
static void NetLog(const char* fmt, ...) {
    char buf[1024];
    va_list ap; va_start(ap, fmt); vsnprintf(buf, sizeof(buf), fmt, ap); va_end(ap);
    LogLine("[net] %s", buf);
}

static std::string LowerStr(std::string s) {
    for (auto& c : s) c = (char)tolower((unsigned char)c);
    return s;
}
static std::string DirName(const std::string& p) {
    size_t s = p.find_last_of('/');
    return s == std::string::npos ? std::string() : p.substr(0, s + 1);
}
static std::string FirstBacktickAfter(const std::string& text, const std::string& key, size_t from) {
    size_t p = key.empty() ? from : text.find(key, from);
    if (p == std::string::npos) return std::string();
    size_t a = text.find('\x60', p);
    if (a == std::string::npos) return std::string();
    size_t b = text.find('\x60', a + 1);
    if (b == std::string::npos) return std::string();
    return text.substr(a + 1, b - a - 1);
}
static void ParseIdList(const std::string& text, std::unordered_map<uint32_t, std::string>& out) {
    size_t p = 0;
    while (p < text.size()) {
        size_t e = text.find('\n', p);
        if (e == std::string::npos) e = text.size();
        std::string line = text.substr(p, e - p);
        p = e + 1;
        size_t i = 0;
        while (i < line.size() && (line[i] == ' ' || line[i] == '\t')) ++i;
        size_t j = i;
        while (j < line.size() && isdigit((unsigned char)line[j])) ++j;
        if (j == i) continue;
        uint32_t id = (uint32_t)strtoul(line.substr(i, j - i).c_str(), nullptr, 10);
        std::string path = FirstBacktickAfter(line, std::string(), 0);
        if (!path.empty()) out[id] = LowerStr(path);
    }
}
static std::string GbkToUtf8(const std::string& s) {
    if (s.empty()) return s;
    int n = MultiByteToWideChar(936, 0, s.data(), (int)s.size(), nullptr, 0);
    if (n <= 0) return s;
    std::wstring w((size_t)n, L'\0');
    MultiByteToWideChar(936, 0, s.data(), (int)s.size(), &w[0], n);
    int m = WideCharToMultiByte(CP_UTF8, 0, w.c_str(), (int)w.size(), nullptr, 0, nullptr, nullptr);
    std::string out((size_t)m, '\0');
    WideCharToMultiByte(CP_UTF8, 0, w.c_str(), (int)w.size(), &out[0], m, nullptr, nullptr);
    return out;
}
static const std::string& StrTable(int which) {
    static std::string equ, stk;
    if (which == 0) { if (equ.empty()) equ = g_pvf.Text("equipment/equipment.chn.str"); return equ; }
    if (stk.empty()) stk = g_pvf.Text("stackable/stackable.chn.str");
    return stk;
}
static std::string LookupStr(const std::string& table, const std::string& key) {
    if (table.empty()) return std::string();
    std::string needle = key + ">";
    size_t p = 0;
    while ((p = table.find(needle, p)) != std::string::npos) {
        if (p == 0 || table[p - 1] == '\n') break;
        p += needle.size();
    }
    if (p == std::string::npos) return std::string();
    size_t v = p + needle.size();
    size_t e = table.find('\r', v);
    if (e == std::string::npos) e = table.find('\n', v);
    if (e == std::string::npos) e = table.size();
    return table.substr(v, e - v);
}
static std::string ItemName(uint32_t id) {
    static std::unordered_map<uint32_t, std::string> cache;
    auto it = cache.find(id);
    if (it != cache.end()) return it->second;
    char key[32];
    snprintf(key, sizeof(key), "name_%u", id);
    std::string v = LookupStr(StrTable(0), key);
    if (v.empty()) v = LookupStr(StrTable(1), key);
    std::string out = GbkToUtf8(v);
    cache[id] = out;
    return out;
}

// ---- 物品详情 ----
struct ItemInfo {
    bool ok = false;
    std::string name, type, stats;
    int rarity = 0, level = 0, weight = 0, price = 0;
    int pa = 0, ma = 0, pd = 0, md = 0;
};
static std::unordered_map<uint32_t, ItemInfo> g_itemInfo;
static int IntAfterKey(const std::string& t, const std::string& k, int def = 0) {
    size_t p = t.find(k);
    if (p == std::string::npos) return def;
    const char* s = t.c_str() + p + k.size();
    while (*s == ' ' || *s == '\t') ++s;
    return atoi(s);
}
static ItemInfo& GetItemInfo(uint32_t id) {
    auto it = g_itemInfo.find(id);
    if (it != g_itemInfo.end()) return it->second;
    ItemInfo& inf = g_itemInfo[id];
    static std::unordered_map<uint32_t, std::string> equMap, stkMap;
    if (equMap.empty()) ParseIdList(g_pvf.Text("equipment/equipment.lst"), equMap);
    if (stkMap.empty()) ParseIdList(g_pvf.Text("stackable/stackable.lst"), stkMap);
    std::string path;
    if (equMap.count(id)) path = "equipment/" + equMap[id];
    else if (stkMap.count(id)) path = "stackable/" + stkMap[id];
    if (path.empty()) return inf;
    std::string text = g_pvf.Text(path);
    if (text.empty()) return inf;
    inf.name = ItemName(id);
    size_t tp = text.find("[equipment type]");
    inf.type = tp == std::string::npos ? std::string() : FirstBacktickAfter(text, "[equipment type]", tp);
    if (!inf.type.empty() && inf.type.front() == '[' && inf.type.back() == ']')
        inf.type = inf.type.substr(1, inf.type.size() - 2);
    inf.rarity = IntAfterKey(text, "[rarity]");
    inf.level = IntAfterKey(text, "[minimum level]");
    inf.weight = IntAfterKey(text, "[weight]");
    inf.price = IntAfterKey(text, "[price]");
    static const char* keys[4] = {"[equipment physical attack]", "[equipment magical attack]",
                                  "[equipment physical defense]", "[equipment magical defense]"};
    static const char* names[4] = {"物理攻击", "魔法攻击", "物理防御", "魔法防御"};
    for (int i = 0; i < 4; ++i) {
        size_t p = text.find(keys[i]);
        if (p == std::string::npos) continue;
        const char* s = text.c_str() + p + strlen(keys[i]);
        while (*s == ' ' || *s == '\t') ++s;
        if (*s != '+' && *s != '-') continue;
        int v = atoi(s);
        if (i == 0) inf.pa = v; else if (i == 1) inf.ma = v;
        else if (i == 2) inf.pd = v; else inf.md = v;
        char line[64];
        snprintf(line, sizeof(line), "%s %+d", names[i], v);
        if (!inf.stats.empty()) inf.stats += "\n";
        inf.stats += line;
    }
    inf.ok = !inf.name.empty();
    return inf;
}

// ---- 图标 ----
struct IconEntry { Img img; int assetId = -1, frame = 0; bool ok = false; };
static std::unordered_map<uint32_t, IconEntry> g_icons;
static int FindImgAnywhere(const std::string& p) {
    int id = g_assets.Find(p);
    if (id < 0) id = g_assets.Find("sprite/" + p);
    if (id < 0) {
        size_t s = p.find_last_of('/');
        if (s != std::string::npos) {
            std::string tn = p.substr(0, s + 1) + "(tn)" + p.substr(s + 1);
            id = g_assets.Find(tn);
            if (id < 0) id = g_assets.Find("sprite/" + tn);
        }
    }
    return id;
}
static bool LoadItemIcon(uint32_t id, IconEntry& out) {
    if (out.ok || out.assetId == -2) return out.ok;
    static std::unordered_map<uint32_t, std::string> equMap, stkMap;
    if (equMap.empty()) ParseIdList(g_pvf.Text("equipment/equipment.lst"), equMap);
    if (stkMap.empty()) ParseIdList(g_pvf.Text("stackable/stackable.lst"), stkMap);
    std::string path;
    if (equMap.count(id)) path = "equipment/" + equMap[id];
    else if (stkMap.count(id)) path = "stackable/" + stkMap[id];
    if (path.empty()) { out.assetId = -2; return false; }
    std::string text = g_pvf.Text(path);
    size_t p = text.find("[icon]");
    if (p == std::string::npos) { out.assetId = -2; return false; }
    std::string img = FirstBacktickAfter(text, "[icon]", p);
    if (img.empty()) { out.assetId = -2; return false; }
    size_t a = text.find('\x60', p);
    size_t b = (a == std::string::npos) ? std::string::npos : text.find('\x60', a + 1);
    int frame = 0;
    if (b != std::string::npos) frame = atoi(text.c_str() + b + 1);
    int aid = FindImgAnywhere(img);
    if (aid < 0) { out.assetId = -2; return false; }
    std::vector<uint8_t> bytes;
    if (!g_assets.Read(aid, bytes) || !out.img.Load(bytes.data(), bytes.size())) {
        out.assetId = -2; return false;
    }
    out.assetId = aid;
    out.frame = (frame >= 0 && (size_t)frame < out.img.Count()) ? frame : 0;
    out.ok = true;
    return true;
}

// ---- 基础属性 ----
static std::unordered_map<std::string, float> g_baseStats;
static void LoadBaseStats() {
    if (!g_baseStats.empty()) return;
    std::string text = g_pvf.Text("character/swordman/swordman.chr");
    if (text.empty()) return;
    size_t a = text.find("[initial value]");
    if (a == std::string::npos) return;
    size_t b = text.find("[growtype", a);
    if (b == std::string::npos) b = text.size();
    std::string block = text.substr(a, b - a);
    size_t p = 0;
    while (p < block.size()) {
        size_t e = block.find('\n', p);
        if (e == std::string::npos) e = block.size();
        std::string line = block.substr(p, e - p);
        p = e + 1;
        if (line.size() < 4 || line[0] != '[') continue;
        size_t rb = line.find(']');
        if (rb == std::string::npos) continue;
        std::string key = line.substr(1, rb - 1);
        g_baseStats[key] = (float)atof(line.c_str() + rb + 1);
    }
    auto baseOf2 = [&](const char* k) {
        auto it = g_baseStats.find(k);
        return it == g_baseStats.end() ? 0.0f : it->second;
    };
    g_hpMax = baseOf2("HP MAX") > 0 ? baseOf2("HP MAX") : 180.0f;
    g_mpMax = baseOf2("MP MAX") > 0 ? baseOf2("MP MAX") : 140.0f;
    g_mpRegen = baseOf2("MP regen speed");
    g_hp = g_hpMax;
    g_mp = g_mpMax;
    LogLine("stats: base keys=%zu HP=%.0f MP=%.0f regen=%.1f", g_baseStats.size(), g_hpMax, g_mpMax,
            g_mpRegen);
}

// ---- 动作状态机 ----
static std::map<std::string, std::string> g_motionPath;
static std::vector<std::string> g_layerDirs;
struct MotionSet { Actor body; std::vector<Actor> layers; size_t dirsTried = 0; bool ok = false; };
static std::map<std::string, MotionSet> g_motions;
static std::string g_curMotion = "stay";
static DWORD g_motionStart = 0;
static int g_attackIdx = 0;

// ---- .lay：装备/装扮层的动作文件表（%s 替换成层目录名，如 sswdc）----
static std::map<std::string, std::vector<std::string>> g_layMotion;
static void LoadLayerTable() {
    if (!g_layMotion.empty()) return;
    std::string t = g_pvf.Text("equipment/character/swordman.lay");
    if (t.empty()) { LogLine("lay: 找不到 swordman.lay"); return; }
    size_t p = 0;
    while (true) {
        size_t lb = t.find('[', p);
        if (lb == std::string::npos) break;
        size_t rb = t.find(']', lb);
        if (rb == std::string::npos) break;
        std::string key = LowerStr(t.substr(lb + 1, rb - lb - 1));
        size_t next = t.find('\n[', rb);
        if (next == std::string::npos) next = t.size();
        std::vector<std::string> vals;
        size_t q = rb;
        while (true) {
            size_t a = t.find('\x60', q);
            if (a == std::string::npos || a >= next) break;
            size_t b = t.find('\x60', a + 1);
            if (b == std::string::npos) break;
            vals.push_back(t.substr(a + 1, b - a - 1));
            q = b + 1;
        }
        if (!key.empty() && !vals.empty()) g_layMotion[key] = vals;
        p = next + 1;
    }
    LogLine("lay: motions=%zu", g_layMotion.size());
}
// 引擎动作名 -> .lay 的段名
static std::string MotionKeyFor(const std::string& name) {
    if (name == "stay") return "waiting motion";
    if (name == "move") return "move motion";
    if (name == "dash") return "dash motion";
    if (name == "jump") return "jump motion";
    if (name == "damage1") return "damage motion 1";
    if (name == "damage2") return "damage motion 2";
    if (name == "down") return "down motion";
    if (name.rfind("attack", 0) == 0) return "attack motion";
    return std::string();
}
static int MotionVariant(const std::string& name) {
    if (name.rfind("attack", 0) == 0 && name.size() > 6) return atoi(name.c_str() + 6) - 1;
    return 0;
}
// 用 .lay 模板拼出层文件；没有模板就返回空
static std::string LayMotionFile(const std::string& key, const std::string& dir, int variant) {
    auto it = g_layMotion.find(key);
    if (it == g_layMotion.end() || it->second.empty()) return std::string();
    size_t idx = (size_t)(variant < 0 ? 0 : variant);
    if (idx >= it->second.size()) idx = it->second.size() - 1;
    std::string s = it->second[idx];
    size_t at = s.find("%s");
    if (at != std::string::npos) {
        std::string base = dir;
        while (!base.empty() && base.back() == '/') base.pop_back();   // 层目录可能自带结尾斜杠
        s.replace(at, 2, base);
    }
    while (s.find("//") != std::string::npos) s.replace(s.find("//"), 2, "/");
    return LowerStr(s);
}

static void LoadMotionTable() {
    if (!g_motionPath.empty()) return;
    std::string text = g_pvf.Text("character/swordman/swordman.chr");
    if (text.empty()) return;
    auto put = [&](const char* key, const char* name) {
        size_t p = text.find(key);
        if (p == std::string::npos) return;
        std::string rel = FirstBacktickAfter(text, key, p);
        if (!rel.empty()) g_motionPath[name] = "character/swordman/" + LowerStr(rel);
    };
    put("[waiting motion]", "stay");
    put("[move motion]", "move");
    put("[dash motion]", "dash");
    put("[jump motion]", "jump");
    put("[damage motion 1]", "damage1");
    put("[damage motion 2]", "damage2");
    put("[down motion]", "down");
    size_t a = text.find("[attack motion]");
    size_t b = text.find("[/attack motion]", a == std::string::npos ? 0 : a);
    if (a != std::string::npos && b != std::string::npos) {
        std::string block = text.substr(a, b - a);
        size_t p = 0; int idx = 1;
        while ((p = block.find('\x60', p)) != std::string::npos) {
            size_t e = block.find('\x60', p + 1);
            if (e == std::string::npos) break;
            std::string rel = block.substr(p + 1, e - p - 1);
            if (!rel.empty())
                g_motionPath["attack" + std::to_string(idx++)] = "character/swordman/" + LowerStr(rel);
            p = e + 1;
        }
    }
    LogLine("motion: table=%zu", g_motionPath.size());
}
static MotionSet& GetMotion(const std::string& name) {
    static MotionSet empty;
    if (g_motionPath.empty()) LoadMotionTable();
    if (g_motionPath.empty()) return empty;
    auto it = g_motions.find(name);
    if (it != g_motions.end() && it->second.dirsTried == g_layerDirs.size()) return it->second;
    MotionSet& m = g_motions[name];
    m.layers.clear();
    m.body = Actor();
    m.dirsTried = g_layerDirs.size();
    auto pit = g_motionPath.find(name);
    if (pit != g_motionPath.end()) m.body.Load(g_pvf, g_assets, pit->second, nullptr);
    // 层：优先按 .lay 的模板解析（层目录 + %s 替换），失败再退回 <dir>/<motion>.ani 的旧猜测
    LoadLayerTable();
    std::string layKey = MotionKeyFor(name);
    int variant = MotionVariant(name);
    for (const auto& d : g_layerDirs) {
        Actor a;
        std::string rel = layKey.empty() ? std::string() : LayMotionFile(layKey, d, variant);
        if (!rel.empty()) {
            if (!a.Load(g_pvf, g_assets, rel, nullptr)) {
                std::string probe = g_pvf.Text(rel);
                LogLine("motion: layer miss %s (pvfBytes=%zu aniOk=%d)", rel.c_str(), probe.size(),
                        a.ani.ok ? 1 : 0);
                a = Actor();
            }
        }
        if (!a.ani.ok) {
            Actor b;
            if (b.Load(g_pvf, g_assets, d + LowerStr(name) + ".ani", nullptr)) a = b;
            else if (!rel.empty()) LogLine("motion: layer fallback miss %s", (d + name + ".ani").c_str());
        }
        if (a.ani.ok) m.layers.push_back(a);
    }
    m.ok = m.body.ani.ok && m.body.imgData.Count() > 0;
    LogLine("motion: loaded %s body=%d layers=%zu", name.c_str(), m.ok ? 1 : 0, m.layers.size());
    return m;
}

// ---- 输入 ----
static LRESULT CALLBACK WndProc(HWND hwnd, UINT msg, WPARAM wp, LPARAM lp) {
    if (msg == WM_DESTROY) { g_running = false; PostQuitMessage(0); return 0; }
    if (msg == WM_KEYDOWN && wp == VK_ESCAPE) { g_running = false; PostQuitMessage(0); return 0; }
    if (msg == WM_KEYDOWN || msg == WM_KEYUP) {
        bool down = (msg == WM_KEYDOWN);
        bool repeat = (lp & (1 << 30)) != 0;
        switch (wp) {
            case VK_LEFT: g_keyLeft = down; return 0;
            case VK_RIGHT: g_keyRight = down; return 0;
            case VK_UP: g_keyUp = down; return 0;
            case VK_DOWN: g_keyDown = down; return 0;
            case VK_TAB: if (down && !repeat) g_showStats = !g_showStats; return 0;
            case 'Q': if (down && !repeat) g_showQuests = !g_showQuests; return 0;
            case 'E':
                if (down && !repeat) {
                    g_shopRequest = true;
                    LogLine("input: E -> shop request");
                }
                return 0;
            case 'F':
                if (down && !repeat) {
                    g_moveRoomRequest = true;
                    LogLine("input: F -> move room request");
                }
                return 0;
            case VK_ESCAPE + 0x1000: break;   // (占位，避免和上面的 ESC 冲突)
            case '1': case '2': case '3': case '4':
            case '5': case '6': case '7': case '8':
                if (down && !repeat) g_castRequest = (int)(wp - '1');
                return 0;
            case 'X': if (down && !repeat) g_attackRequest = true; return 0;
            case 'D': if (down && !repeat) g_dungeonRequest = true; return 0;
            default: break;
        }
    }
    if (msg == WM_MOUSEMOVE) {
        g_mx = (float)(short)LOWORD(lp);
        g_my = (float)(short)HIWORD(lp);
        return 0;
    }
    if (msg == WM_LBUTTONDOWN) { g_mdown = true; g_mx = (float)(short)LOWORD(lp); g_my = (float)(short)HIWORD(lp); return 0; }
    if (msg == WM_RBUTTONDOWN) { g_rdown = true; g_mx = (float)(short)LOWORD(lp); g_my = (float)(short)HIWORD(lp); return 0; }
    if (msg == WM_RBUTTONUP) { g_rdown = false; return 0; }
    if (msg == WM_LBUTTONUP) { g_mdown = false; return 0; }
    return DefWindowProc(hwnd, msg, wp, lp);
}

static void FillRect(float x, float y, float w, float h, D3DCOLOR color) {
    static ImgFrame white;
    if (white.rgba.empty()) {
        white.w = white.h = white.cw = white.ch = 1;
        white.rgba = {255, 255, 255, 255};
    }
    IDirect3DTexture9* t = g_render.Texture(0xAB000001ull, white);
    if (!t) return;
    SpriteRect d; d.x = x; d.y = y; d.w = w; d.h = h;
    g_render.Draw(t, d, 0, 0, 1, 1, color);
}

static bool InitD3D(HWND h) {
    g_d3d = Direct3DCreate9(D3D_SDK_VERSION);
    if (!g_d3d) return false;
    D3DPRESENT_PARAMETERS pp = {};
    pp.Windowed = TRUE;
    pp.SwapEffect = D3DSWAPEFFECT_DISCARD;
    pp.BackBufferFormat = D3DFMT_X8R8G8B8;
    pp.BackBufferWidth = W;
    pp.BackBufferHeight = H;
    pp.hDeviceWindow = h;
    pp.PresentationInterval = D3DPRESENT_INTERVAL_IMMEDIATE;
    if (FAILED(g_d3d->CreateDevice(D3DADAPTER_DEFAULT, D3DDEVTYPE_HAL, h,
                                   D3DCREATE_SOFTWARE_VERTEXPROCESSING, &pp, &g_dev)))
        return false;
    g_dev->SetRenderState(D3DRS_LIGHTING, FALSE);
    g_dev->SetRenderState(D3DRS_ZENABLE, FALSE);
    g_dev->SetRenderState(D3DRS_CULLMODE, D3DCULL_NONE);
    g_dev->SetRenderState(D3DRS_ALPHABLENDENABLE, TRUE);
    g_dev->SetRenderState(D3DRS_SRCBLEND, D3DBLEND_SRCALPHA);
    g_dev->SetRenderState(D3DRS_DESTBLEND, D3DBLEND_INVSRCALPHA);
    g_dev->SetRenderState(D3DRS_ALPHATESTENABLE, TRUE);
    g_dev->SetRenderState(D3DRS_ALPHAREF, 1);
    g_dev->SetRenderState(D3DRS_ALPHAFUNC, D3DCMP_GREATER);
    g_dev->SetSamplerState(0, D3DSAMP_MINFILTER, D3DTEXF_POINT);
    g_dev->SetSamplerState(0, D3DSAMP_MAGFILTER, D3DTEXF_POINT);
    return true;
}

static void InitDungeonLayers() {
    // 从 noti2 的自己装备里取 [layer variation] -> 图层目录（武器层用）
    if (!g_layerDirs.empty() || !g_ownChar.ok) return;
    static std::unordered_map<uint32_t, std::string> equMap;
    if (equMap.empty()) ParseIdList(g_pvf.Text("equipment/equipment.lst"), equMap);
    for (const auto& eq : g_ownChar.equips) {
        auto it = equMap.find(eq.itemId);
        if (it == equMap.end()) continue;
        std::string equPath = "equipment/" + it->second;
        std::string text = g_pvf.Text(equPath);
        size_t p = text.find("[layer variation]");
        if (p == std::string::npos) continue;
        std::string name = FirstBacktickAfter(text, "[layer variation]", p);
        if (name.empty()) continue;
        std::string dir = DirName(equPath) + LowerStr(name) + "/";
        if (std::find(g_layerDirs.begin(), g_layerDirs.end(), dir) == g_layerDirs.end())
            g_layerDirs.push_back(dir);
    }
    LogLine("paperdoll: layer dirs=%zu", g_layerDirs.size());
}

// 怪物资源：monster/monster.lst 的 id -> .mob -> [waiting motion] 的 ani
// .mob 里的路径相对 .mob 所在目录（实测 monster/goblin/animation_goblin2/stay.ani）
static std::map<int, Actor> g_monsterActors;
static Actor* MonsterActor(int id) {
    auto it = g_monsterActors.find(id);
    if (it != g_monsterActors.end()) return it->second.ani.ok ? &it->second : nullptr;
    Actor& a = g_monsterActors[id];
    static std::unordered_map<uint32_t, std::string> mobList;
    if (mobList.empty()) ParseIdList(g_pvf.Text("monster/monster.lst"), mobList);
    auto mit = mobList.find((uint32_t)id);
    if (mit == mobList.end()) {
        LogLine("monster: id %d not in monster.lst", id);
        return nullptr;
    }
    std::string mobPath = "monster/" + mit->second;
    std::string text = g_pvf.Text(mobPath);
    size_t p = text.find("[waiting motion]");
    if (p == std::string::npos) {
        LogLine("monster: %s 没有 [waiting motion]", mobPath.c_str());
        return nullptr;
    }
    std::string rel = FirstBacktickAfter(text, "[waiting motion]", p);
    if (rel.empty()) return nullptr;
    std::string ani = DirName(mobPath) + LowerStr(rel);
    bool ok = a.Load(g_pvf, g_assets, ani, &NetLog);
    LogLine("monster: id=%d mob=%s ani=%s ok=%d", id, mobPath.c_str(), ani.c_str(), ok ? 1 : 0);
    return ok ? &a : nullptr;
}

// ---- 怪物资源与状态 ----
// .mob 里给了 [sight]/[move speed]，客户端自己跑怪物 AI（服务端只发初始房间和死亡）。
struct MonRes {
    Actor stay, move, attack;
    float speed = 120.0f, sight = 300.0f;
    int attackDelayMs = 1500;
    bool ok = false;
};
static std::map<int, MonRes> g_monRes;
static MonRes* MonsterRes(int id) {
    auto it = g_monRes.find(id);
    if (it != g_monRes.end()) return it->second.ok ? &it->second : nullptr;
    MonRes& r = g_monRes[id];
    static std::unordered_map<uint32_t, std::string> mobList;
    if (mobList.empty()) ParseIdList(g_pvf.Text("monster/monster.lst"), mobList);
    auto mit = mobList.find((uint32_t)id);
    if (mit == mobList.end()) return nullptr;
    std::string mobPath = "monster/" + mit->second;
    std::string text = g_pvf.Text(mobPath);
    if (text.empty()) return nullptr;
    auto aniOf = [&](const char* key) -> std::string {
        size_t p = text.find(key);
        if (p == std::string::npos) return std::string();
        std::string rel = FirstBacktickAfter(text, key, p);
        if (rel.empty()) return std::string();
        return DirName(mobPath) + LowerStr(rel);
    };
    std::string stayAni = aniOf("[waiting motion]");
    std::string moveAni = aniOf("[move motion]");
    if (!stayAni.empty()) r.stay.Load(g_pvf, g_assets, stayAni, nullptr);
    if (!moveAni.empty()) r.move.Load(g_pvf, g_assets, moveAni, nullptr);
    {   // [attack motion] 是一个块，取第一条
        size_t ap = text.find("[attack motion]");
        if (ap != std::string::npos) {
            std::string rel = FirstBacktickAfter(text, "[attack motion]", ap);
            if (!rel.empty()) r.attack.Load(g_pvf, g_assets, DirName(mobPath) + LowerStr(rel), nullptr);
        }
    }
    size_t adp = text.find("[attack delay]");
    if (adp != std::string::npos) r.attackDelayMs = atoi(text.c_str() + adp + 14);
    if (r.attackDelayMs <= 200) r.attackDelayMs = 1500;
    size_t sp = text.find("[sight]");
    if (sp != std::string::npos) r.sight = (float)atof(text.c_str() + sp + 7);
    size_t mp = text.find("[move speed]");
    if (mp != std::string::npos) r.speed = (float)atof(text.c_str() + mp + 12);
    if (r.speed <= 0.0f) r.speed = 120.0f;
    r.ok = r.stay.ani.ok;
    LogLine("monster: id=%d stay=%d move=%d sight=%.0f speed=%.0f", id, r.stay.ani.ok ? 1 : 0,
            r.move.ani.ok ? 1 : 0, r.sight, r.speed);
    return r.ok ? &r : nullptr;
}
struct MonState { float x = 0, y = 0; bool moving = false; bool dead = false; };
// 地上的掉落（noti38 给 itemNo/itemId，位置取死亡怪脚下）
struct GroundItem { float x = 0, y = 0; uint16_t itemNo = 0; uint32_t itemId = 0; uint32_t count = 1; };
static std::vector<GroundItem> g_ground;
static std::vector<MonState> g_monStates;
static void ResetMonsterState() {
    g_monStates.clear();
    for (const auto& m : g_world.Monsters()) g_monStates.push_back({m.x, m.y, false, false});
}
static void UpdateMonsters(float dt, DWORD nowTick) {
    const auto& list = g_world.Monsters();
    if (g_monStates.size() != list.size()) ResetMonsterState();
    for (size_t i = 0; i < list.size() && i < g_monStates.size(); ++i) {
        if (g_monStates[i].dead) continue;
        MonRes* r = MonsterRes(list[i].id);
        if (!r) continue;
        float dx = g_px - g_monStates[i].x;
        float dy = g_py - g_monStates[i].y;
        float d = sqrtf(dx * dx + dy * dy);
        if (d > 1.0f && d < r->sight && d > 48.0f) {
            float step = r->speed * dt;
            if (step > d - 48.0f) step = d - 48.0f;
            g_monStates[i].x += dx / d * step;
            g_monStates[i].y += dy / d * step;
            g_monStates[i].moving = true;
        } else {
            g_monStates[i].moving = false;
        }
        (void)nowTick;
    }
}

// ---- 商店（NPC 脚本 [role] 的 [item shop] 号 -> itemshop.lst -> .shp 的 [sell item] 列表）----
struct ShopItem { uint32_t id = 0; };
static int g_shopNo = 0;
static std::vector<ShopItem> g_shopItems;
static bool g_shopOpen = false;
static std::string g_shopTitle;

static std::string NpcScriptPath(int npcIdx) {
    static std::unordered_map<uint32_t, std::string> npcList;
    if (npcList.empty()) ParseIdList(g_pvf.Text("npc/npc.lst"), npcList);
    auto it = npcList.find((uint32_t)npcIdx);
    return it == npcList.end() ? std::string() : "npc/" + it->second;
}

// 打开商店：npcIdx -> .npc 的 [role] [item shop] 号 -> itemshop.lst -> .shp 的 [sell item]
static bool OpenShopForNpc(int npcIdx) {
    std::string npcPath = NpcScriptPath(npcIdx);
    if (npcPath.empty()) return false;
    std::string npcText = g_pvf.Text(npcPath);
    // 行形如：`[item shop]` 9  —— 数字在**同一行最后一个反引号之后**
    size_t ip = npcText.find("[item shop]");
    if (ip == std::string::npos) {
        LogLine("shop: %s 没有 [item shop]", npcPath.c_str());
        return false;
    }
    size_t le = npcText.find('\n', ip);
    if (le == std::string::npos) le = npcText.size();
    std::string line = npcText.substr(ip, le - ip);
    size_t lb = line.rfind('`');
    if (lb == std::string::npos) {
        LogLine("shop: %s 的 [item shop] 行没有反引号", npcPath.c_str());
        return false;
    }
    int shopNo = atoi(line.c_str() + lb + 1);
    if (shopNo <= 0) {
        LogLine("shop: %s 的店号解析失败 [%s]", npcPath.c_str(), line.c_str());
        return false;
    }
    static std::unordered_map<uint32_t, std::string> shopList;
    if (shopList.empty()) ParseIdList(g_pvf.Text("itemshop/itemshop.lst"), shopList);
    auto sit = shopList.find((uint32_t)shopNo);
    if (sit == shopList.end()) {
        LogLine("shop: 店号 %d 不在 itemshop.lst", shopNo);
        return false;
    }
    std::string shp = g_pvf.Text("itemshop/" + sit->second);
    if (shp.empty()) return false;
    size_t sp = shp.find("[sell item]");
    if (sp == std::string::npos) {
        LogLine("shop: %s 没有 [sell item]", sit->second.c_str());
        return false;
    }
    size_t se = shp.find("[/sell item]", sp);
    if (se == std::string::npos) se = shp.size();
    std::string block = shp.substr(sp, se - sp);
    g_shopItems.clear();
    size_t p = 0;
    while (p < block.size()) {
        size_t e = block.find('\n', p);
        if (e == std::string::npos) e = block.size();
        std::string line = block.substr(p, e - p);
        p = e + 1;
        size_t i2 = 0;
        while (i2 < line.size() && (line[i2] == ' ' || line[i2] == '\t')) ++i2;
        if (i2 >= line.size() || !isdigit((unsigned char)line[i2])) continue;
        int id = atoi(line.c_str() + i2);
        if (id > 0) g_shopItems.push_back({(uint32_t)id});
    }
    g_shopNo = shopNo;
    g_shopOpen = true;
    LogLine("shop: npc=%d shopNo=%d items=%zu (%s)", npcIdx, shopNo, g_shopItems.size(), sit->second.c_str());
    return !g_shopItems.empty();
}

static void DrawShopPanel() {
    if (!g_shopOpen) return;
    float x0 = 300.0f, y0 = 120.0f, cell = 44.0f, step = cell + 6.0f;
    size_t cols = 6, rows = (g_shopItems.size() + cols - 1) / cols;
    if (rows > 6) rows = 6;
    float w = (float)cols * step + 16.0f, h = (float)rows * step + 44.0f;
    g_ui.DrawNine(x0 - 8.0f, y0 - 8.0f, w, h, 0xF0181820);
    char hdr[96];
    snprintf(hdr, sizeof(hdr), "商店 #%d  (%zu 件)", g_shopNo, g_shopItems.size());
    g_text.DrawText(x0, y0, hdr, D3DCOLOR_ARGB(255, 255, 236, 180));
    for (size_t i = 0; i < g_shopItems.size() && i < cols * rows; ++i) {
        float cx = x0 + (float)(i % cols) * step;
        float cy = y0 + 26.0f + (float)(i / cols) * step;
        FillRect(cx, cy, cell, cell, 0xC0202028);
        IconEntry& e = g_icons[g_shopItems[i].id];
        if (LoadItemIcon(g_shopItems[i].id, e) && e.frame >= 0 && (size_t)e.frame < e.img.Count()) {
            const ImgFrame& f = e.img.Frame((size_t)e.frame);
            if (!f.rgba.empty()) {
                IDirect3DTexture9* tex =
                    g_render.Texture(((uint64_t)(uint32_t)e.assetId << 32) | (uint32_t)e.frame, f);
                if (tex) {
                    SpriteRect d; d.x = cx; d.y = cy; d.w = cell; d.h = cell;
                    g_render.Draw(tex, d);
                }
            }
        }
    }
    // 悬停：名字 + 价格；点击：买 1 个
    RECT rc = {0, 0, W, H};
    GetClientRect(g_hwnd, &rc);
    float k = (rc.right > rc.left) ? (float)W / (float)(rc.right - rc.left) : 1.0f;
    float mx = g_mx * k, my = g_my * k;
    for (size_t i = 0; i < g_shopItems.size() && i < cols * rows; ++i) {
        float cx = x0 + (float)(i % cols) * step;
        float cy = y0 + 26.0f + (float)(i / cols) * step;
        if (mx < cx || mx >= cx + cell || my < cy || my >= cy + cell) continue;
        ItemInfo& inf = GetItemInfo(g_shopItems[i].id);
        char line[160];
        snprintf(line, sizeof(line), "%s   %d G", inf.name.empty() ? "?" : inf.name.c_str(), inf.price);
        float tw = g_text.MeasureText(line);
        FillRect(mx + 10.0f, my + 10.0f, tw + 22.0f, 32.0f, 0xF00C0C14);
        g_text.DrawText(mx + 20.0f, my + 18.0f, line, D3DCOLOR_ARGB(255, 255, 236, 180));
        break;
    }
}

// ---- 技能图标（skill/skilllist.lst -> job 列表 -> .skl 的 [icon] 第一项）----
static std::map<uint8_t, IconEntry> g_skillIcons;
static bool LoadSkillIcon(uint8_t id, IconEntry& out) {
    if (out.ok || out.assetId == -2) return out.ok;
    static std::unordered_map<uint32_t, std::string> jobList;
    if (jobList.empty()) ParseIdList(g_pvf.Text("skill/swordmanskill.lst"), jobList);
    auto it = jobList.find((uint32_t)id);
    if (it == jobList.end()) { out.assetId = -2; return false; }
    std::string text = g_pvf.Text("skill/" + it->second);
    size_t p = text.find("[icon]");
    if (p == std::string::npos) { out.assetId = -2; return false; }
    std::string img = FirstBacktickAfter(text, "[icon]", p);
    if (img.empty()) { out.assetId = -2; return false; }
    size_t a = text.find('`', p);
    size_t b = (a == std::string::npos) ? std::string::npos : text.find('`', a + 1);
    int frame = 0;
    if (b != std::string::npos) frame = atoi(text.c_str() + b + 1);
    int aid = FindImgAnywhere(img);
    if (aid < 0) { out.assetId = -2; return false; }
    std::vector<uint8_t> bytes;
    if (!g_assets.Read(aid, bytes) || !out.img.Load(bytes.data(), bytes.size())) {
        out.assetId = -2;
        return false;
    }
    out.assetId = aid;
    out.frame = (frame >= 0 && (size_t)frame < out.img.Count()) ? frame : 0;
    out.ok = true;
    return true;
}

// 技能名/说明：.skl 的 [name]/[explain] 是字符串表引用 <12::key>，表是 skill/skill.chn.str
static std::string SkillText(uint8_t id, const char* tag) {
    static std::unordered_map<uint32_t, std::string> jobList;
    static std::unordered_map<std::string, std::string> cache;
    std::string ck = std::string(tag) + std::to_string((int)id);
    auto cit = cache.find(ck);
    if (cit != cache.end()) return cit->second;
    if (jobList.empty()) ParseIdList(g_pvf.Text("skill/swordmanskill.lst"), jobList);
    std::string out;
    auto it = jobList.find((uint32_t)id);
    if (it != jobList.end()) {
        std::string text = g_pvf.Text("skill/" + it->second);
        size_t p = text.find(tag);
        if (p != std::string::npos) {
            size_t c1 = text.find("::", p);
            size_t c2 = (c1 == std::string::npos) ? std::string::npos : text.find('>', c1);
            if (c1 != std::string::npos && c2 != std::string::npos) {
                std::string key = text.substr(c1 + 2, c2 - c1 - 2);
                while (!key.empty() && (key.back() == ' ' || key.back() == '\t')) key.pop_back();
                static std::string table;
                if (table.empty()) table = g_pvf.Text("skill/skill.chn.str");
                out = GbkToUtf8(LookupStr(table, key));
            }
        }
    }
    cache[ck] = out;
    return out;
}

// 技能消耗/冷却：.skl 的 [consume MP] 17 140 / [cool time] 6000 6000（毫秒）
static void SkillCost(uint8_t id, int& mp, int& cdMs) {
    static std::unordered_map<uint32_t, std::pair<int, int>> cache;
    auto it = cache.find(id);
    if (it != cache.end()) { mp = it->second.first; cdMs = it->second.second; return; }
    mp = 0; cdMs = 0;
    static std::unordered_map<uint32_t, std::string> jobList;
    if (jobList.empty()) ParseIdList(g_pvf.Text("skill/swordmanskill.lst"), jobList);
    auto jt = jobList.find((uint32_t)id);
    if (jt != jobList.end()) {
        std::string text = g_pvf.Text("skill/" + jt->second);
        size_t p = text.find("[consume MP]");
        if (p != std::string::npos) mp = atoi(text.c_str() + p + 12);
        size_t c = text.find("[cool time]");
        if (c != std::string::npos) cdMs = atoi(text.c_str() + c + 11);
    }
    cache[id] = {mp, cdMs};
}

// 按码点数硬折行（中文没有空格，只能按宽度断）
static std::vector<std::string> WrapText(const std::string& s, size_t perLine) {
    std::vector<std::string> lines;
    auto cps = Utf8ToCodepoints(s);
    std::string cur;
    size_t n = 0;
    for (uint32_t cp : cps) {
        if (cp == '\n') {
            lines.push_back(cur);
            cur.clear();
            n = 0;
            continue;
        }
        char buf[8] = {0};
        int len = 0;
        if (cp < 0x80) { buf[0] = (char)cp; len = 1; }
        else if (cp < 0x800) { buf[0] = (char)(0xC0 | (cp >> 6)); buf[1] = (char)(0x80 | (cp & 0x3F)); len = 2; }
        else if (cp < 0x10000) {
            buf[0] = (char)(0xE0 | (cp >> 12));
            buf[1] = (char)(0x80 | ((cp >> 6) & 0x3F));
            buf[2] = (char)(0x80 | (cp & 0x3F));
            len = 3;
        } else {
            buf[0] = (char)(0xF0 | (cp >> 18));
            buf[1] = (char)(0x80 | ((cp >> 12) & 0x3F));
            buf[2] = (char)(0x80 | ((cp >> 6) & 0x3F));
            buf[3] = (char)(0x80 | (cp & 0x3F));
            len = 4;
        }
        cur.append(buf, (size_t)len);
        if (++n >= perLine) {
            lines.push_back(cur);
            cur.clear();
            n = 0;
        }
    }
    if (!cur.empty()) lines.push_back(cur);
    return lines;
}

static DWORD g_skillReady[8] = {0, 0, 0, 0, 0, 0, 0, 0};


static void DrawSkillBar() {
    if (g_skills.empty()) return;
    const float cell = 40.0f, step = cell + 4.0f;
    size_t n = g_skills.size() > 8 ? 8 : g_skills.size();
    float x0 = W * 0.5f - (float)n * step * 0.5f;
    float y0 = 648.0f;
    for (size_t i = 0; i < n; ++i) {
        float cx = x0 + (float)i * step;
        FillRect(cx, y0, cell, cell, 0xC0202028);
        IconEntry& e = g_skillIcons[g_skills[i].id];
        if (LoadSkillIcon(g_skills[i].id, e) && e.frame >= 0 && (size_t)e.frame < e.img.Count()) {
            const ImgFrame& f = e.img.Frame((size_t)e.frame);
            if (!f.rgba.empty()) {
                IDirect3DTexture9* tex =
                    g_render.Texture(((uint64_t)(uint32_t)e.assetId << 32) | (uint32_t)e.frame, f);
                if (tex) {
                    SpriteRect d; d.x = cx; d.y = y0; d.w = cell; d.h = cell;
                    g_render.Draw(tex, d);
                }
            }
        }
        char lv[8];
        snprintf(lv, sizeof(lv), "%u", (unsigned)g_skills[i].level);
        g_text.DrawText(cx + 26.0f, y0 + 26.0f, lv, D3DCOLOR_ARGB(255, 255, 240, 180));
        // 冷却中：压暗 + 剩余秒数
        DWORD nowMs = GetTickCount();
        if (g_skillReady[i] > nowMs) {
            FillRect(cx, y0, cell, cell, 0xB0000000);
            char left[16];
            snprintf(left, sizeof(left), "%.1f", (float)(g_skillReady[i] - nowMs) / 1000.0f);
            float w = g_text.MeasureText(left);
            g_text.DrawText(cx + (cell - w) * 0.5f, y0 + 14.0f, left, D3DCOLOR_ARGB(255, 255, 230, 150));
        }
    }
    char sp[48];
    snprintf(sp, sizeof(sp), "SP %u", (unsigned)g_skillPoints);
    g_text.DrawText(x0, y0 - 22.0f, sp, D3DCOLOR_ARGB(255, 200, 214, 230));

    // 悬停：技能名 + 说明
    RECT rc = {0, 0, W, H};
    GetClientRect(g_hwnd, &rc);
    float k = (rc.right > rc.left) ? (float)W / (float)(rc.right - rc.left) : 1.0f;
    float mx = g_mx * k, my = g_my * k;
    for (size_t i = 0; i < n; ++i) {
        float cx = x0 + (float)i * step;
        if (mx < cx || mx >= cx + cell || my < y0 || my >= y0 + cell) continue;
        int mpC = 0, cdC = 0;
        SkillCost(g_skills[i].id, mpC, cdC);
        std::string nm = SkillText(g_skills[i].id, "[name]");
        std::string ex = SkillText(g_skills[i].id, "[explain]");
        if (nm.empty()) nm = "skill " + std::to_string((unsigned)g_skills[i].id);
        char lv[32];
        snprintf(lv, sizeof(lv), "  Lv%u", (unsigned)g_skills[i].level);
        std::vector<std::string> lines;
        lines.push_back(nm + lv);
        {
            char cd2[64];
            snprintf(cd2, sizeof(cd2), "MP %d   冷却 %.1fs", mpC, (float)cdC / 1000.0f);
            lines.push_back(cd2);
        }
        for (const auto& w : WrapText(ex, 20)) lines.push_back(w);
        float maxw = 0.0f;
        for (const auto& l : lines) maxw = std::max(maxw, g_text.MeasureText(l));
        float bw = maxw + 24.0f, bh = 10.0f + (float)lines.size() * 24.0f;
        float bx = mx + 10.0f, by = my - bh - 8.0f;
        if (by < 4.0f) by = my + 10.0f;
        FillRect(bx, by, bw, bh, 0xF00C0C14);
        FillRect(bx, by, bw, 1.0f, 0xFF6A6A80);
        FillRect(bx, by + bh - 1.0f, bw, 1.0f, 0xFF6A6A80);
        for (size_t j = 0; j < lines.size(); ++j)
            g_text.DrawText(bx + 12.0f, by + 6.0f + (float)j * 24.0f, lines[j],
                            j == 0 ? D3DCOLOR_ARGB(255, 255, 236, 180)
                                   : D3DCOLOR_ARGB(255, 190, 205, 220));
        break;
    }
}

// ---- 任务名（quest/quest.lst -> .qst 的 [name] <11::name_XXXX> -> quest/*.chn.str）----
static std::string QuestName(uint16_t id) {
    static std::unordered_map<uint16_t, std::string> cache;
    auto it = cache.find(id);
    if (it != cache.end()) return it->second;
    std::string out;
    static std::unordered_map<uint32_t, std::string> qlst;
    static std::string qstr;
    if (qlst.empty()) ParseIdList(g_pvf.Text("quest/quest.lst"), qlst);
    if (qstr.empty()) qstr = g_pvf.Text("quest/quest.chn.str");
    auto lit = qlst.find(id);
    if (lit != qlst.end()) {
        std::string qst = g_pvf.Text("quest/" + lit->second);
        size_t p = qst.find("[name]");
        if (p != std::string::npos) {
            size_t c1 = qst.find("::", p);
            size_t c2 = (c1 == std::string::npos) ? std::string::npos : qst.find('>', c1);
            if (c1 != std::string::npos && c2 != std::string::npos) {
                std::string key = qst.substr(c1 + 2, c2 - c1 - 2);
                while (!key.empty() && (key.back() == ' ' || key.back() == '\t')) key.pop_back();
                out = GbkToUtf8(LookupStr(qstr, key));
            }
        }
    }
    cache[id] = out;
    return out;
}

// 副本地图 id -> 路径（map/map.lst：id 反引号相对路径，相对 map/）
static std::string DungeonMapPath(uint16_t id) {
    static std::string lst;
    if (lst.empty()) lst = g_pvf.Text("map/map.lst");
    if (lst.empty()) return std::string();
    char key[16];
    snprintf(key, sizeof(key), "%u", (unsigned)id);
    size_t p = 0;
    while (p < lst.size()) {
        size_t e = lst.find('\n', p);
        if (e == std::string::npos) e = lst.size();
        std::string line = lst.substr(p, e - p);
        p = e + 1;
        size_t i = 0;
        while (i < line.size() && (line[i] == ' ' || line[i] == '\t')) ++i;
        if (line.compare(i, strlen(key), key) != 0) continue;
        size_t q = line.find('`', i);
        if (q == std::string::npos) continue;
        size_t q2 = line.find('`', q + 1);
        if (q2 == std::string::npos) continue;
        return "map/" + LowerStr(line.substr(q + 1, q2 - q - 1));
    }
    return std::string();
}

// 进副本：按 op29 的地图号加载地图，落点取 [dungeon start area] 中心
static void TryLoadDungeonMap() {
    static unsigned loadedVersion = 0;
    static bool loadedOnce = false;
    if ((g_roomMode != 1 && g_roomMode != 2) || g_roomMapIndex == 0) return;
    // 换房：noti29 会带来新的 roomVersion + 新的地图号，需要重载
    bool needLoad = !loadedOnce || loadedVersion != g_roomVersion;
    if (!needLoad) return;
    bool again = loadedOnce;
    loadedOnce = true;
    loadedVersion = g_roomVersion;
    g_monStates.clear();
    g_ground.clear();
    std::string path = DungeonMapPath(g_roomMapIndex);
    if (path.empty()) {
        LogLine("dungeon: map id %u not found in map.lst", (unsigned)g_roomMapIndex);
        return;
    }
    if (!g_world.Load(g_pvf, g_assets, path, &NetLog)) {
        LogLine("dungeon: load failed %s", path.c_str());
        return;
    }
    std::string text = g_pvf.Text(path);
    size_t p = text.find("[dungeon start area]");
    if (p != std::string::npos) {
        int x = 0, y = 0, w = 0, h = 0;
        if (sscanf(text.c_str() + p + strlen("[dungeon start area]"), "%d %d %d %d", &x, &y, &w, &h) >= 2) {
            g_px = (float)(x + w / 2);
            g_py = (float)(y + h / 2);
        }
    }
    g_netStatus = "net: in dungeon";
    g_inDungeon = true;
    LogLine("dungeon: loaded %s start=%.0f,%.0f monsters=%zu%s", path.c_str(), g_px, g_py,
            g_roomMonsters.size(), again ? " (换房重载)" : "");
    // 换房后要回 FINISH_LOADING（本客户端实际发 op297，明文固定 16B），否则服务端卡在载入屏障
    if (again) NetSendFinishLoading();
}

static void DrawNpcLabels() {
    for (const auto& npc : g_world.Npcs()) {
        if (npc.name.empty()) continue;
        float sx = npc.x - g_camX, sy = npc.y - g_camY - 118.0f;
        if (sx < -100 || sx > W + 100) continue;
        float tw = g_text.MeasureText(npc.name);
        g_text.DrawText(sx - tw * 0.5f, sy, npc.name, D3DCOLOR_ARGB(255, 255, 235, 160));
    }
}

static void DrawMinimap() {
    const auto& rects = g_world.VirtualMovable().empty() ? g_world.Movable() : g_world.VirtualMovable();
    const auto& gates = g_world.Pathgates();
    if (rects.empty() && gates.empty()) return;
    const float viewW = 900.0f, viewH = 600.0f;
    float mw = 170.0f, mh = 120.0f;
    float sc = std::min(mw / viewW, mh / viewH);
    float minX = g_px - viewW * 0.5f, minY = g_py - viewH * 0.5f;
    float ox = W - mw - 20.0f, oy = 20.0f;
    FillRect(ox - 4, oy - 4, mw + 8, mh + 8, 0xE60C0C14);
    for (const auto& r : rects)
        FillRect(ox + (r[0] - minX) * sc, oy + (r[1] - minY) * sc, r[2] * sc, r[3] * sc, 0x80304058);
    // 副本房间：没有 movable 区域时，用 [pathgate pos] 的外接框当作房间形状
    if (rects.empty() && !gates.empty()) {
        float gx0 = gates[0].first, gy0 = gates[0].second, gx1 = gx0, gy1 = gy0;
        for (const auto& g : gates) {
            gx0 = std::min(gx0, g.first); gx1 = std::max(gx1, g.first);
            gy0 = std::min(gy0, g.second); gy1 = std::max(gy1, g.second);
        }
        FillRect(ox + (gx0 - minX) * sc, oy + (gy0 - minY) * sc,
                 (gx1 - gx0) * sc, (gy1 - gy0) * sc, 0x80304058);
    }
    // 出入口
    for (const auto& g : gates)
        FillRect(ox + (g.first - minX) * sc - 2.0f, oy + (g.second - minY) * sc - 2.0f, 5, 5, 0xFF6FE0C0);
    FillRect(ox + (g_px - minX) * sc - 2, oy + (g_py - minY) * sc - 2, 5, 5, 0xFFFFE066);
    for (const auto& u : g_townUsers) {
        if (u.id == g_ownChar.actorId) continue;
        FillRect(ox + (u.x - minX) * sc - 2, oy + (u.y - minY) * sc - 2, 4, 4, 0xFF6FA8FF);
    }
    g_text.DrawText(ox, oy + mh + 4.0f, "\xe5\xb0\x8f\xe5\x9c\xb0\xe5\x9b\xbe",
                    D3DCOLOR_ARGB(255, 190, 200, 210));
}
static void DrawMinimapUnused() {
    const auto& rects = g_world.VirtualMovable().empty() ? g_world.Movable() : g_world.VirtualMovable();
    if (rects.empty()) return;
    const float viewW = 900.0f, viewH = 600.0f;
    float mw = 170.0f, mh = 120.0f;
    float sc = std::min(mw / viewW, mh / viewH);
    float minX = g_px - viewW * 0.5f, minY = g_py - viewH * 0.5f;
    float ox = W - mw - 20.0f, oy = 20.0f;
    FillRect(ox - 4, oy - 4, mw + 8, mh + 8, 0xE60C0C14);
    for (const auto& r : rects)
        FillRect(ox + (r[0] - minX) * sc, oy + (r[1] - minY) * sc, r[2] * sc, r[3] * sc, 0x80304058);
    FillRect(ox + (g_px - minX) * sc - 2, oy + (g_py - minY) * sc - 2, 5, 5, 0xFFFFE066);
    for (const auto& u : g_townUsers) {
        if (u.id == g_ownChar.actorId) continue;
        FillRect(ox + (u.x - minX) * sc - 2, oy + (u.y - minY) * sc - 2, 4, 4, 0xFF6FA8FF);
    }
    g_text.DrawText(ox, oy + mh + 4.0f, "\xe5\xb0\x8f\xe5\x9c\xb0\xe5\x9b\xbe",
                    D3DCOLOR_ARGB(255, 190, 200, 210));
}

static void DrawQuestPanel() {
    if (g_questIds.empty()) return;
    float x0 = 640.0f, y0 = 420.0f;
    float w = 360.0f, h = 40.0f + (float)g_questIds.size() * 24.0f;
    if (h > 330.0f) h = 330.0f;
    FillRect(x0, y0, w, h, 0xF00C0C14);
    FillRect(x0, y0, w, 1.0f, 0xFF6A6A80);
    FillRect(x0, y0 + h - 1.0f, w, 1.0f, 0xFF6A6A80);
    char hdr[64];
    snprintf(hdr, sizeof(hdr), "可接任务 %zu (Lv%u)", g_questIds.size(), (unsigned)g_questLevel);
    g_text.DrawText(x0 + 12.0f, y0 + 10.0f, hdr, D3DCOLOR_ARGB(255, 255, 236, 180));
    size_t maxRows = (size_t)((h - 40.0f) / 24.0f);
    for (size_t i = 0; i < g_questIds.size() && i < maxRows; ++i) {
        std::string nm = QuestName(g_questIds[i]);
        char row[160];
        if (nm.empty()) snprintf(row, sizeof(row), "%u", (unsigned)g_questIds[i]);
        else snprintf(row, sizeof(row), "%u  %s", (unsigned)g_questIds[i], nm.c_str());
        g_text.DrawText(x0 + 12.0f, y0 + 34.0f + (float)i * 24.0f, row,
                        D3DCOLOR_ARGB(255, 200, 214, 230));
    }
}

static void DrawStatsPanel() {
    LoadBaseStats();
    int epa = 0, ema = 0, epd = 0, emd = 0;
    for (const auto& eq : g_ownChar.equips) {
        ItemInfo& ii = GetItemInfo(eq.itemId);
        epa += ii.pa; ema += ii.ma; epd += ii.pd; emd += ii.md;
    }
    auto baseOf = [&](const char* k) {
        auto it = g_baseStats.find(k);
        return it == g_baseStats.end() ? 0.0f : it->second;
    };
    char rows[6][96];
    snprintf(rows[0], sizeof(rows[0]), "\xe8\xa7\x92\xe8\x89\xb2\xe5\xb1\x9e\xe6\x80\xa7\xef\xbc\x88\xe5\x89\x91\xe5\xa3\xab\xef\xbc\x89");
    snprintf(rows[1], sizeof(rows[1]), "HP %.0f    MP %.0f", baseOf("HP MAX"), baseOf("MP MAX"));
    snprintf(rows[2], sizeof(rows[2]), "\xe7\x89\xa9\xe7\x90\x86\xe6\x94\xbb\xe5\x87\xbb %.0f + %d = %.0f",
             baseOf("physical attack"), epa, baseOf("physical attack") + epa);
    snprintf(rows[3], sizeof(rows[3]), "\xe9\xad\x94\xe6\xb3\x95\xe6\x94\xbb\xe5\x87\xbb %.0f + %d = %.0f",
             baseOf("magical attack"), ema, baseOf("magical attack") + ema);
    snprintf(rows[4], sizeof(rows[4]), "\xe7\x89\xa9\xe7\x90\x86\xe9\x98\xb2\xe5\xbe\xa1 %.0f + %d = %.0f",
             baseOf("physical defense"), epd, baseOf("physical defense") + epd);
    snprintf(rows[5], sizeof(rows[5]), "\xe7\xa7\xbb\xe5\x8a\xa8\xe9\x80\x9f\xe5\xba\xa6 %.0f", baseOf("move speed"));
    float pw = 0.0f;
    for (int i = 0; i < 6; ++i) pw = std::max(pw, g_text.MeasureText(rows[i]));
    float px0 = 640.0f, py0 = 60.0f;
    FillRect(px0, py0, pw + 26.0f, 12.0f + 6 * 26.0f, 0xE60C0C14);
    FillRect(px0, py0, pw + 26.0f, 1.0f, 0xFF6A6A80);
    FillRect(px0, py0 + 12.0f + 6 * 26.0f - 1.0f, pw + 26.0f, 1.0f, 0xFF6A6A80);
    for (int i = 0; i < 6; ++i)
        g_text.DrawText(px0 + 13.0f, py0 + 8.0f + i * 26.0f, rows[i],
                        i == 0 ? D3DCOLOR_ARGB(255, 255, 236, 180) : D3DCOLOR_ARGB(255, 200, 210, 220));
}

static void DrawItemPanel() {
    auto drawIcon = [&](uint32_t id, float x, float y, float cell) {
        IconEntry& e = g_icons[id];
        if (!LoadItemIcon(id, e)) return;
        if (e.frame < 0 || (size_t)e.frame >= e.img.Count()) return;
        const ImgFrame& f = e.img.Frame((size_t)e.frame);
        if (f.rgba.empty()) return;
        IDirect3DTexture9* tex = g_render.Texture(((uint64_t)(uint32_t)e.assetId << 32) | (uint32_t)e.frame, f);
        if (!tex) return;
        SpriteRect d; d.x = x; d.y = y; d.w = cell; d.h = cell;
        g_render.Draw(tex, d);
    };
    const float cell = 40.0f;
    const float step = cell + 4.0f;
    const float bagX = 30.0f, bagY = 466.0f;
    const float eqX = 320.0f, eqY = 466.0f;
    const float avX = eqX + 3 * step + 16.0f, avY = eqY;
    g_ui.DrawNine(22.0f, 438.0f, 6 * step + 12.0f, 4 * step + 26.0f, 0xE0181820);
    g_ui.DrawNine(eqX - 10.0f, 438.0f, 3 * step + 16.0f, 3 * step + 26.0f, 0xE0181820);
    g_ui.DrawNine(avX - 10.0f, 438.0f, 3 * step + 16.0f, 3 * step + 26.0f, 0xE0181820);
    for (int i = 0; i < 24; ++i)
        FillRect(bagX + (i % 6) * step, bagY + (i / 6) * step, cell, cell, 0xC0202028);
    for (int i = 0; i < 9; ++i) {
        FillRect(eqX + (i % 3) * step, eqY + (i / 3) * step, cell, cell, 0xC0202028);
        FillRect(avX + (i % 3) * step, avY + (i / 3) * step, cell, cell, 0xC0202028);
    }
    for (size_t i = 0; i < g_bagItems.size() && i < 24; ++i) {
        float cx = bagX + (float)(i % 6) * step, cy = bagY + (float)(i / 6) * step;
        drawIcon(g_bagItems[i].itemId, cx, cy, cell);
        if (g_bagItems[i].count > 1) {
            char cnt[16];
            snprintf(cnt, sizeof(cnt), "%u", (unsigned)g_bagItems[i].count);
            g_text.DrawText(cx + 22.0f, cy + 24.0f, cnt, D3DCOLOR_ARGB(255, 255, 240, 180));
        }
    }
    // 装备格：按 noti2 的槽位号（9..18）排序摆放，格子下面标出 .equ 的 [equipment type] 标签
    //   实测：9=weapon 11=coat 12=shoulder 13=pants 14=shoes 15=waist 16=amulet 17=wrist 18=ring
    {
        std::vector<const OwnChar::Equip*> eqs;
        for (const auto& e : g_ownChar.equips) eqs.push_back(&e);
        for (size_t i = 1; i < eqs.size(); ++i)   // 按槽位号插入排序（不用 lambda，省 <algorithm>）
            for (size_t j = i; j > 0 && eqs[j - 1]->slot > eqs[j]->slot; --j)
                std::swap(eqs[j - 1], eqs[j]);
        for (size_t i = 0; i < eqs.size() && i < 9; ++i) {
            float cx = eqX + (float)(i % 3) * step, cy = eqY + (float)(i / 3) * step;
            drawIcon(eqs[i]->itemId, cx, cy, cell);
            // 类型标签只在悬停时显示（格子只有 40px，常驻会互相压字）
        }
    }
    // 悬停详情
    RECT rc = {0, 0, W, H};
    GetClientRect(g_hwnd, &rc);
    float k = (rc.right > rc.left) ? (float)W / (float)(rc.right - rc.left) : 1.0f;
    float mx = g_mx * k, my = g_my * k;
    uint32_t hid = 0;
    unsigned hcount = 0;
    for (size_t i = 0; i < g_bagItems.size() && i < 24 && !hid; ++i) {
        float cx = bagX + (float)(i % 6) * step, cy = bagY + (float)(i / 6) * step;
        if (mx >= cx && mx < cx + cell && my >= cy && my < cy + cell) {
            hid = g_bagItems[i].itemId;
            hcount = g_bagItems[i].count;
        }
    }
    // 装备格悬停：同样按槽位号排序后的位置（和绘制一致），并把槽位号带进提示
    unsigned hoverSlot = 0;
    {
        std::vector<const OwnChar::Equip*> eqs;
        for (const auto& e : g_ownChar.equips) eqs.push_back(&e);
        for (size_t i = 1; i < eqs.size(); ++i)
            for (size_t j = i; j > 0 && eqs[j - 1]->slot > eqs[j]->slot; --j)
                std::swap(eqs[j - 1], eqs[j]);
        for (size_t i = 0; i < eqs.size() && i < 9 && !hid; ++i) {
            float cx = eqX + (float)(i % 3) * step, cy = eqY + (float)(i / 3) * step;
            if (mx >= cx && mx < cx + cell && my >= cy && my < cy + cell) {
                hid = eqs[i]->itemId;
                hoverSlot = eqs[i]->slot;
            }
        }
    }
    if (hid && g_text.PixelSize() > 0) {
        ItemInfo& inf = GetItemInfo(hid);
        std::string nm = inf.name.empty() ? std::string("(no name)") : inf.name;
        D3DCOLOR nameColor = 0xFFFFFFFF;
        switch (inf.rarity) {
            case 1: nameColor = D3DCOLOR_ARGB(255, 120, 170, 255); break;
            case 2: nameColor = D3DCOLOR_ARGB(255, 190, 130, 255); break;
            case 3: nameColor = D3DCOLOR_ARGB(255, 255, 190, 80); break;
            case 4: nameColor = D3DCOLOR_ARGB(255, 255, 120, 120); break;
            default: break;
        }
        std::vector<std::string> lines;
        std::vector<D3DCOLOR> colors;
        lines.push_back(nm + (hcount > 1 ? "  x" + std::to_string(hcount) : std::string()));
        colors.push_back(nameColor);
        if (!inf.type.empty()) {
            char b[80];
            if (hoverSlot)
                snprintf(b, sizeof(b), "%s  Lv%d  [槽 %u]", inf.type.c_str(), inf.level, hoverSlot);
            else
                snprintf(b, sizeof(b), "%s  Lv%d", inf.type.c_str(), inf.level);
            lines.push_back(b);
            colors.push_back(D3DCOLOR_ARGB(255, 190, 200, 210));
        }
        if (!inf.stats.empty()) {
            size_t p = 0;
            while (p <= inf.stats.size()) {
                size_t e = inf.stats.find('\n', p);
                if (e == std::string::npos) e = inf.stats.size();
                lines.push_back(inf.stats.substr(p, e - p));
                colors.push_back(D3DCOLOR_ARGB(255, 150, 230, 170));
                p = e + 1;
            }
        }
        if (inf.weight > 0 || inf.price > 0) {
            char b[80];
            snprintf(b, sizeof(b), "\xe9\x87\x8d\xe9\x87\x8f %.2fkg   \xe4\xbb\xb7\xe6\xa0\xbc %d",
                     inf.weight / 100.0, inf.price);
            lines.push_back(b);
            colors.push_back(D3DCOLOR_ARGB(255, 170, 170, 170));
        }
        float maxw = 0.0f;
        for (const auto& l : lines) maxw = std::max(maxw, g_text.MeasureText(l));
        float bw = maxw + 26.0f, bh = 12.0f + (float)lines.size() * 26.0f;
        float bx = mx + 10.0f, by = my + 10.0f;
        FillRect(bx, by, bw, bh, 0xF00C0C14);
        FillRect(bx, by, bw, 1.0f, 0xFF6A6A80);
        FillRect(bx, by + bh - 1.0f, bw, 1.0f, 0xFF6A6A80);
        for (size_t i = 0; i < lines.size(); ++i)
            g_text.DrawText(bx + 13.0f, by + 8.0f + (float)i * 26.0f, lines[i], colors[i]);
    }
    char b1[64];
    snprintf(b1, sizeof(b1), "bag %zu", g_bagItems.size());
    g_text.DrawText(30.0f, 414.0f, b1, D3DCOLOR_ARGB(255, 220, 220, 160));
    snprintf(b1, sizeof(b1), "equip %zu", g_ownChar.equips.size());
    g_text.DrawText(320.0f, 414.0f, b1, D3DCOLOR_ARGB(255, 220, 220, 160));
    g_text.DrawText(468.0f, 414.0f, "avatar 0", D3DCOLOR_ARGB(255, 180, 180, 180));
}

static void DrawActorAndWorld(bool moving, DWORD nowTick) {
    // 副本里的怪（.map [monster]）：先画在角色下面；有 [move motion] 就走动
    const auto& mlist = g_world.Monsters();
    for (size_t i = 0; i < mlist.size() && i < g_monStates.size(); ++i) {
        if (g_monStates[i].dead) continue;
        MonRes* r = MonsterRes(mlist[i].id);
        if (!r) continue;
        float dx = g_px - g_monStates[i].x;
        bool flip = dx > 0.0f;                  // 玩家在右边 -> 朝右（贴图按朝左绘制，翻过来）
        float dist = fabsf(dx);
        if (dist < 60.0f && r->attack.ani.ok) {
            // 进入攻击距离：按 [attack delay] 播攻击动作（纯表现，不结算伤害）
            static uint32_t t0 = 0;
            (void)t0;
            uint32_t phase = nowTick % (uint32_t)r->attackDelayMs;
            float dur = 0.0f;
            for (const auto& fr : r->attack.ani.frames) dur += (float)fr.delayMs;
            if (dur <= 0.0f) dur = 400.0f;
            if ((float)phase < dur) {
                r->attack.Draw(g_render, g_camX, g_camY, g_monStates[i].x, g_monStates[i].y, nowTick, flip);
                continue;
            }
        }
        Actor& a = (g_monStates[i].moving && r->move.ani.ok) ? r->move : r->stay;
        a.Draw(g_render, g_camX, g_camY, g_monStates[i].x, g_monStates[i].y, nowTick, flip);
    }
    // 地上的掉落物（图标 + 数量）
    for (const auto& g : g_ground) {
        float gx = g.x - g_camX, gy = g.y - g_camY;
        if (gx < -80 || gx > W + 80) continue;
        IconEntry& e = g_icons[g.itemId];
        if (LoadItemIcon(g.itemId, e) && e.frame >= 0 && (size_t)e.frame < e.img.Count()) {
            const ImgFrame& f = e.img.Frame((size_t)e.frame);
            if (!f.rgba.empty()) {
                IDirect3DTexture9* tex =
                    g_render.Texture(((uint64_t)(uint32_t)e.assetId << 32) | (uint32_t)e.frame, f);
                if (tex) {
                    SpriteRect d; d.x = gx - 16; d.y = gy - 40; d.w = 32; d.h = 32;
                    g_render.Draw(tex, d);
                }
            }
        }
    }
    // 其他用户（noti24）
    for (const auto& u : g_townUsers) {
        if (u.id == g_ownChar.actorId) continue;
        MotionSet& stay = GetMotion("stay");
        if (stay.ok) stay.body.Draw(g_render, g_camX, g_camY, (float)u.x, (float)u.y, nowTick);
    }
    // 动作选择：攻击（一次性）> 移动 > 待机
    if (g_attackIdx > 0) {
        std::string nm = "attack" + std::to_string(g_attackIdx);
        auto it = g_motions.find(nm);
        float dur = 0.0f;
        if (it != g_motions.end())
            for (const auto& fr : it->second.body.ani.frames) dur += (float)fr.delayMs;
        if (dur <= 0.0f) dur = 600.0f;
        if (nowTick - g_motionStart > (DWORD)dur) {
            g_attackIdx = 0;
            g_curMotion = moving ? "move" : "stay";
            g_motionStart = nowTick;
        } else {
            g_curMotion = nm;
        }
    } else {
        std::string want = moving ? "move" : "stay";
        if (want != g_curMotion) {
            g_curMotion = want;
            g_motionStart = nowTick;
        }
    }
    MotionSet& ms = GetMotion(g_curMotion);
    if (ms.ok) {
        for (auto& l : ms.layers)
            if (l.ani.ok && l.imgData.Count())
                l.Draw(g_render, g_camX, g_camY, g_px, g_py, nowTick);
        ms.body.Draw(g_render, g_camX, g_camY, g_px, g_py, nowTick);
    }
}

int WINAPI WinMain(HINSTANCE inst, HINSTANCE, LPSTR, int) {
    char exePath[MAX_PATH] = {0};
    GetModuleFileNameA(inst, exePath, MAX_PATH);
    std::string dir(exePath);
    size_t pos = dir.find_last_of("\\/");
    if (pos != std::string::npos) dir = dir.substr(0, pos + 1);
    g_logPath = dir + "engine.log";
    LogLine("=== engine start ===");

    std::string clientDir, pvfPath, npkPath, fontPath;
    {
        FILE* f = fopen((dir + "engine.ini").c_str(), "rb");
        if (f) {
            char buf[4096];
            size_t n = fread(buf, 1, sizeof(buf) - 1, f);
            buf[n] = 0;
            fclose(f);
            std::string ini(buf);
            auto pick = [&](const char* key) -> std::string {
                size_t p = ini.find(key);
                if (p == std::string::npos) return std::string();
                size_t e = ini.find('\n', p);
                std::string line = p == std::string::npos ? "" : ini.substr(p, e - p);
                size_t eq = line.find('=');
                if (eq == std::string::npos) return std::string();
                std::string v = line.substr(eq + 1);
                while (!v.empty() && (v.back() == '\r' || v.back() == '\n' || v.back() == ' ')) v.pop_back();
                while (!v.empty() && v.front() == ' ') v.erase(v.begin());
                return v;
            };
            clientDir = pick("client=");
            pvfPath = pick("pvf=");
            npkPath = pick("npk=");
            fontPath = pick("font=");
        }
    }
    if (!pvfPath.empty()) {
        if (!g_pvf.Open(pvfPath, &NetLog)) LogLine("pvf open failed: %s", pvfPath.c_str());
        else LogLine("pvf: %zu files", g_pvf.Count());
    }
    {
        std::vector<std::string> packDirs;
        if (!clientDir.empty()) {
            packDirs.push_back(clientDir + "\\ImagePacks");
            packDirs.push_back(clientDir + "\\ImagePacks2");
            packDirs.push_back(clientDir + "\\ImagePacks4");
        }
        if (!g_assets.Build(packDirs, dir + "asset-index.cache", &NetLog))
            LogLine("asset db build failed");
        LogLine("assets: packs=%zu entries=%zu", g_assets.PackCount(), g_assets.EntryCount());
    }

    WNDCLASSA wc = {};
    wc.style = CS_HREDRAW | CS_VREDRAW;
    wc.lpfnWndProc = WndProc;
    wc.hInstance = inst;
    wc.hCursor = LoadCursor(nullptr, IDC_ARROW);
    wc.hbrBackground = (HBRUSH)GetStockObject(BLACK_BRUSH);
    wc.lpszClassName = "DNFEngineWnd";
    RegisterClassA(&wc);
    RECT rc = {0, 0, W, H};
    AdjustWindowRect(&rc, WS_OVERLAPPEDWINDOW, FALSE);
    g_hwnd = CreateWindowA("DNFEngineWnd", "DNF Engine 5.382 (rebuild)",
                           WS_OVERLAPPEDWINDOW, 80, 40, rc.right - rc.left, rc.bottom - rc.top,
                           nullptr, nullptr, inst, nullptr);
    if (!g_hwnd) return 1;
    ImmAssociateContext(g_hwnd, nullptr);   // 别让输入法把按键变成 VK_PROCESSKEY
    ShowWindow(g_hwnd, SW_SHOW);
    UpdateWindow(g_hwnd);
    if (!InitD3D(g_hwnd)) { LogLine("d3d init failed"); return 2; }
    if (!g_render.Init(g_dev)) { LogLine("renderer init failed"); return 2; }
    g_text.Init(&g_render, g_dev);
    if (!fontPath.empty() && g_text.LoadFont(fontPath, 30.0f))
        LogLine("font loaded: %s", fontPath.c_str());
    // UI 九宫格套图：sprite/interface/windowcommon.img 帧 0..8（TL T TR / L C R / BL B BR）
    static NineKit kit;
    static Img kitImg;
    {
        int kid = FindImgAnywhere("interface/windowcommon.img");
        if (kid >= 0) {
            std::vector<uint8_t> kb;
            if (g_assets.Read(kid, kb) && kitImg.Load(kb.data(), kb.size()) && kitImg.Count() >= 9) {
                for (int i = 0; i < 9; ++i) kit.parts[i] = &kitImg.Frame((size_t)i);
                LogLine("ui kit: windowcommon frames=%zu valid=%d", kitImg.Count(), kit.Valid() ? 1 : 0);
            }
        }
    }
    g_ui.Init(&g_render, &g_text, &kit);

    // 城镇地图（对应模拟服务端的默认落点 474,234）
    if (!g_world.Load(g_pvf, g_assets, "map/elvengard/elvengard.map", &NetLog))
        LogLine("world load failed");

    // 网络线程：entrance -> game login（登录后保持会话，供 op37/op16 上行）
    std::thread([] {
        DnfNet net;
        net.Init();
        EntranceResult er;
        if (!net.ConnectEntrance("127.0.0.1", 7001, er, &NetLog)) {
            LogLine("entrance failed: %s", er.error.c_str());
            return;
        }
        DnfNet gnet;
        gnet.Init();
        GameResult gr;
        gnet.GameLogin(er.gameIp.empty() ? "127.0.0.1" : er.gameIp, er.gamePort, gr, &NetLog);
        LogLine("game session ended: %s", gr.error.c_str());
    }).detach();

    DWORD t0 = GetTickCount();
    DWORD lastTick = 0;
    unsigned frames = 0;
    while (g_running) {
        MSG msg;
        while (PeekMessageA(&msg, nullptr, 0, 0, PM_REMOVE)) {
            if (msg.message == WM_QUIT) { g_running = false; break; }
            TranslateMessage(&msg);
            DispatchMessageA(&msg);
        }
        if (!g_running) break;

        DWORD now = GetTickCount();
        float dt = lastTick ? (float)(now - lastTick) / 1000.0f : 0.0f;
        lastTick = now;
        if (dt > 0.1f) dt = 0.1f;
        InitDungeonLayers();
        TryLoadDungeonMap();

        g_dev->Clear(0, nullptr, D3DCLEAR_TARGET, D3DCOLOR_XRGB(20, 22, 28), 1.0f, 0);
        g_dev->BeginScene();
        g_render.Begin();

        bool moving = false;
        if (g_world.Loaded()) {
            float dx = (g_keyRight ? 1.0f : 0.0f) - (g_keyLeft ? 1.0f : 0.0f);
            float dy = (g_keyDown ? 1.0f : 0.0f) - (g_keyUp ? 1.0f : 0.0f);
            if (dx != 0.0f || dy != 0.0f) {
                moving = true;
                float nx = g_px + dx * 220.0f * dt;
                float ny = g_py + dy * 220.0f * dt;
                const auto& rects = g_world.VirtualMovable().empty() ? g_world.Movable()
                                                                     : g_world.VirtualMovable();
                bool ok = rects.empty();
                for (const auto& r : rects) {
                    if (nx >= r[0] && nx <= r[0] + r[2] && ny >= r[1] && ny <= r[1] + r[3]) { ok = true; break; }
                }
                if (ok) {
                    g_px = nx; g_py = ny;
                    static DWORD lastPos = 0;
                    if (now - lastPos >= 250) {
                        lastPos = now;
                        static uint8_t faceDir = 1;
                        if (dx > 0) faceDir = 1; else if (dx < 0) faceDir = 0;
                        NetSendPosition((uint16_t)g_px, (uint16_t)g_py, faceDir);
                    }
                }
            }
            g_camX = g_px - W * 0.5f;
            g_camY = g_py - H * 0.5f;
            // 副本先铺地图图块（平铺近似），城镇里 [tile] 是覆盖层所以不画
            if (g_inDungeon) g_world.Draw(g_render, g_camX, g_camY, now, "tiles");
            g_world.Draw(g_render, g_camX, g_camY, now);

            if (g_attackRequest) {
                g_attackRequest = false;
                if (g_attackIdx == 0) g_attackIdx = 1;
                else if (g_attackIdx < 3) ++g_attackIdx;
                g_motionStart = now;
                // 副本里挥刀：若近处有活怪，按真实客户端的做法上报 op422（DIE_MONSTER）
                if (g_inDungeon) {
                    float best = 1e9f;
                    int bestIdx = -1;
                    for (size_t i = 0; i < g_monStates.size(); ++i) {
                        if (g_monStates[i].dead) continue;
                        float ddx = g_monStates[i].x - g_px, ddy = g_monStates[i].y - g_py;
                        float d = sqrtf(ddx * ddx + ddy * ddy);
                        if (d < best) { best = d; bestIdx = (int)i; }
                    }
                    // 近处有掉落就先捡，没有再打
                    int nearItem = -1;
                    float nearD = 1e9f;
                    for (size_t i = 0; i < g_ground.size(); ++i) {
                        float ddx = g_ground[i].x - g_px, ddy = g_ground[i].y - g_py;
                        float d = sqrtf(ddx * ddx + ddy * ddy);
                        if (d < nearD) { nearD = d; nearItem = (int)i; }
                    }
                    if (nearItem >= 0 && nearD < 70.0f) {
                        NetSendPickup(g_ground[nearItem].itemNo);
                        LogLine("net: sent op46 pickup itemNo=%u", (unsigned)g_ground[nearItem].itemNo);
                    } else if (bestIdx >= 0 && best < 90.0f) {
                        NetSendKillReport();
                        LogLine("net: sent op422 kill report (target dist %.0f)", best);
                    }
                }
            }
            // 捡东西：X 键在近处有掉落时优先捡（op46）
            if (g_pickedUp.size()) {
                for (uint16_t no : g_pickedUp) {
                    for (size_t i = 0; i < g_ground.size(); ++i) {
                        if (g_ground[i].itemNo == no) {
                            g_ground.erase(g_ground.begin() + (long)i);
                            break;
                        }
                    }
                }
                g_pickedUp.clear();
            }
            // noti38：服务端按"离玩家最近的活怪"结算，这里用同样规则标记死亡
            {
                static unsigned lastDeaths = 0;
                if (g_deathEvents != lastDeaths) {
                    lastDeaths = g_deathEvents;
                    // 按 seq 找：op29 的怪物列表与 .map [monster] 同序（都按出生点顺序），
                    // 所以 seq -> 列表下标 是最可靠的对应；数量对不上才退回"最近的怪"。
                    int idx = -1;
                    if (g_roomMonsters.size() == g_monStates.size()) {
                        for (size_t i = 0; i < g_roomMonsters.size(); ++i)
                            if (g_roomMonsters[i].seq == g_lastDeathSeq) { idx = (int)i; break; }
                    }
                    if (idx < 0) {
                        float best = 1e9f;
                        for (size_t i = 0; i < g_monStates.size(); ++i) {
                            if (g_monStates[i].dead) continue;
                            float ddx = g_monStates[i].x - g_px, ddy = g_monStates[i].y - g_py;
                            float d = sqrtf(ddx * ddx + ddy * ddy);
                            if (d < best) { best = d; idx = (int)i; }
                        }
                        if (idx >= 0) LogLine("kill: noti38 seq=%u 未匹配，退回最近的怪", (unsigned)g_lastDeathSeq);
                    }
                    if (idx >= 0 && idx < (int)g_monStates.size()) {
                        g_monStates[idx].dead = true;
                        LogLine("kill: noti38 seq=%u -> 下标 %d 死亡", (unsigned)g_lastDeathSeq, idx);
                        // 掉落物落在死亡怪的位置
                        for (const auto& d : g_newDrops) {
                            GroundItem gi;
                            gi.x = g_monStates[idx].x + (float)(g_ground.size() % 3) * 18.0f - 18.0f;
                            gi.y = g_monStates[idx].y;
                            gi.itemNo = d.itemNo;
                            gi.itemId = d.itemId;
                            gi.count = d.count ? d.count : 1;
                            g_ground.push_back(gi);
                            LogLine("drop: itemNo=%u item=%u x%u at %.0f,%.0f", (unsigned)d.itemNo,
                                    (unsigned)d.itemId, (unsigned)d.count, gi.x, gi.y);
                        }
                    }
                    g_newDrops.clear();
                }
            }
            if (g_dungeonRequest) {
                g_dungeonRequest = false;
                NetSendSelectDungeon(10000, 0, 0);
                LogLine("net: sent op16 select-dungeon 10000");
            }
            // F：站在门口附近 -> 请求换房（op48）。按门方向猜，被拒就试其它三个方向
            {
                static int tryDirs[4] = {0, 0, 0, 0};
                static int tryIdx = 0, tryCount = 0;
                static DWORD tryAt = 0;
                static unsigned failSeen = 0;
                static unsigned verSeen = 0;
                if (g_moveRoomRequest) {
                    g_moveRoomRequest = false;
                    if (g_inDungeon) {
                        const auto& gates = g_world.Pathgates();
                        float best = 1e9f, bx = 0, by = 0;
                        for (const auto& gp : gates) {
                            float ddx = gp.first - g_px, ddy = gp.second - g_py;
                            float d = sqrtf(ddx * ddx + ddy * ddy);
                            if (d < best) { best = d; bx = gp.first; by = gp.second; }
                        }
                        int base = 2;   // 0=右 1=左 2=下 3=上
                        if (bx > g_px + 40) base = 0;
                        else if (bx < g_px - 40) base = 1;
                        else if (by < g_py - 40) base = 3;
                        tryDirs[0] = base;
                        tryDirs[1] = (base + 1) % 4;
                        tryDirs[2] = (base + 2) % 4;
                        tryDirs[3] = (base + 3) % 4;
                        tryIdx = 0; tryCount = 4;
                        failSeen = g_moveFail;
                        verSeen = g_roomVersion;
                        auto sendDir = [&](int d) {
                            int x0 = (int)g_roomX, y0 = (int)g_roomY;
                            if (d == 0) ++x0; else if (d == 1) --x0;
                            else if (d == 2) ++y0; else --y0;
                            if (x0 < 0) x0 = 0;
                            if (y0 < 0) y0 = 0;
                            NetSendMoveMap((uint8_t)x0, (uint8_t)y0);
                            LogLine("net: op48 move_map %u,%u -> %u,%u (dir %d, 门距 %.0f)",
                                    (unsigned)g_roomX, (unsigned)g_roomY, (unsigned)x0, (unsigned)y0,
                                    d, best);
                        };
                        sendDir(tryDirs[0]);
                        tryAt = now;
                    }
                }
                // 被拒 -> 换下一个方向（最多试 4 次）
                if (tryCount > 0 && g_moveFail != failSeen) {
                    failSeen = g_moveFail;
                    ++tryIdx;
                    if (tryIdx < tryCount) {
                        auto sendDir2 = [&](int d) {
                            int x0 = (int)g_roomX, y0 = (int)g_roomY;
                            if (d == 0) ++x0; else if (d == 1) --x0;
                            else if (d == 2) ++y0; else --y0;
                            if (x0 < 0) x0 = 0;
                            if (y0 < 0) y0 = 0;
                            NetSendMoveMap((uint8_t)x0, (uint8_t)y0);
                            LogLine("net: op48 retry dir=%d -> %u,%u", d, (unsigned)x0, (unsigned)y0);
                        };
                        sendDir2(tryDirs[tryIdx]);
                        tryAt = now;
                    } else {
                        tryCount = 0;
                        LogLine("room: 四个方向都被拒，放弃");
                    }
                }
                if (tryCount > 0 && g_roomVersion != verSeen) {
                    verSeen = g_roomVersion;
                    tryCount = 0;      // 收到新房间，停止尝试
                }
            }
            // E：找最近的 NPC（150px 内）开店
            if (g_shopRequest) {
                g_shopRequest = false;
                LogLine("shop: enter (npc=%zu loaded=%d)", g_world.Npcs().size(), g_world.Loaded() ? 1 : 0);
                if (!g_shopOpen) {
                    float best = 1e9f;
                    int bestIdx = -1;
                    for (const auto& npc : g_world.Npcs()) {
                        float ddx = npc.x - g_px, ddy = npc.y - g_py;
                        float d = sqrtf(ddx * ddx + ddy * ddy);
                        if (d < best) { best = d; bestIdx = npc.idx; }
                    }
                    if (bestIdx >= 0 && best < 150.0f) OpenShopForNpc(bestIdx);
                    else LogLine("shop: 附近没有 NPC（最近 %.0f）", best);
                } else {
                    g_shopOpen = false;
                }
            }
            // 商店里点击图标 = 买 1 个
            if (g_shopOpen && g_mdown && !g_mdownPrev) {
                {
                    RECT rc0 = {0, 0, W, H};
                    GetClientRect(g_hwnd, &rc0);
                    float kk = (rc0.right > rc0.left) ? (float)W / (float)(rc0.right - rc0.left) : 1.0f;
                    float mx2 = g_mx * kk, my2 = g_my * kk;
                    float x0 = 300.0f, y0 = 120.0f, cell = 44.0f, step = cell + 6.0f;
                    size_t cols = 6, rows = (g_shopItems.size() + cols - 1) / cols;
                    if (rows > 6) rows = 6;
                    for (size_t i = 0; i < g_shopItems.size() && i < cols * rows; ++i) {
                        float cx = x0 + (float)(i % cols) * step;
                        float cy = y0 + 26.0f + (float)(i / cols) * step;
                        if (mx2 >= cx && mx2 < cx + cell && my2 >= cy && my2 < cy + cell) {
                            NetSendBuyItem(g_shopItems[i].id, 1, (uint32_t)g_shopNo);
                            LogLine("net: sent op21 buy item=%u shop=%d", g_shopItems[i].id, g_shopNo);
                            break;
                        }
                    }
                }
            }
            // MP 回复：单位未知，按 .chr 值的 1%/秒 近似
            if (g_mpRegen > 0.0f && g_mp < g_mpMax) {
                g_mp += g_mpRegen * 0.01f * dt;
                if (g_mp > g_mpMax) g_mp = g_mpMax;
            }
            // 技能施放：数字键 1..8（冷却/耗蓝来自 .skl，服务器不校验）
            if (g_castRequest >= 0) {
                int idx = g_castRequest;
                g_castRequest = -1;
                if (idx < (int)g_skills.size() && idx < 8) {
                    int mp = 0, cd = 0;
                    SkillCost(g_skills[idx].id, mp, cd);
                    if (g_skillReady[idx] <= now) {
                        if (g_mp < (float)mp) {
                            g_toast = "MP 不足";
                            g_toastAt = now;
                            LogLine("skill: id=%u MP 不足（%.0f < %d）", (unsigned)g_skills[idx].id, g_mp, mp);
                        } else {
                            g_mp -= (float)mp;
                            g_skillReady[idx] = now + (DWORD)(cd > 0 ? cd : 1000);
                            LogLine("skill: cast id=%u Lv%u (MP %d -> %.0f, CD %dms)",
                                    (unsigned)g_skills[idx].id, (unsigned)g_skills[idx].level, mp, g_mp, cd);
                        }
                    } else {
                        LogLine("skill: id=%u 还在冷却 %.1fs", (unsigned)g_skills[idx].id,
                                (float)(g_skillReady[idx] - now) / 1000.0f);
                    }
                }
            }
            UpdateMonsters(dt, now);
            DrawActorAndWorld(moving, now);
        }

        // 帧末文字层（合批是延迟提交的，文字必须最后画）
        if (g_world.Loaded() && g_text.PixelSize() > 0) {
            DrawMinimap();
            DrawItemPanel();
            DrawNpcLabels();
            if (g_showStats) DrawStatsPanel();
            if (g_showQuests) DrawQuestPanel();
            if (g_shopOpen) DrawShopPanel();
            DrawSkillBar();
            if (g_ownChar.ok && g_netStatus == "net: connecting...")
                g_netStatus = "net: in town";
            // 右键背包格 = 卖出 1 个（op24）；商店开着也能卖
            if (g_rdown && !g_rdownPrev) {
                RECT rc1 = {0, 0, W, H};
                GetClientRect(g_hwnd, &rc1);
                float kk1 = (rc1.right > rc1.left) ? (float)W / (float)(rc1.right - rc1.left) : 1.0f;
                float mx3 = g_mx * kk1, my3 = g_my * kk1;
                const float cell3 = 40.0f, step3 = cell3 + 4.0f;
                float bx3 = 30.0f, by3 = 466.0f;
                for (size_t i = 0; i < g_bagItems.size() && i < 24; ++i) {
                    if (g_bagItems[i].itemId == 0) continue;   // 空格子不卖
                    float cx = bx3 + (float)(i % 6) * step3, cy = by3 + (float)(i / 6) * step3;
                    if (mx3 >= cx && mx3 < cx + cell3 && my3 >= cy && my3 < cy + cell3) {
                        NetSendSellItem(0, g_bagItems[i].slot, 1);
                        LogLine("net: sent op24 sell slot=%u item=%u", (unsigned)g_bagItems[i].slot,
                                (unsigned)g_bagItems[i].itemId);
                        break;
                    }
                }
            }
            // 出售回执：数量减 1，减到 0 就删掉
            {
                static unsigned lastSell = 0;
                if (g_sellEvents != lastSell) {
                    lastSell = g_sellEvents;
                    for (size_t i = 0; i < g_bagItems.size(); ++i) {
                        if (g_bagItems[i].slot != (uint8_t)g_lastSellSlot) continue;
                        if (g_bagItems[i].count > g_lastSellCount)
                            g_bagItems[i].count = (uint16_t)(g_bagItems[i].count - g_lastSellCount);
                        else
                            g_bagItems.erase(g_bagItems.begin() + (long)i);
                        break;
                    }
                    g_toast = "已卖出";
                    g_toastAt = now;
                    LogLine("bag: 卖出 slot=%u x%u -> %zu 件", (unsigned)g_lastSellSlot,
                            (unsigned)g_lastSellCount, g_bagItems.size());
                }
            }
            // 购买成功提示（背包等下次 noti13 刷新）
            {
                static unsigned lastBuys = 0;
                if (g_buyEvents != lastBuys) {
                    lastBuys = g_buyEvents;
                    g_toast = "购买成功";
                    g_toastAt = now;
                    // 本地合并：同槽位已存在就加数量，否则按槽位插入（保持槽位顺序）
                    bool merged = false;
                    for (auto& it : g_bagItems) {
                        if (it.slot == (uint8_t)g_lastBuySlot) {
                            if (it.itemId == g_lastBuyItem) {
                                it.count = (uint16_t)(it.count + g_lastBuyCount);
                                merged = true;
                                break;
                            }
                        }
                    }
                    if (!merged) {
                        BagItem bi;
                        bi.slot = (uint8_t)g_lastBuySlot;
                        bi.itemId = g_lastBuyItem;
                        bi.count = (uint16_t)g_lastBuyCount;
                        size_t at = g_bagItems.size();
                        for (size_t i = 0; i < g_bagItems.size(); ++i)
                            if (g_bagItems[i].slot > bi.slot) { at = i; break; }
                        g_bagItems.insert(g_bagItems.begin() + (long)at, bi);
                    }
                    LogLine("bag: 合并购买 slot=%u item=%u x%u -> %zu 件",
                            (unsigned)g_lastBuySlot, (unsigned)g_lastBuyItem,
                            (unsigned)g_lastBuyCount, g_bagItems.size());
                }
            }
            char st[192];
            snprintf(st, sizeof(st), "fps %.0f  Lv%u  EXP %u  FP %u/%u  gold %u  %s", g_fps,
                     (unsigned)g_ownLevel, (unsigned)g_ownExp, (unsigned)g_fatigue,
                     (unsigned)g_fatigueMax, (unsigned)g_gold, g_netStatus.c_str());
            g_text.DrawText(30.0f, 30.0f, st, D3DCOLOR_ARGB(255, 160, 200, 220));
            // HP / MP 条
            {
                float bx = 30.0f, by = 52.0f, bw = 260.0f, bh = 14.0f;
                FillRect(bx, by, bw, bh, 0xC0202028);
                FillRect(bx, by, bw * (g_hpMax > 0 ? g_hp / g_hpMax : 0.0f), bh, 0xFFB03838);
                char hp[48];
                snprintf(hp, sizeof(hp), "HP %.0f/%.0f", g_hp, g_hpMax);
                g_text.DrawText(bx + 6.0f, by - 2.0f, hp, D3DCOLOR_ARGB(255, 240, 220, 220));
                by += bh + 4.0f;
                FillRect(bx, by, bw, bh, 0xC0202028);
                FillRect(bx, by, bw * (g_mpMax > 0 ? g_mp / g_mpMax : 0.0f), bh, 0xFF3870B0);
                char mp2[48];
                snprintf(mp2, sizeof(mp2), "MP %.0f/%.0f", g_mp, g_mpMax);
                g_text.DrawText(bx + 6.0f, by - 2.0f, mp2, D3DCOLOR_ARGB(255, 220, 230, 245));
            }
            // 提示（MP 不足等），2 秒淡出
            if (!g_toast.empty() && now - g_toastAt < 2000) {
                float tw = g_text.MeasureText(g_toast);
                float tx = W * 0.5f - tw * 0.5f, ty = 300.0f;
                FillRect(tx - 12.0f, ty - 6.0f, tw + 24.0f, 36.0f, 0xE00C0C14);
                g_text.DrawText(tx, ty, g_toast, D3DCOLOR_ARGB(255, 255, 200, 120));
            }
        }

        g_mdownPrev = g_mdown;   // 鼠标按下的边沿，每帧末尾更新
        g_rdownPrev = g_rdown;
        g_render.End();
        g_dev->EndScene();
        g_dev->Present(nullptr, nullptr, nullptr, nullptr);

        ++frames;
        {
            static DWORD fpsT0 = GetTickCount();
            static unsigned fpsFrames = 0;
            ++fpsFrames;
            DWORD el = now - fpsT0;
            if (el >= 500) {
                g_fps = fpsFrames * 1000.0f / (float)el;
                fpsFrames = 0;
                fpsT0 = now;
            }
        }
        if (frames == 1)
            LogLine("first frame: drawcalls=%zu quads=%zu", g_render.DrawCalls(), g_render.Quads());
        Sleep(1);
    }

    LogLine("shutdown frames=%u", frames);
    g_render.Shutdown();
    if (g_dev) { g_dev->Release(); g_dev = nullptr; }
    if (g_d3d) { g_d3d->Release(); g_d3d = nullptr; }
    return 0;
}
