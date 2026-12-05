// text.cpp — TTF 文本渲染实现
#include "text.h"

#include <cstdio>
#include <cstring>

#define STB_TRUETYPE_IMPLEMENTATION
#include "stb_truetype.h"

std::vector<uint32_t> Utf8ToCodepoints(const std::string& s) {
    std::vector<uint32_t> out;
    size_t i = 0;
    while (i < s.size()) {
        unsigned char c = (unsigned char)s[i];
        uint32_t cp = 0;
        int extra = 0;
        if (c < 0x80) { cp = c; extra = 0; }
        else if ((c & 0xE0) == 0xC0) { cp = c & 0x1F; extra = 1; }
        else if ((c & 0xF0) == 0xE0) { cp = c & 0x0F; extra = 2; }
        else if ((c & 0xF8) == 0xF0) { cp = c & 0x07; extra = 3; }
        else { ++i; continue; }
        if (i + extra >= s.size()) break;
        for (int k = 1; k <= extra; ++k) cp = (cp << 6) | ((unsigned char)s[i + k] & 0x3F);
        out.push_back(cp);
        i += (size_t)extra + 1;
    }
    return out;
}

static std::string WideToUtf8Path(const std::string& utf8) { return utf8; }

bool TextRenderer::LoadFont(const std::string& ttfPath, float pixelSize) {
    FILE* f = _wfopen([](const std::string& s) {
        int n = MultiByteToWideChar(CP_UTF8, 0, s.c_str(), (int)s.size(), nullptr, 0);
        std::wstring w((size_t)n, L'\0');
        MultiByteToWideChar(CP_UTF8, 0, s.c_str(), (int)s.size(), &w[0], n);
        return w;
    }(ttfPath).c_str(), L"rb");
    if (!f) return false;
    fseek(f, 0, SEEK_END);
    long n = ftell(f);
    fseek(f, 0, SEEK_SET);
    m_ttf.resize((size_t)n);
    size_t got = fread(m_ttf.data(), 1, m_ttf.size(), f);
    fclose(f);
    if (got != m_ttf.size()) return false;

    stbtt_fontinfo* info = new stbtt_fontinfo();
    int off = stbtt_GetFontOffsetForIndex(m_ttf.data(), 0);
    if (!stbtt_InitFont(info, m_ttf.data(), off)) { delete info; return false; }
    m_info = info;
    m_px = pixelSize;
    m_scale = stbtt_ScaleForPixelHeight(info, pixelSize);
    int a, d, g;
    stbtt_GetFontVMetrics(info, &a, &d, &g);
    m_ascent = a * m_scale;
    m_descent = d * m_scale;
    m_lineHeight = (a - d + g) * m_scale;
    return true;
}

bool TextRenderer::Init(SpriteRenderer* renderer, IDirect3DDevice9* dev) {
    m_render = renderer;
    m_dev = dev;
    m_pixels.assign((size_t)m_atlasW * m_atlasH * 4, 0);
    m_penX = 1;
    m_penY = 1;
    m_rowH = 0;
    m_dirty = true;
    return true;
}

void TextRenderer::CommitAtlas() {
    if (!m_dev || !m_dirty) return;
    if (!m_tex) {
        if (FAILED(m_dev->CreateTexture(m_atlasW, m_atlasH, 1, 0, D3DFMT_A8R8G8B8,
                                        D3DPOOL_MANAGED, &m_tex, nullptr)))
            return;
    }
    D3DLOCKED_RECT lr = {};
    if (FAILED(m_tex->LockRect(0, &lr, nullptr, 0))) return;
    for (int y = 0; y < m_atlasH; ++y) {
        const uint8_t* src = m_pixels.data() + (size_t)y * m_atlasW * 4;
        memcpy((uint8_t*)lr.pBits + (size_t)y * lr.Pitch, src, (size_t)m_atlasW * 4);
    }
    m_tex->UnlockRect(0);
    m_dirty = false;
}

TextRenderer::Glyph* TextRenderer::GetGlyph(uint32_t cp) {
    auto it = m_glyphs.find(cp);
    if (it != m_glyphs.end()) return &it->second;
    if (!m_info) return nullptr;
    stbtt_fontinfo* info = (stbtt_fontinfo*)m_info;

    int w = 0, h = 0, xoff = 0, yoff = 0;
    unsigned char* bmp = stbtt_GetCodepointBitmap(info, m_scale, m_scale, (int)cp,
                                                  &w, &h, &xoff, &yoff);
    int adv = 0, lsb = 0;
    stbtt_GetCodepointHMetrics(info, (int)cp, &adv, &lsb);

    Glyph g;
    g.xoff = (float)xoff;
    g.yoff = (float)yoff;
    g.advance = adv * m_scale;
    g.empty = (w <= 0 || h <= 0);

    if (!g.empty) {
        if (m_penX + w + 1 >= m_atlasW) {          // 换行
            m_penX = 1;
            m_penY += m_rowH + 1;
            m_rowH = 0;
        }
        if (m_penY + h + 1 >= m_atlasH) {
            // 图集满：**不要清空**——清空会让本帧已经提交到批次里的字形坐标失效
            // （以前就是这样导致"文字时有时无"）。满了就这个字形不画，保留旧字形。
            g.empty = true;
        }
        if (g.empty) { stbtt_FreeBitmap(bmp, nullptr); auto ins0 = m_glyphs.emplace(cp, g); return &ins0.first->second; }
        g.ax = m_penX; g.ay = m_penY; g.w = w; g.h = h;
        for (int y = 0; y < h; ++y) {
            const unsigned char* src = bmp + (size_t)y * w;
            uint8_t* dst = m_pixels.data() + ((size_t)(m_penY + y) * m_atlasW + m_penX) * 4;
            for (int x = 0; x < w; ++x) {
                uint8_t a = src[x];
                dst[x * 4 + 0] = 255;
                dst[x * 4 + 1] = 255;
                dst[x * 4 + 2] = 255;
                dst[x * 4 + 3] = a;
            }
        }
        m_penX += w + 1;
        if (h > m_rowH) m_rowH = h;
        m_dirty = true;
    }
    stbtt_FreeBitmap(bmp, nullptr);
    auto ins = m_glyphs.emplace(cp, g);
    return &ins.first->second;
}

float TextRenderer::MeasureText(const std::string& utf8) {
    float w = 0;
    for (uint32_t cp : Utf8ToCodepoints(utf8)) {
        Glyph* g = GetGlyph(cp);
        if (g) w += g->advance;
    }
    return w;
}

float TextRenderer::DrawText(float x, float baselineY, const std::string& utf8, D3DCOLOR color) {
    if (!m_render || !m_info) return x;
    float penX = x;
    for (uint32_t cp : Utf8ToCodepoints(utf8)) {
        Glyph* g = GetGlyph(cp);
        if (!g) continue;
        if (cp == '\n') { penX = x; baselineY += m_lineHeight; continue; }
        if (!g->empty)
            CommitAtlas();     // 有新字形就上传一次（静态文本只上传一次）
        if (g->w > 0 && g->h > 0 && m_tex) {
            SpriteRect d;
            d.x = penX + g->xoff;
            d.y = baselineY + g->yoff;
            d.w = (float)g->w;
            d.h = (float)g->h;
            float u0 = (float)g->ax / m_atlasW;
            float v0 = (float)g->ay / m_atlasH;
            float u1 = (float)(g->ax + g->w) / m_atlasW;
            float v1 = (float)(g->ay + g->h) / m_atlasH;
            m_render->Draw(m_tex, d, u0, v0, u1, v1, color);
        }
        penX += g->advance;
    }
    return penX;
}
