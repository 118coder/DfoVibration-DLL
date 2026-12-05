// text.h — TTF 文本渲染（stb_truetype 光栅化 + 动态字形图集）
#pragma once
#include <windows.h>
#include <d3d9.h>
#include <cstdint>
#include <string>
#include <unordered_map>
#include <vector>

#include "renderer.h"

class TextRenderer {
public:
    bool LoadFont(const std::string& ttfPath, float pixelSize);
    bool Init(SpriteRenderer* renderer, IDirect3DDevice9* dev);

    float DrawText(float x, float baselineY, const std::string& utf8, D3DCOLOR color);
    float MeasureText(const std::string& utf8);
    float LineHeight() const { return m_lineHeight; }
    float PixelSize() const { return m_px; }

private:
    struct Glyph {
        int ax = 0, ay = 0, w = 0, h = 0;   // 图集位置与尺寸
        float xoff = 0, yoff = 0;           // 相对基线的偏移
        float advance = 0;
        bool empty = true;
    };
    Glyph* GetGlyph(uint32_t cp);
    void CommitAtlas();

    SpriteRenderer* m_render = nullptr;
    IDirect3DDevice9* m_dev = nullptr;
    std::vector<uint8_t> m_ttf;
    void* m_info = nullptr;                      // stbtt_fontinfo*
    float m_px = 28.0f;
    float m_scale = 0.0f;
    float m_ascent = 0, m_descent = 0, m_lineHeight = 0;

    // 字形图集
    int m_atlasW = 2048, m_atlasH = 2048;
    std::vector<uint8_t> m_pixels;               // RGBA
    int m_penX = 1, m_penY = 1, m_rowH = 0;
    bool m_dirty = false;
    IDirect3DTexture9* m_tex = nullptr;
    uint64_t m_texKey = 0;

    std::unordered_map<uint32_t, Glyph> m_glyphs;
};

// UTF-8 -> codepoints
std::vector<uint32_t> Utf8ToCodepoints(const std::string& s);
