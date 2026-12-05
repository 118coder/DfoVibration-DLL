# UI 模型（控件类与布局）

> 由 `tools/gen_ui_model.py` 从 `nengine.dll` 导出表生成。
> 结论先说：**DNF 的 UI 大部分不是数据驱动**——`.ui` 文本只有 45 个、极简；
> 真正的 UI 结构在引擎的控件类里（下面这张表就是它的全部能力）。

---

## 1. 为什么 UI 不能靠 `.ui` 文件还原

| 事实 | 数字 |
|---|---|
| `.ui` 文件数 | **45** 个 |
| `.ui` 总字节 | 153,644 B |
| 最短的 `.ui` | 90 B；还有 **0 字节**的空文件 |

`.ui` 的内容形如 `[ui controls]` + 反引号包住的控件名 + 若干数字，
只是**控件清单**，没有绝对坐标、没有样式、没有事件绑定。

> 所以「UI 布局」在客户端里的真实来源是：**代码按控件类逐层创建并摆放**。
> 要复刻 UI，必须照抄控件类的行为契约，而不是指望数据文件。

---

## 2. 控件类清单（引擎导出的真实能力）

引擎共导出 **84 个 `CN*` 类**，其中控件类 **21 个 / 263 个方法**；
另有基类 `IControl`（95 个方法）与静态状态 `IControlState`（33 个），
见 [`engine-model.md`](engine-model.md) §5。

| 控件类 | 方法数 | 推断用途（由方法名） |
|---|---|---|
| `CNText` | 47 | 纯文本绘制 |
| `CNTextBox` | 35 | 多行文本框 |
| `CNEdit` | 23 | 单行输入框 |
| `CNToolTip` | 18 | 悬浮提示 |
| `CNComboBox` | 14 | 下拉框 |
| `CNNumberSet` | 14 | 数字显示（字体切片） |
| `CNRichEdit` | 10 | 富文本编辑 |
| `CNButton` | 10 | 按钮 |
| `CNCheckBox` | 9 | 复选框 |
| `CNWindowEditControl` | 9 | 窗口内编辑控件 |
| `CNCharSet` | 9 | 字符集（字体切片） |
| `CNSlider` | 9 | 滑块基类 |
| `CNRadioButton` | 8 | 单选按钮 |
| `CNButtonList` | 8 | 按钮列表 |
| `CNTextList` | 8 | 文本列表 |
| `CNScroll` | 8 | 滚动条容器 |
| `CNFrame` | 6 | 边框/窗框 |
| `CNWindow` | 6 | 窗口 |
| `CNTextScroll` | 4 | 文本滚动 |
| `CNHSlider` | 4 | 水平滑块 |
| `CNVSlider` | 4 | 垂直滑块 |

---

## 3. 各控件的方法集（demangled）

### `CNText`（46 个不同方法）

```
Add  AddExtra  AddText  Clear  ClearData  Create  Delete  Destroy  Flush  GetColor  GetDisplayLine  GetDisplayWidth  GetFont  GetImage  GetIndentLength  GetOutlineColor  GetRow  GetShadowColor  GetStartLine  GetText  GetTextElement  GetTextGap  GetXPos  GetYPos  IsBold  IsOutline  IsShadow  IsVisible  Modify  Proc  Refresh  SetBold  SetColor  SetDisplayLine  SetFont  SetImage  SetIndentLength  SetOutline  SetOutlineColor  SetPos  SetShadow  SetShadowColor  SetSort  SetStartLine  SetTextGap  SetVisible
```

### `CNTextBox`（35 个不同方法）

```
Add  Clear  ConcreteDraw  ConcreteProc  Create  Delete  Destroy  GetColor  GetColumnCount  GetData  GetDisplayLine  GetIndentLength  GetOutlineColor  GetRow  GetShadowColor  GetStartLine  GetText  GetTextGap  IsBold  IsOutline  IsShadow  Refresh  SetBold  SetColor  SetDisplayLine  SetFont  SetIndentLength  SetOutline  SetOutlineColor  SetShadow  SetShadowColor  SetSort  SetStartLine  SetTargetImage  SetTextGap
```

### `CNEdit`（23 个不同方法）

```
ArrowKey  BackSpace  Clear  ConcreteDraw  ConcreteProc  Create  DeleteKey  Destroy  Empty  GetColor  GetData  GetDefaultData  GetDisplayWidth  GetLength  GetString  IsChanged  IsEmpty  IsEnter  PageProc  SetColor  SetData  SetDefaultData  SetDisplayWidth
```

### `CNToolTip`（18 个不同方法）

```
Clear  Create  Destroy  DetermineToolTipPos  DrawToolTip  GetAlphaCount  GetCNTextInstance  GetMaxAlpha  GetRegisteredControl  GetWaitTime  IsEnable  MakeToolTipImage  Proc  RegisterToolTip  SetAlphaCount  SetEnable  SetMaxAlpha  SetWaitTime
```

### `CNComboBox`（14 个不同方法）

