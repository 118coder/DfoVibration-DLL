# 引擎模型（`nengine.dll` 的子系统与行为边界）

> 全部结论来自 `nengine.dll` 的**导出表**（2,145 个符号 / 312 个类 / 27 个接口）。
> 导出符号给出的是**接口契约**：子系统划分、能力范围、成员方法语义。
> 它**不能**给出数值公式、混合模式的具体数学、渲染顺序——那些在函数体里，
> 见 §7 的边界说明。
>
> 生成工具：`tools/engine_interfaces.py`，产物 `out/engine_model/interfaces.json`。

---

## 1. 子系统总览

| 子系统 | 接口 | 方法数 | 职责（由方法名推断） |
|---|---|---|---|
| 应用内核 | `IEngine` | 47 | 窗口、尺寸、主循环、子系统工厂、网络、命令行 |
| 图形设备 | `IGraphicSystem` | 31 | Flip、渲染状态、Gamma、全屏、包图像 |
| 图像画布 | `IImage` | 75 | 加载/内存加载、取 DC/像素、裁剪、画线/框/圆/饼/文字 |
| 粒子 | `IParticle` | 53 | 重力/加速度/生命/透明度/角度/拉伸/生成周期 |
| UI 控件 | `IControl` | 95 | 增删控件、标题、焦点/悬停/点击/拖拽、复选框/下拉/单选/编辑 |
| 控件状态 | `IControlState` | 33 | 全局焦点、字体、默认音效等静态状态 |
| 输入 | `IInput` | 22 | 键位映射、摇杆轴、按键状态 |
| 鼠标 | `IMouse` | 23 | 位置、左右键、回调 |
| 键盘 | `IKeyboard` | 9 | 键状态、回调 |
| 字体 | `IFont` | 22 | 加载/制作字体、格式化绘制、行数统计 |
| 字体系统 | `IFontSystem` | 14 | 字体对象的生命周期 |
| 声音系统 | `ISoundSystem` | 24 | 音量、静音、播放/停止、采样率 |
| 声音 | `ISound` | 14 | 播放、循环、释放、音效标签 |
| 音效标签 | `ISoundTag` | 9 | 曲名/作者等元数据 |
| 网络 | `ISocket` | 29 | 连接、读写缓冲、Peek、消息泵 |
| **AI 状态机** | `IFsm` | 10 | **AddState / Transition / Update** |
| 状态 | `IFsmState` | 7 | 单个状态 |
| IME | `IIme` | 29 | 输入法组字缓冲 |
| 线程 | `IThread` | 10 | 创建/挂起/恢复 |
| 定时器 | `ITimer` | 9 | — |

---

## 2. 应用内核 `IEngine`

```text
Create / ConcreteCreate / Destroy / ConcreteDestroy / CleanUp
MainProc / EndProc / EngineMessageProc          ← 主循环与消息泵
GetWindowHandle / GetInstanceHandle / GetName
GetWidth / SetWidth / GetHeight / SetHeight / SetPos / SetSize
GetXPos / GetYPos / GetCaption / Minimize / SetActive / GetActive
GetProcess / SetProcess                          ← 当前 IProcess
GetNetwork / SetNetwork                          ← ISocket
GetCommandLineA / SetCommandLine
GetSleepDelay / SetSleepDelay
Create|Destroy FontSystem / GraphicSystem / InputSystem / SoundSystem
```

即：**引擎 = 一个窗口 + 一个消息循环 + 四个子系统（字体/图形/输入/声音）+ 一个网络对象 + 一个当前 Process**。
`IProcess` 是状态/场景的抽象。

---

## 3. 图形栈

### 3.1 `IGraphicSystem`（设备层）

