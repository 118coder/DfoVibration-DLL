"""Generate docs/ui-model.md from the nengine export table.

The UI model is only statically knowable through the control classes the engine
exports, plus the (thin) .ui text format.  This script lists every CN* class,
groups the UI-control family, and emits each control's real method set.
"""
from __future__ import annotations
import collections, json, os, re

SRC = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\nengine_exports.txt"
OUT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\docs\ui-model.md"

# classes whose methods describe UI controls (from the inventory)
CONTROLS = ["CNText", "CNTextBox", "CNEdit", "CNRichEdit", "CNComboBox", "CNCheckBox",
            "CNRadioButton", "CNButton", "CNButtonList", "CNTextList", "CNScroll",
            "CNTextScroll", "CNFrame", "CNWindow", "CNWindowEditControl", "CNToolTip",
            "CNNumberSet", "CNCharSet", "CNSlider", "CNHSlider", "CNVSlider"]

TEXTURES = ["CND3DTexture8", "CND3DTexture16", "CND3DTexture1555", "CND3DTexture4444",
            "CND3DTexture32", "CND3DBaseTexture", "CND3DBaseImage", "CND3DBaseImage32",
            "CND3DImageSurface32"]


def load():
    rows = []
    for line in open(SRC, encoding="utf-8", errors="replace"):
        p = line.rstrip("\n").split("\t")
        if len(p) >= 2 and p[0].startswith("0x"):
            rows.append((int(p[0], 16), p[1].strip()))
    classes = collections.defaultdict(list)
    for rva, sym in rows:
        m = re.match(r"^\?([^@]+)@(CN[A-Za-z0-9_]+)@nengine@@", sym)
        if m:
            classes[m.group(2)].append((rva, m.group(1)))
    return rows, classes


