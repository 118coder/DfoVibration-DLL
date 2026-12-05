// ui.cpp — UI 框架实现
#include "ui.h"

#include <cstdio>

void UiRoot::Init(SpriteRenderer* r, TextRenderer* t, const NineKit* kit) {
    m_render = r;
    m_text = t;
    m_kit = kit;
}

void UiRoot::DrawNine(float x, float y, float w, float h, D3DCOLOR tint) {
    if (!m_render || !m_kit || !m_kit->Valid()) return;
    const ImgFrame* k[9];
    for (int i = 0; i < 9; ++i) k[i] = m_kit->parts[i];
    // 边角用原始尺寸，边与中心按目标拉伸
    const float lw = (float)k[0]->w, lh = (float)k[0]->h;   // 11x11
    const float cw = (float)k[4]->w, ch = (float)k[4]->h;   // 12x13 (中心)
    float mx = x + lw, my = y + lh;
    float mw = w - lw - (float)k[2]->w;
    float mh = h - lh - (float)k[6]->h;
    if (mw < 1) mw = 1;
    if (mh < 1) mh = 1;

    auto tex = [&](int i) {
        return m_render->Texture(0x900000000ULL + (uint64_t)i, *k[i]);
    };
    SpriteRect d;

    // 四角
    d = {x, y, lw, lh};                              m_render->Draw(tex(0), d, 0, 0, 1, 1, tint);
    d = {x + w - k[2]->w, y, (float)k[2]->w, lh};    m_render->Draw(tex(2), d, 0, 0, 1, 1, tint);
    d = {x, y + h - k[6]->h, lw, (float)k[6]->h};    m_render->Draw(tex(6), d, 0, 0, 1, 1, tint);
    d = {x + w - k[8]->w, y + h - k[8]->h, (float)k[8]->w, (float)k[8]->h};
    m_render->Draw(tex(8), d, 0, 0, 1, 1, tint);
    // 四边（拉伸）
    d = {mx, y, mw, (float)k[1]->h};                 m_render->Draw(tex(1), d, 0, 0, 1, 1, tint);
    d = {mx, y + h - k[7]->h, mw, (float)k[7]->h};   m_render->Draw(tex(7), d, 0, 0, 1, 1, tint);
    d = {x, my, lw, mh};                             m_render->Draw(tex(3), d, 0, 0, 1, 1, tint);
    d = {x + w - k[5]->w, my, (float)k[5]->w, mh};   m_render->Draw(tex(5), d, 0, 0, 1, 1, tint);
    // 中心
    d = {mx, my, mw, mh};                            m_render->Draw(tex(4), d, 0, 0, 1, 1, tint);
    (void)cw; (void)ch;
}

void UiRoot::SetMouse(float mx, float my, bool down) {
    m_mx = mx;
    m_my = my;
    m_down = down;
}

static void Walk(Control* c, float mx, float my, Control** hit, bool interactiveOnly) {
    if (!c->visible) return;
    for (auto it = c->children.rbegin(); it != c->children.rend(); ++it)
        Walk(*it, mx, my, hit, interactiveOnly);
    if (*hit) return;
    if (c->HitTest(mx, my) && (!interactiveOnly || c->Clickable())) *hit = c;
}

void UiRoot::Update() {
    Control* hit = nullptr;
    for (auto it = m_roots.rbegin(); it != m_roots.rend(); ++it)
        Walk(*it, m_mx, m_my, &hit, true);

    // 悬停状态
    auto setHover = [&](Control* c, bool on) {
        if (auto* b = dynamic_cast<Button*>(c)) b->hover = on;
    };
    for (auto* r : m_roots) {
        std::vector<Control*> stack{r};
        while (!stack.empty()) {
            Control* c = stack.back();
            stack.pop_back();
            for (auto* ch : c->children) stack.push_back(ch);
            setHover(c, c == hit);
        }
    }

    if (m_down && !m_prevDown) {
        m_pressed = hit;
        if (auto* b = dynamic_cast<Button*>(m_pressed)) b->pressed = true;
    }
    if (!m_down && m_prevDown) {
        if (m_pressed && m_pressed == hit) {
            m_pressed->OnClick();
            ++m_clicks;
        }
        if (auto* b = dynamic_cast<Button*>(m_pressed)) b->pressed = false;
        m_pressed = nullptr;
    }
    m_prevDown = m_down;
}

void UiRoot::DrawControl(Control* c) {
    if (!c->visible) return;
    c->Draw(*this);
    for (auto* ch : c->children) DrawControl(ch);
}

void UiRoot::Draw() {
    for (auto* r : m_roots) DrawControl(r);
}

void Control::Draw(UiRoot& ui) { (void)ui; }

void Panel::Draw(UiRoot& ui) {
    if (!visible) return;
    ui.DrawNine(x, y, w, h, 0xFFFFFFFF);
    if (!text.empty() && ui.Text()) {
        float tw = ui.Text()->MeasureText(text);
        ui.Text()->DrawText(x + (w - tw) * 0.5f, y + 26.0f, text, textColor);
    }
}

void Label::Draw(UiRoot& ui) {
    if (!visible || !ui.Text()) return;
    ui.Text()->DrawText(x, y + ui.Text()->PixelSize(), text, textColor);
}

void Button::Draw(UiRoot& ui) {
    if (!visible) return;
    D3DCOLOR tint = 0xFFFFFFFF;
    float dy = 0.0f;
    if (!enabled) tint = D3DCOLOR_ARGB(255, 120, 120, 120);
    else if (pressed) { tint = D3DCOLOR_ARGB(255, 190, 200, 215); dy = 1.0f; }
    else if (hover) tint = D3DCOLOR_ARGB(255, 255, 245, 210);
    ui.DrawNine(x, y + dy, w, h, tint);
    if (!text.empty() && ui.Text()) {
        float tw = ui.Text()->MeasureText(text);
        float px = x + (w - tw) * 0.5f;
        float py = y + dy + (h + ui.Text()->PixelSize()) * 0.5f - 4.0f;
        ui.Text()->DrawText(px, py, text, textColor);
    }
}