```text
Flip                                             ← 双缓冲交换
Get|SetRenderState                               ← D3D8 渲染状态
Get|SetTextureStageState                         ← 纹理级状态（混合模式在这里）
SwitchScreenMode / IsFullScreen / SetDialogBoxMode
GetDepth / GetColorType / GetGamma / SetGamma
GetWidth / GetHeight / SetPos
InitialPackageImage / ReleasePackageImage        ← 与 ImagePacks 的挂接点
IsUsingPackageData / DestroyImage / DestroyAllImage
```

`InitialPackageImage` 说明引擎**原生支持"包内图像"**——这正是 NPK 里
`ImagePacks*.NPK` 的挂载方式。

### 3.2 `IImage`（画布层）

```text
Load / LoadMem / Initialize / Create / Destroy
Lock / IsLock / GetData / ClearData / CalcuatePersistSize
GetDC / GetPixel / GetScanLine
GetWidth / GetHeight / GetVirtualImageWidth / GetVirtualImageHeight
GetClipRect / BasicClipping / BasicPointClipping
DrawLine / DrawHLine / DrawVLine / DrawBox / DrawBar / DrawCircle / DrawPie
DrawTextA
GetImage / GetImageRST / GetEffectImage / GetGrayImage / GetOpaqueImage
GetTransparentColor / GetReviceX / GetReviceY
```

即图像对象既可**当纹理画**（`GetImage` 交给设备层），也可**当画布画**
（直接画线/框/文字），还有特效副本（灰度/不透明/特效）。

`GetReviceX/GetReviceY`（翻转轴心）与 IMG 里的轴心数据对应。

---

## 4. 粒子系统 `IParticle`

```text
CreateParticle / CleanUpParticle / Proc / Release
Get|Set: XPos YPos Width Height
        Accel Gravity Power Weight
        Life LifeVariation
        Alpha Angle AngleVariation
        Rotate StretchX StretchY InitStretch
        CreatePeriod MaxNum Effect Data
```

参数成对出现 **基础值 + Variation（随机扰动）**——这是典型的粒子发射器设计。
`CreatePeriod` / `MaxNum` 控制发射节奏与上限。

DNF 的 `.ptl` 脚本（2,762 个）就是这套参数的序列化。

---

## 5. UI 与输入

### 5.1 `IControl`（95 个方法，最重的接口）

```text
Create / ConcreteDraw / ConcreteProc / Destroy
AddControl / DeleteControl / DeleteAllControl / GetControlList / GetInstanceNum
GetControlSize / GetWidth / GetHeight / GetXPos / GetYPos
GetCaption / GetCaptionXPos / GetCaptionYPos / GetCaptionColor / Bolder
Get|Set Font / TargetImage / AppendDraw
状态: GetFocus / GetOver / GetClick / GetRClick / GetDrag / GetWindowFocus
      GetCheckBoxFocus / GetComboFocus / GetRadioFocus / GetEditFocus
GetFocusInstanceParent / GetAutoMouseCheckReset
GetDefaultClickSound / GetDefaultOverSound
```

控件模型是**立即模式 UI 的经典结构**：位置+尺寸+标题+字体+目标图+一组
交互状态。焦点被拆成 CheckBox / Combo / Radio / Edit / Window 五类。

### 5.2 `IInput` / `IMouse` / `IKeyboard`

```text
IInput: SetKey / ClearKeySetup / DefaultKeySetup / IsKey / IsKeyDown / IsKeyUp
        GetAxisX / GetAxisY / GetAxisZ / GetJoyStickButton / SetJoyStickButton
IMouse: GetXPos / GetYPos / SetPos / GetButton / SetButton
        IsLBDown / IsLBUp / IsRBDown / IsRBUp / SetMouseCallback
IKeyboard: IsKey / IsKeyDown / IsKeyUp / SetKeyboardCallback
```

`IInput` 同时支持键盘与摇杆轴（`GetAxisX/Y/Z`），且键位可重映射
（`SetKey` / `DefaultKeySetup`）——对应客户端里的按键设置界面。

---

## 6. AI 状态机 `IFsm` / `IFsmState`

