// renderer.cpp — D3D9 精灵渲染实现
#include "renderer.h"

bool SpriteRenderer::Init(IDirect3DDevice9* dev) {
    m_dev = dev;
    if (!m_dev) return false;
    m_dev->SetRenderState(D3DRS_ALPHABLENDENABLE, TRUE);
    m_dev->SetRenderState(D3DRS_SRCBLEND, D3DBLEND_SRCALPHA);
    m_dev->SetRenderState(D3DRS_DESTBLEND, D3DBLEND_INVSRCALPHA);
    m_dev->SetRenderState(D3DRS_LIGHTING, FALSE);
    m_dev->SetRenderState(D3DRS_ZENABLE, FALSE);
    m_dev->SetTextureStageState(0, D3DTSS_COLOROP, D3DTOP_MODULATE);
    m_dev->SetTextureStageState(0, D3DTSS_COLORARG1, D3DTA_TEXTURE);
    m_dev->SetTextureStageState(0, D3DTSS_COLORARG2, D3DTA_DIFFUSE);
    m_dev->SetTextureStageState(0, D3DTSS_ALPHAOP, D3DTOP_MODULATE);
    m_dev->SetTextureStageState(0, D3DTSS_ALPHAARG1, D3DTA_TEXTURE);
    m_dev->SetTextureStageState(0, D3DTSS_ALPHAARG2, D3DTA_DIFFUSE);
    m_dev->SetSamplerState(0, D3DSAMP_MINFILTER, D3DTEXF_POINT);
    m_dev->SetSamplerState(0, D3DSAMP_MAGFILTER, D3DTEXF_POINT);
    m_dev->SetSamplerState(0, D3DSAMP_MIPFILTER, D3DTEXF_NONE);
    return true;
}

void SpriteRenderer::Shutdown() {
    for (auto& kv : m_cache)
        if (kv.second) kv.second->Release();
    m_cache.clear();
    m_verts.clear();
    m_dev = nullptr;
}

IDirect3DTexture9* SpriteRenderer::Texture(uint64_t key, const ImgFrame& f) {
    auto it = m_cache.find(key);
    if (it != m_cache.end()) return it->second;
    if (!m_dev || f.w == 0 || f.h == 0 || f.rgba.empty()) return nullptr;

    IDirect3DTexture9* tex = nullptr;
    if (FAILED(m_dev->CreateTexture(f.w, f.h, 1, 0, D3DFMT_A8R8G8B8,
                                    D3DPOOL_MANAGED, &tex, nullptr)))
        return nullptr;
    D3DLOCKED_RECT lr = {};
    if (FAILED(tex->LockRect(0, &lr, nullptr, 0))) { tex->Release(); return nullptr; }
    for (uint32_t y = 0; y < f.h; ++y) {
        const uint8_t* src = f.rgba.data() + (size_t)y * f.w * 4;
        uint8_t* dst = (uint8_t*)lr.pBits + (size_t)y * lr.Pitch;
        for (uint32_t x = 0; x < f.w; ++x) {
            // 场景（地图/NPC/特效）按这个顺序写是对的
            dst[x * 4 + 0] = src[x * 4 + 2];  // B
            dst[x * 4 + 1] = src[x * 4 + 1];  // G
            dst[x * 4 + 2] = src[x * 4 + 0];  // R
            dst[x * 4 + 3] = src[x * 4 + 3];  // A
        }
    }
    tex->UnlockRect(0);
    m_cache[key] = tex;
    return tex;
}

void SpriteRenderer::Begin() {
    m_verts.clear();
    m_curTex = nullptr;
    m_drawCalls = 0;
    m_quads = 0;
    if (m_dev) m_dev->SetFVF(SPRITE_FVF);
}

void SpriteRenderer::Flush() {
    if (!m_dev || m_verts.empty() || !m_curTex) { m_verts.clear(); return; }
    m_dev->SetTexture(0, m_curTex);
    m_dev->DrawPrimitiveUP(D3DPT_TRIANGLELIST, (UINT)(m_verts.size() / 3),
                           m_verts.data(), SPRITE_VTX_SIZE);
    ++m_drawCalls;
    m_verts.clear();
}

// 实测：顶点色按 AARRGGBB 传进去，屏幕上 R/B 是反的（青色 0xFF00FFFF 画出来是黄色）。
// 所有调用方（文字、色块、精灵染色）都走这里，所以统一交换一次。
static inline D3DCOLOR FixColorOrder(D3DCOLOR c) {
    return (D3DCOLOR)((c & 0xFF00FF00u) | ((c & 0x000000FFu) << 16) | ((c >> 16) & 0x000000FFu));
}

void SpriteRenderer::Draw(IDirect3DTexture9* tex, const SpriteRect& d,
                          float u0, float v0, float u1, float v1, D3DCOLOR color) {
    if (!m_dev || !tex) return;
    color = FixColorOrder(color);
    if (tex != m_curTex) {
        Flush();
        m_curTex = tex;
    }
    const float x0 = d.x - 0.5f, y0 = d.y - 0.5f;
    const float x1 = d.x + d.w - 0.5f, y1 = d.y + d.h - 0.5f;
    m_verts.push_back({x0, y0, 0, 1, color, u0, v0});
    m_verts.push_back({x1, y0, 0, 1, color, u1, v0});
    m_verts.push_back({x1, y1, 0, 1, color, u1, v1});
    m_verts.push_back({x0, y0, 0, 1, color, u0, v0});
    m_verts.push_back({x1, y1, 0, 1, color, u1, v1});
    m_verts.push_back({x0, y1, 0, 1, color, u0, v1});
    ++m_quads;
    if (m_verts.size() >= 6 * 256) Flush();
}

void SpriteRenderer::End() {
    Flush();
    m_curTex = nullptr;
}
