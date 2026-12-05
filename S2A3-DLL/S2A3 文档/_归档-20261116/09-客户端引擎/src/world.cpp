#include "world.h"

#include <cmath>

#include <algorithm>
#include <array>
#include <cstdio>
#include <cstring>

// ---------------- 文本工具 ----------------
static std::string Trim(std::string s) {
    while (!s.empty() && (s.back() == ' ' || s.back() == '\t' || s.back() == '\r' || s.back() == '\n'))
        s.pop_back();
    size_t i = 0;
    while (i < s.size() && (s[i] == ' ' || s[i] == '\t')) ++i;
    return s.substr(i);
}

// 取一段 [section] ... [/section] 里的内容（大小写不敏感）
static bool Section(const std::string& text, const char* name, std::string& out) {
    std::string open = std::string("[") + name + "]";
    std::string close = std::string("[/") + name + "]";
    size_t a = text.find(open);
    if (a == std::string::npos) return false;
    size_t b = text.find(close, a + open.size());
    if (b == std::string::npos) return false;
    out = text.substr(a + open.size(), b - (a + open.size()));
    return true;
}

// 反引号字符串（PVF 脚本里的 `xxx`）
static bool Backtick(const std::string& s, size_t& pos, std::string& out) {
    size_t a = s.find('`', pos);
    if (a == std::string::npos) return false;
    size_t b = s.find('`', a + 1);
    if (b == std::string::npos) return false;
    out = s.substr(a + 1, b - a - 1);
    pos = b + 1;
    return true;
}

static int RankOf(const std::string& layer) {
    if (layer == "distantback") return 0;
    if (layer == "middleback") return 1;
    if (layer == "closeback") return 2;
    if (layer == "bottom") return 3;
    if (layer == "normal") return 4;
    if (layer == "close") return 5;
    if (layer == "top") return 6;
    return 4;
}

// ---------------- .ani ----------------
// 参考实现：dnf-re/dnf/ani.py（四族：frames / records / groups / chunks）。
// 这里实现其中最常用的两族：frames（多出现在场景/特效）与 chunks（角色动作用）。
// tag 是 u16 类型 + 定长 payload；帧尾有 u32 link（最后一帧没有）。
static uint16_t U16(const uint8_t* p) { uint16_t v; memcpy(&v, p, 2); return v; }
static uint32_t U32(const uint8_t* p) { uint32_t v; memcpy(&v, p, 4); return v; }
static int32_t I32(const uint8_t* p) { int32_t v; memcpy(&v, p, 4); return v; }

struct TagTable {
    int len[32];
    TagTable() {
        for (int i = 0; i < 32; ++i) len[i] = 0;
        len[0x07] = 8; len[0x08] = 4; len[0x09] = 4; len[0x0A] = 1;
        len[0x0B] = 2; len[0x0C] = 4; len[0x0D] = 2; len[0x17] = 4;
    }
};
static const TagTable kTags;

static bool WalkTags(const uint8_t* d, size_t n, size_t& q, uint16_t ntags, uint32_t& delay) {
    if (ntags < 1 || ntags > 64) return false;
    for (uint16_t t = 0; t < ntags; ++t) {
        if (q + 2 > n) return false;
        uint16_t type = U16(d + q); q += 2;
        int len = (type < 32) ? kTags.len[type] : 0;
        if (len == 0 || q + (size_t)len > n) return false;
        if (type == 0x0C) delay = U32(d + q);
        q += (size_t)len;
    }
    return true;
}

static bool WalkFrames(const uint8_t* d, size_t n, size_t p, Ani& a, int& endPos) {
    a.frames.clear();
    while (true) {
        if (p == n) { endPos = (int)p; return !a.frames.empty(); }
        if (p + 12 > n) return false;
        int image = (int)U16(d + p);
        int32_t x = I32(d + p + 2), y = I32(d + p + 6);
        uint16_t ntags = U16(d + p + 10);
        size_t q = p + 12;
        uint32_t delay = 40;
        if (!WalkTags(d, n, q, ntags, delay)) return false;
        if (q == n) {
            a.frames.push_back({image, x, y, delay});
            endPos = (int)q;
            return true;
        }
        if (q + 4 > n) return false;
        p = q + 4;                    // link
        a.frames.push_back({image, x, y, delay});
        if (a.frames.size() > 4096) return false;
    }
}