```text
IFsm:      Create / Destroy / AddState / Transition / Update / CleanUp
IFsmState: 7 个方法
```

引擎只提供**通用状态机**：加状态、状态转移、更新。具体状态与转移条件由
`.ai` / `.aic` 脚本定义。这解释了为什么 `.ai` 是文本而不是可执行逻辑——
它是**状态机的数据描述**。

> 重要含义：AI 的"逻辑"不在引擎里，而在 4,006 个 `.ai` 脚本的数据里。
> 要复刻 AI 行为，需要解析 `.ai` 的状态/转移表，而不是反编译引擎。

---

## 7. 网络 `ISocket`

```text
Connect / Disconnect / IsConnect / Initialize / Release
Read / Write / Recv / Send / Proc / DefProc
PeekReadBuffer / PeekWriteBuffer
IsExistReadBuffer / IsExistWriteBuffer
ClearReadBuffer / ClearWriteBuffer / GetBufferSize
GetIPAddress / GetPort / GetWindowHandle
```

引擎自带**带读写缓冲的 socket 封装**和消息泵（`Proc`/`DefProc`），
与 `docs/protocol.md` 描述的游戏服协议相衔接。

---

## 8. 资源管线：PVF 数据 → 引擎对象

| PVF 里的文件 | 引擎对象 | 依据 |
|---|---|---|
| `ImagePacks*.NPK` / `.img` | `CNImagePack` → `IImage` | `IGraphicSystem::InitialPackageImage` |
| `.ani` | `CNAni`（帧表）/ `CNAnimation`（分层） | `CNAni::Create`、`CNAnimation::Load` |
| `.act` | `CNAnimation` 层与关键帧 | `[MOTION] → [BASE ANI] + [SUB ANI]` |
| `.ptl` | `IParticle` 参数 | 方法名与 `.ptl` 字段一一对应 |
| `.ui` | `IControl` | 布局描述 + 控件 API |
| 文本脚本 | `CNScript` / `CNProperty` / `CNString` | 见 `docs/engine-api.md` |
| `.str` | 字符串表（`<N::key>` 引用） | `docs/formats/script-text.md` §4 |

---

## 9. 从导出表**不能**得出的部分（诚实边界）

| 想要 | 为什么拿不到 | 需要什么 |
|---|---|---|
| 数值公式（伤害、减伤、暴击） | 在函数体里，导出表只有名字 | 反编译 `DNF.exe`（VMProtect）或运行时观测 |
| 混合模式的确切数学 | `SetTextureStageState` 只说明"设置状态" | 调用处的参数值 |
| 渲染顺序 / Z 序规则 | 同上 | 调用序列 |
| 动画插值算法 | `CNAnimation` 有 `CalculateKeyFrame` 等方法 | 反汇编该方法 |
| AI 转移条件 | 在 `.ai` 数据里，不在引擎 | 解析 `.ai`（可做） |
| UI 布局规则 | `.ui` 只有 45 个、极简 | 大量 UI 在代码里 |

**结论**：引擎的**结构**（子系统、职责、对象生命周期、资源映射）现在已经
有据可查；引擎的**数值行为**必须以函数体为证据，而那部分目前被
VMProtect 挡着。

---

## 10. 复刻引擎时需要实现的最小接口集

按"能画出动画"的最小闭环排序：

1. `IEngine` 的窗口与主循环
2. `IGraphicSystem` 的 `Flip` + `InitialPackageImage` + `SetTextureStageState`
3. `IImage` 的 `Load`/`GetImage`/`DrawTextA`/裁剪
4. `CNImagePack` 读 NPK/IMG（本项目已实现）
5. `CNAni` / `CNAnimation` 播帧（本项目已解格式）
6. `IControl` 的 Create/Draw/焦点（做界面时）
7. `ISocket`（要联网时）

前 5 项所需的**数据格式本项目已全部解出**，剩下的只是用任意图形 API 重写。
