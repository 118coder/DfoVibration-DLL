// asset.cpp — NPK / IMG 实现
#include "asset.h"

#include <windows.h>
#include <io.h>

#include <algorithm>
#include <cstdio>
#include <cstring>

#include <zlib.h>

// ---------------------------------------------------------------- NPK
// 名字密钥：36 字节前缀 + 220 字节 "DNF" 重复（本客户端版本在 dungeon/and/fighter
// 之间各有一个空格，与网上流传的无空格版本不同）
static const std::string& NameKey() {
    static const std::string k = [] {
        std::string s = "puchikon@neople dungeon and fighter ";
        while (s.size() < 256) s += "DNF";
        s.resize(256);
        return s;
    }();
    return k;
}

static std::string DecodeName(const uint8_t* enc) {
    const std::string& key = NameKey();
    std::string out;
    for (int i = 0; i < 256; ++i) {
        char c = (char)(enc[i] ^ (uint8_t)key[i]);
        if (c == 0) break;
        out.push_back(c);
    }
    return out;
}

static std::string Lower(std::string s) {
    for (auto& c : s) c = (char)tolower((unsigned char)c);
    return s;
}

static std::wstring Utf8ToWide(const std::string& s) {
    if (s.empty()) return std::wstring();
    int n = MultiByteToWideChar(CP_UTF8, 0, s.c_str(), (int)s.size(), nullptr, 0);
    std::wstring w((size_t)n, L'\0');
    MultiByteToWideChar(CP_UTF8, 0, s.c_str(), (int)s.size(), &w[0], n);
    return w;
}

bool Npk::Open(const std::string& path) {
    FILE* f = _wfopen(Utf8ToWide(path).c_str(), L"rb");
    if (!f) return false;
    fseek(f, 0, SEEK_END);
    long n = ftell(f);
    fseek(f, 0, SEEK_SET);
    m_data.resize((size_t)n);
    size_t got = fread(m_data.data(), 1, m_data.size(), f);
    fclose(f);
    if (got != m_data.size() || m_data.size() < 0x30) return false;
    if (memcmp(m_data.data(), "NeoplePack_Bill", 15) != 0) return false;

    uint32_t count, data_start, first_size;
    memcpy(&count, m_data.data() + 0x10, 4);
    memcpy(&data_start, m_data.data() + 0x14, 4);
    memcpy(&first_size, m_data.data() + 0x18, 4);
    if (0x1C + (size_t)count * 264 > m_data.size() || count == 0) return false;

    m_entries.clear();
    m_entries.reserve(count);
    uint32_t prev_off = data_start, prev_size = first_size;
    for (uint32_t i = 0; i < count; ++i) {
        size_t rec = 0x1C + (size_t)i * 264;
        if (rec + 264 > m_data.size()) break;
        NpkEntry e;
        e.name = DecodeName(m_data.data() + rec);
        e.off = prev_off;
        e.size = prev_size;
        m_entries.push_back(e);
        memcpy(&prev_off, m_data.data() + rec + 0x100, 4);
        memcpy(&prev_size, m_data.data() + rec + 0x104, 4);
    }
    return !m_entries.empty();
}

int Npk::Find(const std::string& path) const {
    std::string want = Lower(path);
    for (size_t i = 0; i < m_entries.size(); ++i)
        if (Lower(m_entries[i].name) == want) return (int)i;
    for (size_t i = 0; i < m_entries.size(); ++i)
        if (Lower(m_entries[i].name).find(want) != std::string::npos) return (int)i;
    return -1;
}

bool Npk::Read(size_t i, std::vector<uint8_t>& out) const {
    if (i >= m_entries.size()) return false;
    const NpkEntry& e = m_entries[i];
    if ((size_t)e.off + e.size > m_data.size()) return false;
    out.assign(m_data.begin() + e.off, m_data.begin() + e.off + e.size);
    return true;
}

// ---------------------------------------------------------------- IMG
static bool InflateExact(const uint8_t* src, size_t srcLen, size_t expected,
                         std::vector<uint8_t>& out, size_t& consumed) {
    z_stream zs;
    memset(&zs, 0, sizeof(zs));
    if (inflateInit(&zs) != Z_OK) return false;
    out.assign(expected, 0);
    zs.next_in = (Bytef*)src;
    zs.avail_in = (uInt)srcLen;
    zs.next_out = (Bytef*)out.data();
    zs.avail_out = (uInt)expected;
    int r = inflate(&zs, Z_FINISH);
    consumed = (size_t)zs.total_in;
    size_t produced = (size_t)zs.total_out;
    inflateEnd(&zs);
    if (produced < expected) out.resize(produced);
    return r == Z_STREAM_END;
}

