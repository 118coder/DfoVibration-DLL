// ui.h — 立即模式 UI 框架（控件树 + 命中测试 + 九宫格面板 + 按钮状态机）
#pragma once
#include <windows.h>
#include <d3d9.h>
#include <cstdint>
#include <functional>
#include <string>
#include <vector>

#include "asset.h"
#include "renderer.h"
#include "text.h"

class UiRoot;
struct NineKit {
    // 顺序：TL T TR / L C R / BL B BR（windowcommon.img 帧 0..8）
    const ImgFrame* parts[9] = {nullptr};
    bool Valid() const {
        for (auto* p : parts) if (!p || p->rgba.empty()) return false;
        return true;
    }
};

class Control {
public:
    virtual ~Control() = default;
    float x = 0, y = 0, w = 0, h = 0;
    bool visible = true;
    bool enabled = true;
    std::string text;
    D3DCOLOR textColor = 0xFFFFFFFF;
    float textSize = 20.0f;
    Control* parent = nullptr;
    std::vector<Control*> children;

    void AddChild(Control* c) { c->parent = this; children.push_back(c); }
    bool HitTest(float mx, float my) const {
        return mx >= x && my >= y && mx < x + w && my < y + h;
    }
    virtual void Draw(UiRoot& ui);
    virtual void OnClick() {}
    virtual bool Clickable() const { return false; }
};

class Panel : public Control {
public:
    UiRoot* ui = nullptr;
    void Draw(UiRoot& ui) override;
};

class Label : public Control {
public:
    void Draw(UiRoot& ui) override;
};

class Button : public Control {
public:
    std::function<void()> action;
public:
    bool hover = false, pressed = false;
    bool Clickable() const override { return enabled; }
    void Draw(UiRoot& ui) override;
    void OnClick() override { if (action) action(); }
};

class UiRoot {
public:
    void Init(SpriteRenderer* r, TextRenderer* t, const NineKit* kit);
    void SetMouse(float mx, float my, bool down);
    void Update();                 // 命中测试 / 悬停 / 点击派发
    void Add(Control* c) { m_roots.push_back(c); }
    void Draw();
    void DrawNine(float x, float y, float w, float h, D3DCOLOR tint);
    SpriteRenderer* Renderer() { return m_render; }
    TextRenderer* Text() { return m_text; }
    const NineKit* Kit() { return m_kit; }
    int Clicks() const { return m_clicks; }

private:
    void DrawControl(Control* c);
    SpriteRenderer* m_render = nullptr;
    TextRenderer* m_text = nullptr;
    const NineKit* m_kit = nullptr;
    std::vector<Control*> m_roots;
    float m_mx = -1, m_my = -1;
    bool m_down = false, m_prevDown = false;
    Control* m_pressed = nullptr;
    int m_clicks = 0;
};