static bool WalkChunks(const uint8_t* d, size_t n, size_t p, Ani& a, int& endPos) {
    a.frames.clear();
    int index = 0;
    while (p < n) {
        if (p + 24 > n) return false;
        p += 24;                                   // 6 x i32（语义未定，不参与绘制）
        int guard = 0;
        while (p + 2 <= n && U16(d + p) == 0x000E) { p += 2 + 24; if (++guard > 200 || p > n) return false; }
        if (p + 14 > n) return false;
        // p+0: u16 a（层/部件号，实测 0）；p+2: u16 b = **IMG 帧号**；p+4/p+8: i32 x/y 偏移
        uint16_t part = U16(d + p);
        uint16_t imageIndex = U16(d + p + 2);
        int32_t x = I32(d + p + 4), y = I32(d + p + 8);
        uint16_t ntags = U16(d + p + 12);
        (void)part;
        size_t q = p + 14;
        uint32_t delay = 40;
        if (!WalkTags(d, n, q, ntags, delay)) return false;
        // 实测：块头 p+2 的 u16 就是 IMG 帧号（stay.ani 6 帧 = 90..95，逐块 +1）
        a.frames.push_back({(int)imageIndex, x, y, delay});
        ++index;
        if (a.frames.size() > 4096) return false;
        if (q == n) { endPos = (int)q; return true; }
        if (q + 4 > n) return false;
        p = q + 4;
    }
    return false;
}

// v10 兜底：帧记录里会出现未知 tag（0x0F 之类，带攻击框数值），严格游走会失败。
// 这里按「图像号递增 + 坐标合理」扫描记录起点，只取绘制需要的 图像号/x/y/延迟。
static bool ScanFramesV10(const std::vector<uint8_t>& b, size_t start, Ani& a) {
    const uint8_t* d = b.data();
    size_t n = b.size();
    if (start + 12 >= n) return false;
    a.frames.clear();
    int expect = (int)U16(d + start);
    size_t p = start;
    while (p + 12 <= n) {
        int image = (int)U16(d + p);
        int32_t x = I32(d + p + 2), y = I32(d + p + 6);
        uint16_t ntags = U16(d + p + 10);
        bool coordsOk = (x > -4096 && x < 4096 && y > -4096 && y < 4096);
        if (image == expect && ntags <= 16 && coordsOk) {
            uint32_t delay = 40;
            // 紧跟的 tag 里找 0x0C（延迟）
            size_t q = p + 12;
            for (uint16_t t = 0; t < ntags && q + 2 <= n; ++t) {
                uint16_t type = U16(d + q);
                if (type == 0x0C && q + 6 <= n) delay = U32(d + q + 2);
                int len = (type < 32) ? kTags.len[type] : 0;
                if (len <= 0) break;            // 未知 tag，停止读延迟
                q += 2 + (size_t)len;
            }
            a.frames.push_back({image, x, y, delay});
            ++expect;
        }
        ++p;
        if (a.frames.size() > 512) break;
    }
    if (a.frames.size() < 2) { a.frames.clear(); return false; }
    a.ok = true;
    a.family = 3;                            // 3 = v10 扫描族
    return true;
}

static bool ParseAni(const std::vector<uint8_t>& b, Ani& out) {
    out.frames.clear();
    out.ok = false;
    out.family = 0;
    const uint8_t* d = b.data();
    size_t n = b.size();
    if (n < 10) return false;
    uint16_t version = U16(d);
    if (version > 0x40) return false;
    uint32_t pathLen = U32(d + 4);
    if (pathLen < 3 || pathLen > 400 || 8 + (size_t)pathLen > n) return false;
    out.imgPath.assign((const char*)d + 8, pathLen);
    size_t hdr = 8 + pathLen;
    if (hdr + 2 > n) return false;
    uint16_t count = U16(d + hdr);
    int endPos = 0;
    for (int base : {6, 4}) {
        long s = (long)hdr + base + (long)count * 3;
        for (long cand : {s, s + 26}) {
            if (cand <= 0 || (size_t)cand >= n) continue;
            Ani t; t.imgPath = out.imgPath;
            if (WalkFrames(d, n, (size_t)cand, t, endPos) && endPos == (int)n) {
                out.frames = t.frames; out.family = 1; out.ok = true; return true;
            }
        }
    }
    // v10（头 6 字节 + 22 字节记录 + 未知 tag）先用扫描兜底
    {
        Ani t; t.imgPath = out.imgPath;
        if (ScanFramesV10(b, hdr + 6 + (size_t)count * 3, t)) {
            out.frames = t.frames; out.family = t.family; out.ok = true; return true;
        }
    }
    size_t s0 = hdr + 6 + (size_t)count * 3;
    for (int off : {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 24, 26, 52}) {
        size_t cand = s0 + (size_t)off;
        if (cand == 0 || cand >= n) continue;
        Ani t; t.imgPath = out.imgPath;
        if (WalkChunks(d, n, cand, t, endPos) && endPos == (int)n) {
            out.frames = t.frames; out.family = 2; out.ok = true; return true;
        }
    }
    return false;
}