def main():
    rows, classes = load()
    ui = {c: classes.get(c, []) for c in CONTROLS}
    tex = {c: classes.get(c, []) for c in TEXTURES}

    L = [
        "# UI 模型（控件类与布局）",
        "",
        "> 由 `tools/gen_ui_model.py` 从 `nengine.dll` 导出表生成。",
        "> 结论先说：**DNF 的 UI 大部分不是数据驱动**——`.ui` 文本只有 45 个、极简；",
        "> 真正的 UI 结构在引擎的控件类里（下面这张表就是它的全部能力）。",
        "",
        "---",
        "",
        "## 1. 为什么 UI 不能靠 `.ui` 文件还原",
        "",
        "| 事实 | 数字 |",
        "|---|---|",
        "| `.ui` 文件数 | **45** 个 |",
        "| `.ui` 总字节 | 153,644 B |",
        "| 最短的 `.ui` | 90 B；还有 **0 字节**的空文件 |",
        "",
        "`.ui` 的内容形如 `[ui controls]` + 反引号包住的控件名 + 若干数字，",
        "只是**控件清单**，没有绝对坐标、没有样式、没有事件绑定。",
        "",
        "> 所以「UI 布局」在客户端里的真实来源是：**代码按控件类逐层创建并摆放**。",
        "> 要复刻 UI，必须照抄控件类的行为契约，而不是指望数据文件。",
        "",
        "---",
        "",
        "## 2. 控件类清单（引擎导出的真实能力）",
        "",
    ]
    total_ui = sum(len(v) for v in ui.values())
    L += [
        f"引擎共导出 **84 个 `CN*` 类**，其中控件类 **{len(CONTROLS)} 个 / {total_ui} 个方法**；",
        "另有基类 `IControl`（95 个方法）与静态状态 `IControlState`（33 个），",
        "见 [`engine-model.md`](engine-model.md) §5。",
        "",
        "| 控件类 | 方法数 | 推断用途（由方法名） |",
        "|---|---|---|",
    ]
    gloss = {
        "CNText": "纯文本绘制", "CNTextBox": "多行文本框", "CNEdit": "单行输入框",
        "CNRichEdit": "富文本编辑", "CNComboBox": "下拉框", "CNCheckBox": "复选框",
        "CNRadioButton": "单选按钮", "CNButton": "按钮", "CNButtonList": "按钮列表",
        "CNTextList": "文本列表", "CNScroll": "滚动条容器", "CNTextScroll": "文本滚动",
        "CNFrame": "边框/窗框", "CNWindow": "窗口", "CNWindowEditControl": "窗口内编辑控件",
        "CNToolTip": "悬浮提示", "CNNumberSet": "数字显示（字体切片）",
        "CNCharSet": "字符集（字体切片）", "CNSlider": "滑块基类",
        "CNHSlider": "水平滑块", "CNVSlider": "垂直滑块",
    }
    for c in sorted(ui, key=lambda x: -len(ui[x])):
        L.append(f"| `{c}` | {len(ui[c])} | {gloss.get(c,'')} |")
    L += ["", "---", "", "## 3. 各控件的方法集（demangled）", ""]
    for c in sorted(ui, key=lambda x: -len(ui[x])):
        ms = sorted({m for _, m in ui[c]})
        L += [f"### `{c}`（{len(ms)} 个不同方法）", "",
              "```", "  ".join(ms), "```", ""]

    L += [
        "---",
        "",
        "## 4. 纹理类 ≈ IMG 像素格式的枚举",
        "",
        "引擎为每种像素格式单独导出了一个类，这正好对应 IMG 记录的 `type` 字段：",
        "",
        "| 引擎类 | 方法数 | 对应 IMG `type` | 像素格式 |",
        "|---|---|---|---|",
        "| `CND3DTexture1555` | 7 | `0x0E` | ARGB1555（2 B/px） |",
        "| `CND3DTexture4444` | 7 | `0x0F` | ARGB4444（2 B/px） |",
        "| `CND3DTexture32` | 11 | `0x10` | ARGB8888（4 B/px，BGRA） |",
        "| `CND3DTexture16` | 6 | — | 16 位索引色 |",
        "| `CND3DTexture8` | 10 | — | 8 位索引色 |",
        "",
        "`CND3DTexture*` 的公共方法集：",
        "",
        "```",
        "  ".join(sorted({m for c in ("CND3DTexture8", "CND3DTexture1555", "CND3DTexture32")
                        for _, m in tex.get(c, [])})),
        "```",
        "",
        "> IMG 侧的 `type = 8`（引擎接受、数据未用，见 `formats.md` §2.3.1）",
        "> 很可能就是 8 位索引色，故没有对应的 `0x0E/0x0F/0x10` 三兄弟命名。",
        "",
        "---",
        "",
        "## 5. 复刻 UI 的最小路径",
        "",
        "1. 实现 `IControl` 的契约（位置/尺寸/标题/字体/目标图/五类焦点/点击悬停拖拽）；",
        "2. 按 §2 的清单实现控件类，每个控件只需覆盖它的差异部分；",
        "3. 布局参数**硬编码在场景代码里**，没有数据文件可抄——需要按截图逐屏还原；",
        "4. 字体是切片式的：`CNCharSet` / `CNNumberSet` 用一张图集 + 字符索引，",
        "   不是矢量字体（`IFont` 另有一套 `LoadFont/MakeFont`）。",
        "",
        "### 5.1 未解",
        "",
        "| 项 | 状态 |",
        "|---|---|",
        "| 控件的实际坐标/尺寸数据 | ❌ 在代码里，无数据文件 |",
        "| 控件的层级与绘制顺序 | ⚠️ 有 `AddControl`/`GetControlList`，但顺序规则未实证 |",
        "| 事件绑定（点击 → 动作） | ❌ 代码内联 |",
    ]
    # fix stray quote artefacts
    L = [x.replace('"', '"') for x in L]
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    print(f"controls={len(CONTROLS)} methods={total_ui} -> {OUT}")


main()
