// renderer.h — D3D9 精灵渲染器（纹理缓存 + 合批 + 裁剪 + 顶点颜色）
#pragma once
#include <windows.h>
#include <d3d9.h>
#include <cstdint>
#include <unordered_map>
#include <vector>

#include "asset.h"

struct SpriteRect {
    float x = 0, y = 0, w = 0, h = 0;   // 目标矩形（屏幕像素）
};

struct SpriteVtx { float x, y, z, rhw; D3DCOLOR color; float u, v; };
#define SPRITE_FVF (D3DFVF_XYZRHW | D3DFVF_DIFFUSE | D3DFVF_TEX1)
#define SPRITE_VTX_SIZE (sizeof(SpriteVtx))

class SpriteRenderer {
public:
    bool Init(IDirect3DDevice9* dev);
    void Shutdown();

    // 取（或首次创建）某一帧的纹理
    IDirect3DTexture9* Texture(uint64_t key, const ImgFrame& f);

    // 合批：同一纹理的连续 Draw 会合并成一次 DrawPrimitiveUP
    void Begin();
    void Draw(IDirect3DTexture9* tex, const SpriteRect& dst,
              float u0, float v0, float u1, float v1, D3DCOLOR color = 0xFFFFFFFF);
    void Draw(IDirect3DTexture9* tex, const SpriteRect& dst) {
        Draw(tex, dst, 0.0f, 0.0f, 1.0f, 1.0f, 0xFFFFFFFF);
    }
    void End();

    // 立即提交已排队的几何。改设备状态（scissor/混合）之前必须调用，
    // 否则排队中的顶点会用上新状态（合批是延迟的）。
    void FlushNow() { Flush(); }
    size_t DrawCalls() const { return m_drawCalls; }
    size_t Quads() const { return m_quads; }
    void ResetStats() { m_drawCalls = 0; m_quads = 0; }

private:
    void Flush();

    IDirect3DDevice9* m_dev = nullptr;
    std::unordered_map<uint64_t, IDirect3DTexture9*> m_cache;
    std::vector<SpriteVtx> m_verts;
    IDirect3DTexture9* m_curTex = nullptr;
    size_t m_drawCalls = 0;
    size_t m_quads = 0;
};