// ---------------- .til ----------------
// [IMAGE] `Map/xxx.img` <index>
static bool ParseTil(const std::string& text, std::string& img, int& frame) {
    size_t p = text.find("[IMAGE]");
    if (p == std::string::npos) return false;
    size_t q = p + 7;
    if (!Backtick(text, q, img)) return false;
    // 反引号之后第一个整数
    while (q < text.size() && (text[q] == ' ' || text[q] == '\t')) ++q;
    frame = atoi(text.c_str() + q);
    return !img.empty();
}


// [NPC] 支持：npc.lst 的 id -> 脚本名；脚本里 [field animation] 的 ani 在 npc/ 下
static std::string LowerNpc(std::string s) {
    for (auto& c : s) c = (char)tolower((unsigned char)c);
    return s;
}
static std::string GbkToUtf8Npc(const std::string& s) {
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
static std::string LookupStrNpc(const std::string& table, const std::string& key) {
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

static void ParseNpcList(const std::string& text, std::unordered_map<int, std::string>& out) {
    size_t p = 0;
    while (p < text.size()) {
        size_t e = text.find('\n', p);
        if (e == std::string::npos) e = text.size();
        std::string line = text.substr(p, e - p);
        p = e + 1;
        size_t s = line.find_first_not_of(" \t");
        if (s == std::string::npos || line.compare(s, 2, "//") == 0) continue;
        int id = atoi(line.c_str() + s);
        size_t a = line.find('\x60', s);
        size_t b = (a == std::string::npos) ? std::string::npos : line.find('\x60', a + 1);
        if (id > 0 && b != std::string::npos) out[id] = LowerNpc(line.substr(a + 1, b - a - 1));
    }
}
static int PickFrame(const Ani& a, uint32_t t);

// ---------------- Actor ----------------
// .ani 里的 img 路径可能带占位符：%04d（分部件）或 %02d%02d（武器/装扮的两个编号）。
// 客户端用外部参数填，这里按"能查到就先用"的顺序试，并在日志里写清用了哪一组。
static std::string Substitute4d(const std::string& path, int index) {
    size_t p = path.find("%04d");
    if (p == std::string::npos) return path;
    char buf[16];
    snprintf(buf, sizeof(buf), "%04d", index);
    std::string out = path;
    out.replace(p, 4, buf);
    return out;
}

static bool InsertTn(const std::string& in, std::string& out) {
    size_t s = in.find_last_of('/');
    if (s == std::string::npos) return false;
    std::string dir = in.substr(0, s + 1);
    std::string base = in.substr(s + 1);
    if (base.rfind("(tn)", 0) == 0) { out = in; return true; }
    out = dir + "(tn)" + base;
    return true;
}

bool Actor::Load(const Pvf& pvf, const AssetDb& db, const std::string& aniPath,
                 void (*log)(const char* fmt, ...)) {
    std::vector<uint8_t> bytes;
    if (!pvf.Read(aniPath, bytes)) {
        if (log) log("actor: ani missing %s", aniPath.c_str());
        return false;
    }
    if (!ParseAni(bytes, ani)) {
        if (log) log("actor: ani parse failed %s (%zu B)", aniPath.c_str(), bytes.size());
        return false;
    }
    std::string imgPath = Substitute4d(ani.imgPath, 0);
    auto tryFind = [&](const std::string& p) -> int {
        int id = db.Find(p);
        if (id < 0) id = db.Find("sprite/" + p);
        if (id < 0) {
            std::string tn;
            if (InsertTn(p, tn)) {
                id = db.Find(tn);
                if (id < 0) id = db.Find("sprite/" + tn);
            }
        }
        return id;
    };
    assetId = tryFind(imgPath);
    // %02d%02d：按 (01,00) (00,00) (01,01) (02,00) 顺序试
    if (assetId < 0 && ani.imgPath.find("%02d%02d") != std::string::npos) {
        static const char* pairs[4][2] = {{"01", "00"}, {"00", "00"}, {"01", "01"}, {"02", "00"}};
        for (int i = 0; i < 4 && assetId < 0; ++i) {
            std::string p = ani.imgPath;
            size_t a = p.find("%02d");
            p.replace(a, 4, pairs[i][0]);
            size_t b = p.find("%02d");
            if (b != std::string::npos) p.replace(b, 4, pairs[i][1]);
            int id = tryFind(p);
            if (id >= 0) {
                assetId = id;
                imgPath = p;
            }
        }
    }
    std::vector<uint8_t> imgBytes;
    bool ok = false;
    if (assetId >= 0 && db.Read(assetId, imgBytes)) ok = imgData.Load(imgBytes.data(), imgBytes.size());
    if (log) {
        log("actor: %s family=%d frames=%zu img=%s ver=%u id=%d frames(img)=%zu ok=%d",
            aniPath.c_str(), ani.family, ani.frames.size(), imgPath.c_str(), imgData.Version(),
            assetId, imgData.Count(), ok ? 1 : 0);
        for (size_t i = 0; i < ani.frames.size() && i < 3; ++i) {
            const AniFrameInfo& af = ani.frames[i];
            bool inRange = af.image >= 0 && (size_t)af.image < imgData.Count();
            const ImgFrame* f = inRange ? &imgData.Frame((size_t)af.image) : nullptr;
            log("actor:   frame[%zu] image=%d off=%d,%d delay=%u inRange=%d rgba=%zu canvas=%ux%u at %d,%d",
                i, af.image, af.offX, af.offY, af.delayMs, inRange ? 1 : 0,
                f ? f->rgba.size() : 0u, f ? f->cw : 0u, f ? f->ch : 0u, f ? (int)f->x : 0,
                f ? (int)f->y : 0);
        }
    }
    return ok;
}

void Actor::Draw(SpriteRenderer& r, float camX, float camY, float px, float py, uint32_t t,
                 bool flip) const {
    Actor* self = const_cast<Actor*>(this);
    int fi = PickFrame(ani, t);
    if (fi < 0 || (size_t)fi >= ani.frames.size()) { self->lastResult = 1; return; }
    const AniFrameInfo& af = ani.frames[(size_t)fi];
    if (af.image < 0 || (size_t)af.image >= imgData.Count()) { self->lastResult = 2; return; }
    const ImgFrame& f = imgData.Frame((size_t)af.image);
    if (f.rgba.empty()) { self->lastResult = 3; return; }
    // 角色身体图的通道顺序与场景图相反（同一 type=0x0E/ver=2，未定案）：
    // 场景按 renderer 的 B/R 交换才对，角色必须换回来。这里拷贝一份交换后的帧来建纹理，
    // key 用一个高位标记，避免和场景共用同一张纹理。
    static ImgFrame swapped;
    swapped = f;
    for (size_t i = 0; i + 3 < swapped.rgba.size(); i += 4) {
        uint8_t t0 = swapped.rgba[i];
        swapped.rgba[i] = swapped.rgba[i + 2];
        swapped.rgba[i + 2] = t0;
    }
    IDirect3DTexture9* tex = r.Texture(((uint64_t)(uint32_t)assetId << 32) | (uint32_t)af.image |
                                           0x80000000ull, swapped);
    if (!tex) { self->lastResult = 4; return; }
    self->lastResult = 0;
    SpriteRect d;
    if (flip) {
        // 镜像：以角色原点 px 为轴，横向偏移和矩形一起翻
        d.x = px - af.offX - f.x - (float)f.w - camX;
    } else {
        d.x = px + af.offX + f.x - camX;
    }
    d.y = py + af.offY + f.y - camY;
    d.w = (float)f.w;
    d.h = (float)f.h;
    if (flip) r.Draw(tex, d, 1.0f, 0.0f, 0.0f, 1.0f);
    else r.Draw(tex, d);
}

bool World::Load(const Pvf& pvf, const AssetDb& db, const std::string& mapPath,
                 void (*log)(const char* fmt, ...)) {
    mapPath_ = mapPath;
    tiles_.clear();
    objects_.clear();
    movable_.clear();
    virtualMovable_.clear();   // 不清会残留上一张地图的矩形 —— 从城镇进副本后玩家会被"卡住"（实测）
    pathgates_.clear();
    npcs_.clear();
    monsters_.clear();
    loaded_ = false;
    std::string text = pvf.Text(mapPath);
    if (text.empty()) {
        if (log) log("world: map missing %s", mapPath.c_str());
        return false;
    }
    // 地图所在目录：map/elvengard/gate.map -> map/elvengard/
    size_t slash = mapPath.find_last_of('/');
    std::string dir = (slash == std::string::npos) ? std::string() : mapPath.substr(0, slash + 1);

    std::string body;
    if (Section(text, "tile", body)) {
        size_t p = 0;
        std::string til;
        while (Backtick(body, p, til)) {
            MapTile t;
            t.til = til;
            std::string full = dir + til;                    // Tile/xxx.til -> map/elvengard/tile/xxx.til
            std::string tt = pvf.Text(full);
            // [pass type] 网格：逐行读数字，记录尺寸与 0/2 计数（先只解析，不做碰撞）
            {
                std::string pb;
                {
                    size_t at = tt.find("[pass type]");
                    if (at != std::string::npos) {
                        size_t e = tt.find('\n', at);
                        size_t end = tt.size();
                        // 到下一个以 '[' 开头的行或文件尾
                        for (size_t k = (e == std::string::npos ? tt.size() : e + 1); k < tt.size(); ++k) {
                            if (tt[k] == '[' && (k == 0 || tt[k - 1] == '\n')) { end = k; break; }
                        }
                        pb = tt.substr(e == std::string::npos ? tt.size() : e + 1,
                                       (end > e ? end - (e + 1) : 0));
                    }
                }
                if (!pb.empty()) {
                    size_t q = 0;
                    while (q < pb.size()) {
                        size_t e = pb.find('\n', q);
                        if (e == std::string::npos) e = pb.size();
                        int cols = 0;
                        size_t k = q;
                        while (k < e) {
                            while (k < e && !isdigit((unsigned char)pb[k])) ++k;
                            if (k >= e) break;
                            int v = 0;
                            while (k < e && isdigit((unsigned char)pb[k])) v = v * 10 + (pb[k++] - '0');
                            t.grid.push_back((uint8_t)(v > 255 ? 255 : v));
                            ++cols;
                        }
                        if (cols > 0) {
                            ++t.gridH;
                            if (cols > t.gridW) t.gridW = cols;
                        }
                        q = e + 1;
                    }
                    for (uint8_t v : t.grid) {
                        if (v == 0) ++t.gridBlocked;
                        else ++t.gridWalkable;
                    }
                }
            }
            if (!tt.empty() && ParseTil(tt, t.img, t.frame)) {
                t.assetId = db.Find(t.img);
                if (t.assetId >= 0) {
                    std::vector<uint8_t> bytes;
                    if (db.Read(t.assetId, bytes)) t.ok = t.imgData.Load(bytes.data(), bytes.size());
                }
            }
            if (log && !t.ok)
                log("world: tile FAILED %s (img=%s)", full.c_str(), t.img.c_str());
            else if (log && t.imgData.Count())
                log("world: tile %s img=%s frame=%d frames=%zu f0=%ux%u canvas=%ux%u at %d,%d grid=%dx%d walk=%d block=%d",
                    full.c_str(), t.img.c_str(), t.frame, t.imgData.Count(),
                    t.imgData.Frame(0).w, t.imgData.Frame(0).h,
                    t.imgData.Frame(0).cw, t.imgData.Frame(0).ch,
                    (int)t.imgData.Frame(0).x, (int)t.imgData.Frame(0).y,
                    t.gridW, t.gridH, t.gridWalkable, t.gridBlocked);
            tiles_.push_back(std::move(t));
        }
    }
    // [pathgate pos]：每行 "x y"（出/入口坐标）。这个段没有结束标记，不能用 Section()
    {
        size_t at = text.find("[pathgate pos]");
        if (at != std::string::npos) {
            size_t e = text.find('\n', at);
            size_t end = text.size();
            for (size_t k = (e == std::string::npos ? text.size() : e + 1); k < text.size(); ++k) {
                if (text[k] == '[' && (k == 0 || text[k - 1] == '\n')) { end = k; break; }
            }
            std::string blk = text.substr(e == std::string::npos ? text.size() : e + 1,
                                          (end > e ? end - (e + 1) : 0));
            size_t p = 0;
            while (p < blk.size()) {
                size_t le = blk.find('\n', p);
                if (le == std::string::npos) le = blk.size();
                float x = 0, y = 0;
                if (sscanf(blk.c_str() + p, "%f %f", &x, &y) == 2 && (x != 0 || y != 0))
                    pathgates_.push_back({x, y});
                p = le + 1;
            }
            if (log) log("world: pathgates=%zu", pathgates_.size());
        }
    }
    // [animation]
    if (Section(text, "animation", body)) {
        size_t p = 0;
        std::string line;
        while (p < body.size()) {
            size_t e = body.find('\n', p);
            if (e == std::string::npos) e = body.size();
            line = body.substr(p, e - p);
            p = e + 1;
            std::string trimmed = Trim(line);
            if (trimmed.empty() || trimmed.compare(0, 2, "//") == 0) continue;
            size_t q = 0;
            MapObject obj;
            if (!Backtick(line, q, obj.ani)) continue;
            if (!Backtick(line, q, obj.layer)) continue;
            int vals[3] = {0, 0, 0};
            for (int i = 0; i < 3; ++i) {
                while (q < line.size() && (line[q] == ' ' || line[q] == '\t')) ++q;
                vals[i] = atoi(line.c_str() + q);
                while (q < line.size() && (line[q] != ' ' && line[q] != '\t')) ++q;
            }
            obj.x = (float)vals[0];
            obj.y = (float)vals[1];
            obj.rank = RankOf(obj.layer);
            std::string full = dir + obj.ani;
            std::vector<uint8_t> bytes;
            if (pvf.Read(full, bytes) && ParseAni(bytes, obj.anim)) {
                obj.assetId = db.Find(obj.anim.imgPath);
                if (obj.assetId >= 0) {
                    std::vector<uint8_t> imgBytes;
                    if (db.Read(obj.assetId, imgBytes)) obj.imgData.Load(imgBytes.data(), imgBytes.size());
                }
            }
            if (log && obj.imgData.Count() && objects_.size() < 3)
                log("world: obj %s img=%s ver=%u frames=%zu type0=%u comp0=%u", obj.ani.c_str(),
                    obj.anim.imgPath.c_str(), obj.imgData.Version(), obj.imgData.Count(),
                    obj.imgData.Frame(0).type, obj.imgData.Frame(0).comp);
            if (log && (!obj.anim.ok || obj.assetId < 0))
                log("world: ani FAILED %s (ani ok=%d img=%s id=%d)", full.c_str(),
                    obj.anim.ok ? 1 : 0, obj.anim.imgPath.c_str(), obj.assetId);
            objects_.push_back(std::move(obj));
        }
    }
    // [NPC]：图里的 npcIndex + 位置；脚本给 [field animation]
    if (Section(text, "NPC", body)) {
        std::unordered_map<int, std::string> npcList;
        ParseNpcList(pvf.Text("npc/npc.lst"), npcList);
        size_t p = 0;
        while (p < body.size()) {
            size_t e = body.find('\n', p);
            if (e == std::string::npos) e = body.size();
            std::string line = body.substr(p, e - p);
            p = e + 1;
            std::string trimmed = Trim(line);
            if (trimmed.empty() || trimmed.compare(0, 2, "//") == 0) continue;
            int idx = atoi(trimmed.c_str());
            size_t q = line.find('\x60');
            std::string layer = "normal";
            if (q != std::string::npos) {
                size_t q2 = line.find('\x60', q + 1);
                if (q2 != std::string::npos) layer = line.substr(q + 1, q2 - q - 1);
            }
            // 坐标取"最后一个反引号之后"的三个整数：idx 反引号[层]反引号 x y dir
            int vals[3] = {0, 0, 0};
            size_t last = line.rfind('\x60');
            if (last != std::string::npos) sscanf(line.c_str() + last + 1, "%d %d %d", &vals[0], &vals[1], &vals[2]);
            auto it = npcList.find(idx);
            if (it == npcList.end()) continue;
            std::string npcText = pvf.Text("npc/" + it->second);
            if (npcText.empty()) continue;
            size_t fp = npcText.find("[field animation]");
            if (fp == std::string::npos) continue;
            size_t a = npcText.find('\x60', fp);
            size_t b = (a == std::string::npos) ? std::string::npos : npcText.find('\x60', a + 1);
            if (b == std::string::npos) continue;
            std::string animRel = npcText.substr(a + 1, b - a - 1);
            // [field name] <8::field_name_1625> -> npc.chn.str
            std::string npcName;
            {
                size_t nf = npcText.find("[field name]");
                if (nf != std::string::npos) {
                    size_t c1 = npcText.find("::", nf);
                    size_t c2 = (c1 == std::string::npos) ? std::string::npos : npcText.find('>', c1);
                    if (c1 != std::string::npos && c2 != std::string::npos) {
                        std::string key = npcText.substr(c1 + 2, c2 - c1 - 2);
                        while (!key.empty() && (key.back() == ' ' || key.back() == '\t')) key.pop_back();
                        static std::string npcStr;
                        if (npcStr.empty()) npcStr = pvf.Text("npc/npc.chn.str");
                        npcName = GbkToUtf8Npc(LookupStrNpc(npcStr, key));
                    }
                }
            }
            std::vector<std::string> cands = {LowerNpc(animRel), "npc/" + LowerNpc(animRel),
                                              dir + LowerNpc(animRel)};
            MapObject obj;
            obj.layer = layer;
            obj.rank = 4;
            obj.x = (float)vals[0];
            obj.y = (float)vals[1];
            bool loaded = false;
            for (const auto& cand : cands) {
                std::vector<uint8_t> bytes;
                if (!pvf.Read(cand, bytes)) continue;
                if (!ParseAni(bytes, obj.anim)) continue;
                obj.ani = cand;
                obj.assetId = db.Find(obj.anim.imgPath);
                if (obj.assetId < 0) obj.assetId = db.Find("sprite/" + obj.anim.imgPath);
                std::vector<uint8_t> imgBytes;
                if (obj.assetId >= 0 && db.Read(obj.assetId, imgBytes))
                    obj.imgData.Load(imgBytes.data(), imgBytes.size());
                loaded = obj.assetId >= 0;
                break;
            }
            if (log) {
                size_t nf = obj.anim.frames.size();
                int f0 = nf ? obj.anim.frames[0].image : -1;
                size_t imgN = obj.imgData.Count();
                bool have = f0 >= 0 && (size_t)f0 < imgN;
                log("world: npc name=[%s] idx=%d file=%s ani=%s ok=%d at %d,%d frames=%zu img=%zu f0=%d off=%d,%d img0=%ux%u",
                    npcName.c_str(),
                    idx, it->second.c_str(), obj.ani.c_str(), loaded ? 1 : 0, vals[0], vals[1], nf,
                    imgN, f0, nf ? obj.anim.frames[0].offX : 0, nf ? obj.anim.frames[0].offY : 0,
                    have ? obj.imgData.Frame((size_t)f0).w : 0u,
                    have ? obj.imgData.Frame((size_t)f0).h : 0u);
                if (have)
                    log("world: npc   rgba=%zu canvas=%ux%u at %d,%d",
                        obj.imgData.Frame((size_t)f0).rgba.size(),
                        obj.imgData.Frame((size_t)f0).cw, obj.imgData.Frame((size_t)f0).ch,
                        (int)obj.imgData.Frame((size_t)f0).x, (int)obj.imgData.Frame((size_t)f0).y);
            }
            if (loaded) {
                objects_.push_back(std::move(obj));
                NpcInfo info;
                info.x = (float)vals[0];
                info.y = (float)vals[1];
                info.idx = idx;
                info.name = npcName;
                npcs_.push_back(info);
            }
        }
    }
    // [monster]：模板 id + 地图坐标（行：19 1 0 453 244 0 1 1 `[fixed]` `[normal]`）
    if (Section(text, "monster", body)) {
        size_t p = 0;
        while (p < body.size()) {
            size_t e = body.find('\n', p);
            if (e == std::string::npos) e = body.size();
            std::string line = body.substr(p, e - p);
            p = e + 1;
            std::string trimmed = Trim(line);
            if (trimmed.empty() || trimmed.compare(0, 2, "//") == 0) continue;
            MapMonster m;
            int skip1 = 0, skip2 = 0;
            if (sscanf(trimmed.c_str(), "%d %d %d %f %f", &m.id, &skip1, &skip2, &m.x, &m.y) >= 5) {
                monsters_.push_back(m);
                if (log) log("world: monster id=%d at %.0f,%.0f", m.id, m.x, m.y);
            }
        }
    }
    // [virtual movable area]（可走大矩形）
    if (Section(text, "virtual movable area", body)) {
        size_t p = 0;
        while (p < body.size()) {
            size_t e = body.find('\n', p);
            if (e == std::string::npos) e = body.size();
            std::string line = Trim(body.substr(p, e - p));
            p = e + 1;
            float v[4];
            if (sscanf(line.c_str(), "%f %f %f %f", &v[0], &v[1], &v[2], &v[3]) == 4)
                virtualMovable_.push_back({v[0], v[1], v[2], v[3]});
        }
    }
    // [town movable area]
    if (Section(text, "town movable area", body)) {
        size_t p = 0;
        while (p < body.size()) {
            size_t e = body.find('\n', p);
            if (e == std::string::npos) e = body.size();
            std::string line = Trim(body.substr(p, e - p));
            p = e + 1;
            float v[4];
            if (sscanf(line.c_str(), "%f %f %f %f", &v[0], &v[1], &v[2], &v[3]) == 4)
                movable_.push_back({v[0], v[1], v[2], v[3]});
        }
    }
    std::stable_sort(objects_.begin(), objects_.end(),
                     [](const MapObject& a, const MapObject& b) { return a.rank < b.rank; });
    loaded_ = true;
    size_t okTiles = 0, okObjs = 0;
    for (auto& t : tiles_) if (t.ok) ++okTiles;
    for (auto& o : objects_) if (o.anim.ok && o.assetId >= 0 && o.imgData.Count()) ++okObjs;
    if (log)
        log("world: %s tiles=%zu/%zu objects=%zu/%zu movable=%zu virtual=%zu", mapPath.c_str(),
            okTiles, tiles_.size(), okObjs, objects_.size(), movable_.size(),
            virtualMovable_.size());
    return true;
}

// 按时间挑帧（累加 delayMs）
static int PickFrame(const Ani& a, uint32_t t) {
    if (!a.ok || a.frames.empty()) return -1;
    uint64_t total = 0;
    for (const auto& f : a.frames) total += (f.delayMs ? f.delayMs : 40);
    if (total == 0) return 0;
    uint32_t at = (uint32_t)(t % total);
    uint32_t acc = 0;
    for (size_t i = 0; i < a.frames.size(); ++i) {
        acc += (a.frames[i].delayMs ? a.frames[i].delayMs : 40);
        if (at < acc) return (int)i;
    }
    return (int)a.frames.size() - 1;
}

void World::Draw(SpriteRenderer& r, float camX, float camY, uint32_t timeMs,
                 const std::string& mode) {
    if (!loaded_) return;
    // 注意：Elvengard 的 [tile] 全是 ForestOver 覆盖层，真正的路面来自 [animation] 对象。
    // 瓦片语义（.til 的 [pass type] 网格）还没定案前，默认不画，避免遮住场景。
    const bool wantTiles = (mode == "tiles");
    const bool wantObjects = mode.empty() || mode == "objects";
    // 1) 地面图块：按 .til 图块自身尺寸铺满视口（随相机滚动）
    //    .til 是"图案"，.map 的 [tile] 是层列表；没有网格数据时用平铺近似。
    for (auto& t : tiles_) {
        if (!wantTiles) break;
        if (!t.ok || (size_t)t.frame >= t.imgData.Count()) continue;
        const ImgFrame& f = t.imgData.Frame((size_t)t.frame);
        if (f.rgba.empty() || f.w == 0 || f.h == 0) continue;
        IDirect3DTexture9* tex = r.Texture(((uint64_t)(uint32_t)t.assetId << 32) | (uint32_t)t.frame, f);
        if (!tex) continue;
        const float tw = (float)f.w, th = (float)f.h;
        float sx = -fmodf(camX, tw);
        float sy = -fmodf(camY, th);
        if (sx > 0) sx -= tw;
        if (sy > 0) sy -= th;
        for (float y = sy; y < 768.0f; y += th) {
            for (float x = sx; x < 1024.0f; x += tw) {
                SpriteRect d;
                d.x = x;
                d.y = y;
                d.w = tw;
                d.h = th;
                r.Draw(tex, d);
            }
        }
    }
    // 2) 场景对象（.ani）
    for (auto& o : objects_) {
        if (!wantObjects) break;
        int fi = PickFrame(o.anim, timeMs);
        if (fi < 0 || (size_t)fi >= o.anim.frames.size()) continue;
        const AniFrameInfo& af = o.anim.frames[(size_t)fi];
        if (af.image < 0 || (size_t)af.image >= o.imgData.Count()) continue;
        const ImgFrame& f = o.imgData.Frame((size_t)af.image);
        if (f.rgba.empty()) continue;
        IDirect3DTexture9* tex =
            r.Texture(((uint64_t)(uint32_t)o.assetId << 32) | (uint32_t)af.image, f);
        if (!tex) continue;
        SpriteRect d;
        d.x = o.x + af.offX + f.x - camX;
        d.y = o.y + af.offY + f.y - camY;
        d.w = (float)f.w;
        d.h = (float)f.h;
        r.Draw(tex, d);
    }
}