```
AddItem  Clear  ConcreteDraw  ConcreteProc  Create  Destroy  GetItemButton  GetItemList  GetListDownButton  GetListTitleButton  GetMaxItem  GetValue  SetDefaultCaption  SetValue
```

### `CNNumberSet`（14 个不同方法）

```
AnalysisNumber  Clear  Create  Destroy  Draw  DrawEffect  GetSort  GetWidth  GetWidthGap  IsZeroFill  SetResource  SetSort  SetWidthGap  SetZeroFill
```

### `CNRichEdit`（10 个不同方法）

```
CleanUp  ConcreteDraw  ConcreteProc  Create  Destroy  GetColor  GetDisplayLength  IsEnter  SetColor  SetDisplayLength
```

### `CNButton`（10 个不同方法）

```
Clear  ConcreteDraw  ConcreteProc  Create  Destroy  GetDisableImage  GetDownImage  GetOverImage  GetUpImage  SetResource
```

### `CNCheckBox`（9 个不同方法）

```
Check  Clear  ConcreteDraw  ConcreteProc  Create  Destroy  Flip  IsCheck  Uncheck
```

### `CNWindowEditControl`（9 个不同方法）

```
AddRef  CleanUp  Create  Destroy  GetObjectA  GetWindowHandle  Release  m_nRef  m_pObject
```

### `CNCharSet`（9 个不同方法）

```
CleanUp  Create  Destroy  Draw  DrawEffect  GetSort  GetWidthGap  SetSort  SetWidthGap
```

### `CNSlider`（9 个不同方法）

```
Clear  Create  Destroy  GetMax  GetValue  IsDragableThumb  SetDragableThumb  SetResource  SetValue
```

### `CNRadioButton`（8 个不同方法）

```
Clear  ConcreteDraw  ConcreteProc  Create  Destroy  GetValue  IsChanged  SetValue
```

### `CNButtonList`（8 个不同方法）

```
Add  Clear  ConcreteDraw  ConcreteProc  Create  Destroy  Get  GetMaxButton
```

### `CNTextList`（8 个不同方法）

```
Add  Clear  Create  Delete  Destroy  Flush  IsVisible  SetVisible
```

### `CNScroll`（8 个不同方法）

```
Clear  ConcreteProc  Destroy  DragThumb  GetMax  GetValue  SetMax  SetValue
```

### `CNFrame`（6 个不同方法）

```
Clear  ConcreteDraw  ConcreteProc  Create  Destroy  SetResource
```

### `CNWindow`（6 个不同方法）

```
Clear  ConcreteDraw  ConcreteProc  Create  Destroy  SetResource
```

### `CNTextScroll`（4 个不同方法）

```
Add  Clear  Create  Destroy
```

### `CNHSlider`（4 个不同方法）

```
ConcreteDraw  ConcreteProc  DragThumb  SetMax
```

### `CNVSlider`（4 个不同方法）

```
ConcreteDraw  ConcreteProc  DragThumb  SetMax
```

---

## 4. 纹理类 ≈ IMG 像素格式的枚举

引擎为每种像素格式单独导出了一个类，这正好对应 IMG 记录的 `type` 字段：

| 引擎类 | 方法数 | 对应 IMG `type` | 像素格式 |
|---|---|---|---|
| `CND3DTexture1555` | 7 | `0x0E` | ARGB1555（2 B/px） |
| `CND3DTexture4444` | 7 | `0x0F` | ARGB4444（2 B/px） |
| `CND3DTexture32` | 11 | `0x10` | ARGB8888（4 B/px，BGRA） |
| `CND3DTexture16` | 6 | — | 16 位索引色 |
| `CND3DTexture8` | 10 | — | 8 位索引色 |

`CND3DTexture*` 的公共方法集：

```
CalcuatePersistSize  ClearData  Create  DrawHLine  DrawVLine  GetPixel  Load  LoadMem  MakeScanLine  PutPixel  Save  SetTransparentColor
```

> IMG 侧的 `type = 8`（引擎接受、数据未用，见 `formats.md` §2.3.1）
> 很可能就是 8 位索引色，故没有对应的 `0x0E/0x0F/0x10` 三兄弟命名。

---

## 5. 复刻 UI 的最小路径

1. 实现 `IControl` 的契约（位置/尺寸/标题/字体/目标图/五类焦点/点击悬停拖拽）；
2. 按 §2 的清单实现控件类，每个控件只需覆盖它的差异部分；
3. 布局参数**硬编码在场景代码里**，没有数据文件可抄——需要按截图逐屏还原；
4. 字体是切片式的：`CNCharSet` / `CNNumberSet` 用一张图集 + 字符索引，
   不是矢量字体（`IFont` 另有一套 `LoadFont/MakeFont`）。

### 5.1 未解

| 项 | 状态 |
|---|---|
| 控件的实际坐标/尺寸数据 | ❌ 在代码里，无数据文件 |
| 控件的层级与绘制顺序 | ⚠️ 有 `AddControl`/`GetControlList`，但顺序规则未实证 |
| 事件绑定（点击 → 动作） | ❌ 代码内联 |