// 把原始像素转成 RGBA8888
static void ConvertToRgba(const uint8_t* raw, size_t rawLen, uint32_t type,
                          uint32_t w, uint32_t h, std::vector<uint8_t>& rgba) {
    rgba.assign((size_t)w * h * 4, 0);
    if (type == 0x10) {   // BGRA
        size_t n = std::min(rawLen, (size_t)w * h * 4);
        for (size_t i = 0; i + 3 < n; i += 4) {
            rgba[i + 0] = raw[i + 2];
            rgba[i + 1] = raw[i + 1];
            rgba[i + 2] = raw[i + 0];
            rgba[i + 3] = raw[i + 3];
        }
        return;
    }
    // 16 位：0x0E = ARGB1555，0x0F = ARGB4444
    size_t n = std::min(rawLen / 2, (size_t)w * h);
    for (size_t i = 0; i < n; ++i) {
        uint16_t v = (uint16_t)(raw[i * 2] | (raw[i * 2 + 1] << 8));
        uint8_t a, r, g, b;
        if (type == 0x0E) {
            a = (v & 0x8000) ? 255 : 0;
            // 注意：0x0E 的通道顺序并不是所有图都一样——场景对象按 ARGB1555 解是对的，
            // 角色身体帧（sm_body0000.img）却偏蓝。这条差异还没定案，先按场景正确为准。
            r = (uint8_t)(((v >> 10) & 0x1F) * 255 / 31);
            g = (uint8_t)(((v >> 5) & 0x1F) * 255 / 31);
            b = (uint8_t)((v & 0x1F) * 255 / 31);
        } else {
            a = (uint8_t)(((v >> 12) & 0xF) * 17);
            r = (uint8_t)(((v >> 8) & 0xF) * 17);
            g = (uint8_t)(((v >> 4) & 0xF) * 17);
            b = (uint8_t)((v & 0xF) * 17);
        }
        rgba[i * 4 + 0] = r;
        rgba[i * 4 + 1] = g;
        rgba[i * 4 + 2] = b;
        rgba[i * 4 + 3] = a;
    }
}

bool Img::Load(const uint8_t* d, size_t size) {
    m_frames.clear();
    m_links.clear();
    m_cursor = m_total = 0;
    if (size < 0x20) return false;
    if (memcmp(d, "Neople Img File", 15) != 0 &&
        memcmp(d, "Neople Image File", 16) != 0) return false;

    uint32_t table_size, flag, version, count;
    memcpy(&table_size, d + 0x10, 4);
    memcpy(&flag, d + 0x14, 4);
    memcpy(&version, d + 0x18, 4);
    memcpy(&count, d + 0x1C, 4);
    m_version = version;
    if (d[17] == 'e' && d[16] == 'e') table_size = count * 36;  // 18 字节魔数变体兜底

    size_t table_end = 0x20 + table_size;
    if (table_end > size) return false;

    struct Rec { uint32_t type, comp, w, h, len, x, y, cw, ch; };
    std::vector<Rec> recs(count);
    std::vector<int> kinds(count, -1);   // -1 图像，>=0 链接目标
    size_t p = 0x20;
    for (uint32_t i = 0; i < count; ++i) {
        if (p + 4 > table_end) break;
        uint32_t t;
        memcpy(&t, d + p, 4);
        if (t == 0x11) {
            if (p + 8 > table_end) break;
            int target = 0;
            memcpy(&target, d + p + 4, 4);
            kinds[i] = target;
            p += 8;
        } else {
            if (p + 36 > table_end) break;
            Rec r{};
            memcpy(&r, d + p, 36);
            recs[i] = r;
            kinds[i] = -1;
            p += 36;
        }
    }

    // 像素游标
    size_t cur = table_end;
    m_frames.assign(count, ImgFrame{});
    m_links.assign(count, -1);
    for (uint32_t i = 0; i < count; ++i) {
        if (kinds[i] >= 0) { m_links[i] = kinds[i]; continue; }
        const Rec& r = recs[i];
        ImgFrame f;
        f.type = r.type; f.comp = r.comp; f.w = r.w; f.h = r.h; f.length = r.len;
        f.x = r.x; f.y = r.y; f.cw = r.cw; f.ch = r.ch;
        int bpp = (r.type == 0x10) ? 4 : 2;
        size_t need = (size_t)r.w * r.h * bpp;
        std::vector<uint8_t> raw;
        if (r.comp == 6) {
            size_t win = std::min(size - cur, (size_t)r.len + 8192);
            size_t consumed = 0;
            std::vector<uint8_t> out;
            bool ok = InflateExact(d + cur, win, need, out, consumed);
            raw = out;
            if (ok && consumed) cur += consumed;
            else cur += std::min(need, (size_t)r.len);   // 兜底
        } else {
            size_t n = std::min(need, size - cur);
            raw.assign(d + cur, d + cur + n);
            cur += n;
        }
        ConvertToRgba(raw.data(), raw.size(), r.type, r.w, r.h, f.rgba);
        m_frames[i] = std::move(f);
    }
    m_cursor = cur;
    m_total = size;
    return true;
}

int Img::ResolveLink(size_t i) const {
    if (i >= m_links.size()) return -1;
    int t = m_links[i];
    int guard = 0;
    while (t >= 0 && (size_t)t < m_links.size() && guard++ < 16) {
        if (m_links[t] >= 0) t = m_links[t];
        else return t;
    }
    return -1;
}
