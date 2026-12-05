// asset.h — NPK 归档 + IMG 精灵解码（M1 资源层）
#pragma once
#include <cstdint>
#include <string>
#include <vector>

struct NpkEntry {
    std::string name;
    uint32_t off = 0;
    uint32_t size = 0;
};

class Npk {
public:
    bool Open(const std::string& path);
    size_t Count() const { return m_entries.size(); }
    const NpkEntry& Entry(size_t i) const { return m_entries[i]; }
    int Find(const std::string& path) const;          // 大小写不敏感
    bool Read(size_t i, std::vector<uint8_t>& out) const;
    const uint8_t* Data() const { return m_data.data(); }

private:
    std::vector<uint8_t> m_data;
    std::vector<NpkEntry> m_entries;
};

struct ImgFrame {
    uint32_t type = 0, comp = 0, w = 0, h = 0, length = 0;
    uint32_t x = 0, y = 0, cw = 0, ch = 0;
    std::vector<uint8_t> rgba;   // 解码后的 RGBA8888，长度 = w*h*4
};

class Img {
public:
    bool Load(const uint8_t* data, size_t size);
    size_t Count() const { return m_frames.size(); }
    const ImgFrame& Frame(size_t i) const { return m_frames[i]; }
    int ResolveLink(size_t i) const;                  // 0x11 链接 -> 目标帧
    uint32_t Version() const { return m_version; }
    size_t Cursor() const { return m_cursor; }
    size_t Total() const { return m_total; }
    bool EofOk() const { return m_cursor == m_total; }

private:
    std::vector<ImgFrame> m_frames;   // 只存图像帧，按原索引对齐（链接位为空）
    std::vector<int> m_links;         // 与 m_frames 同长：-1 = 图像，>=0 = 链接目标
    size_t m_cursor = 0, m_total = 0;
    uint32_t m_version = 0;
};
