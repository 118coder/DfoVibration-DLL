# nengine.dll 引擎 API 重建（2145 个导出符号）

`nengine.dll`（NeopleEngine，MSVC 7.1，编译于 2007-02-07）**未加壳**，
导出表保留了完整的 C++ 修饰名，因此可以逐类重建其 API 表面。
本文由 `tools/nengine_api_map.py` 从 PE 导出表直接生成，非推测。

* 导出函数：**2145**
* 涉及类：**115**
* 段布局：`.text/.rdata/.data/.data1/.rsrc/.reloc`，导入 `d3d8/ddraw/dinput8/dsound/imm32/winmm/ws2_32/ijl15`

## 1. 类一览（按导出成员数排序）

| 类 | 成员数 |
|---|---|
| `IControl` | 91 |
| `IImage` | 71 |
| `CNAnimation` | 61 |
| `IParticle` | 49 |
| `CNText` | 47 |
| `IEngine` | 43 |
| `CNTextBox` | 35 |
| `CNSpr` | 31 |
| `CNGraphicSystemDirect3D` | 31 |
| `IControlState` | 29 |
| `IGraphicSystem` | 27 |
| `CNString` | 26 |
| `IIme` | 25 |
| `ISocket` | 25 |
| `CNEdit` | 23 |
| `NiLogger` | 23 |
| `CNTextPack` | 22 |
| `CNFontBitmapComplete` | 22 |
| `IMouse` | 22 |
| `CNSurface` | 21 |
| `ISoundSystem` | 20 |
| `CNAni` | 19 |
| `CNDeVector` | 18 |
| `CND3DBaseTexture` | 18 |
| `IFont` | 18 |
| `CNToolTip` | 18 |
| `IInput` | 18 |
| `CNTimer` | 16 |
| `CNGraphicSystemDirectDraw` | 16 |
| `CND3DDevice` | 15 |
| `CNDirectSoundWave` | 15 |
| `CNScript` | 15 |
| `CNImagePack` | 14 |
| `CNComboBox` | 14 |
| `CNNumberSet` | 14 |
| `CNProperty` | 12 |
| `CNBitmap8` | 11 |
| `CND3DTexture32` | 11 |
| `CNDirectShow` | 11 |
| `CNGraphicLoader` | 11 |
| `CNAnimationPack` | 10 |
| `CNRichEdit` | 10 |
| `IFontSystem` | 10 |
| `CNButton` | 10 |
| `CNDib` | 10 |
| `CNModuleMessage` | 10 |
| `CND3DTexture8` | 10 |
| `ISound` | 10 |
| `VCDXScreenShot` | 9 |
| `CNFileDialog` | 9 |
| `CNWindowEditControl` | 9 |
| `CNCheckBox` | 9 |
| `CNCharSet` | 9 |
| `CNSlider` | 9 |
| `CNBitmap15` | 9 |
| `CND3DBaseImage32` | 9 |
| `CNImagePackManager` | 9 |
| `CNButtonList` | 8 |
| `CNTextList` | 8 |
| `CDXScreenShot` | 8 |
| `IInputSystem` | 8 |
| `IKeyboard` | 8 |
| `CNRadioButton` | 8 |
| `CNScroll` | 8 |
| `ITimer` | 8 |
| `CNImagePackEx` | 8 |
| `CNImagePackList` | 7 |
| `CNSprPackList` | 7 |
| `CND3DImageSurface32` | 7 |
| `CNResourceMgr` | 7 |
| `CNAlphaBitmap` | 7 |
| `CND3DTexture1555` | 7 |
| `CND3DTexture4444` | 7 |
| `CNEngineGame` | 7 |
| `CNInputAPIKeyboard` | 7 |
| `CNSprPack` | 7 |
| `IFsm` | 6 |
| `CND3DTexture16` | 6 |
| `CNFrame` | 6 |
| `CNWindow` | 6 |
| `CNEngineFactory` | 6 |
| `IThread` | 6 |
| `ISoundTag` | 5 |
| `CNBitmap16` | 5 |
| `CNGraphicSystemDirectDrawVideo` | 5 |
| `NiLogBehavior` | 5 |
| `CNTextScroll` | 4 |
| `CND3DBaseImage` | 4 |
| `CNParticleImageExplosion` | 4 |
| `CNHSlider` | 4 |
| `CNVSlider` | 4 |
| `CNParticlePoint` | 3 |
| `CNImageBitmapFont8` | 3 |
| `CNSpr32` | 2 |
| `CNSurface15` | 2 |
| `CNSurfaceVideo15` | 2 |
| `CNParticleAni` | 2 |
| `CNParticleImage` | 2 |
| `CNGdiSurface` | 2 |
| `IProcess` | 2 |
| `NiMemoryLogBehavior` | 2 |
| `NiProfileLogBehavior` | 2 |
| `CND3DImageTextureFont16` | 2 |
| `CND3DImageTextureFont32` | 2 |
| `CND3DImageTextureFont8` | 2 |
| `IFsmState` | 2 |
| `NiLoggerDirect` | 2 |
| `CNSpr15` | 1 |
| `CND3DFontBitmapComplete` | 1 |
| `CNHScroll` | 1 |
| `CNVScroll` | 1 |
| `CNSurfaceVideo` | 1 |
| `CNAlphaBitmap15` | 1 |
| `IObject` | 1 |
| `IModule` | 1 |

## 2. 资源管线相关类的方法

### `CNImagePack`

* `CNImagePack::GetSize` — `0x00002810`
* `CNImagePack::Create` — `0x00002cd0`
* `CNImagePack::GetGraphicSystem` — `0x0000b400`
* `CNImagePack::Delete` — `0x0001b810`
* `CNImagePack::Load` — `0x0001b820`
* `CNImagePack::Unload` — `0x0001bc80`
* `CNImagePack::Save` — `0x0001bce0`
* `CNImagePack::GetImage` — `0x0001be60`
* `CNImagePack::Clear` — `0x0001c6d0`
* `CNImagePack::Destroy` — `0x0001c720`
* `CNImagePack::Add` — `0x0001d270`
* `CNImagePack::LoadFile` — `0x0001d3b0`
* `CNImagePack::LoadMem` — `0x0001d660`

### `CNImagePackEx`

* `CNImagePackEx::initialize` — `0x00034bc0`
* `CNImagePackEx::close_file` — `0x00034bd0`
* `CNImagePackEx::GetSize` — `0x00034d40`
* `CNImagePackEx::open_file` — `0x00034d60`
* `CNImagePackEx::load_image` — `0x00034f40`
* `CNImagePackEx::GetImage` — `0x00034ff0`
* `CNImagePackEx::finalize` — `0x000354a0`
* `CNImagePackEx::Load` — `0x00035860`

### `CNImagePackList`

* `CNImagePackList::Create` — `0x0001daf0`
* `CNImagePackList::Get` — `0x0001de40`
* `CNImagePackList::Delete` — `0x0001de60`
* `CNImagePackList::Load` — `0x0001df40`
* `CNImagePackList::Clear` — `0x0001ea80`
* `CNImagePackList::Destroy` — `0x0001eab0`
* `CNImagePackList::Add` — `0x0001ef20`

### `CNImagePackManager`

* `CNImagePackManager::I` — `0x0001b7a0`
* `CNImagePackManager::config_set` — `0x0001f000`
* `CNImagePackManager::config_get` — `0x0001f020`
* `CNImagePackManager::unload_all` — `0x0001f250`
* `CNImagePackManager::tag_register` — `0x0001f3d0`
* `CNImagePackManager::tag_update` — `0x0001f420`
* `CNImagePackManager::collect` — `0x0001f480`
* `CNImagePackManager::config_default_image` — `0x000295d0`
* `CNImagePackManager::instance_` — `0x000e3400`

### `CNSprPack`

* `CNSprPack::Create` — `0x00002cd0`
* `CNSprPack::GetSpr` — `0x000267b0`
* `CNSprPack::Save` — `0x000267d0`
* `CNSprPack::Load` — `0x00026db0`
* `CNSprPack::LoadAniGif` — `0x00027140`

### `CNSprPackList`

* `CNSprPackList::Create` — `0x0001daf0`
* `CNSprPackList::Get` — `0x00027510`
* `CNSprPackList::Delete` — `0x00027530`
* `CNSprPackList::Load` — `0x00027610`
* `CNSprPackList::Clear` — `0x00027b80`
* `CNSprPackList::Destroy` — `0x00027bb0`
* `CNSprPackList::Add` — `0x00027e00`

### `CNAnimationPack`

* `CNAnimationPack::Create` — `0x00002cd0`
* `CNAnimationPack::GetAnimationNum` — `0x00005010`
* `CNAnimationPack::GetAnimation` — `0x00005090`
* `CNAnimationPack::Save` — `0x000050b0`
* `CNAnimationPack::CleanUp` — `0x000053c0`
* `CNAnimationPack::Destroy` — `0x000053f0`
* `CNAnimationPack::DeleteAnimation` — `0x00005440`
* `CNAnimationPack::AddAnimation` — `0x000058c0`
* `CNAnimationPack::Load` — `0x00005960`
* `CNAnimationPack::Reload` — `0x00005a70`

### `CNTextPack`

* `CNTextPack::SetImage` — `0x00007fc0`
* `CNTextPack::GetXPos` — `0x0000ab10`
* `CNTextPack::GetYPos` — `0x0000abe0`
* `CNTextPack::GetCurrentElement` — `0x0000b270`
* `CNTextPack::GetMaxElement` — `0x0000b2a0`
* `CNTextPack::SetFont` — `0x0002b710`
* `CNTextPack::SetPos` — `0x0002b720`
* `CNTextPack::SetTextElementColor` — `0x0002b740`
* `CNTextPack::SetTextElementString` — `0x0002b760`
* `CNTextPack::GetTextElementXPos` — `0x0002b790`
* `CNTextPack::GetTextElementYPos` — `0x0002b7b0`
* `CNTextPack::GetTextElementString` — `0x0002b7d0`
* `CNTextPack::GetTextElementDisplayType` — `0x0002b7f0`
* `CNTextPack::Clear` — `0x0002b860`
* `CNTextPack::ClearData` — `0x0002b880`
* `CNTextPack::Add` — `0x0002b900`
* `CNTextPack::Modify` — `0x0002b9d0`
* `CNTextPack::Flush` — `0x0002baa0`
* `CNTextPack::SetTextElementPos` — `0x0002bb50`
* `CNTextPack::SetTextElementDisplayType` — `0x0002bb80`
* `CNTextPack::Create` — `0x0002bd90`
* `CNTextPack::Destroy` — `0x0002bea0`

### `CNGraphicLoader`

* `CNGraphicLoader::SetObject` — `0x00016940`
* `CNGraphicLoader::GetObjectA` — `0x00016950`
* `CNGraphicLoader::LoadBMP` — `0x00016bb0`
* `CNGraphicLoader::LoadJPG` — `0x00016d10`
* `CNGraphicLoader::LoadTGA` — `0x00016fa0`
* `CNGraphicLoader::LoadSPR` — `0x00017100`
* `CNGraphicLoader::SaveBMP` — `0x000171d0`
* `CNGraphicLoader::LoadPNG` — `0x00017350`
* `CNGraphicLoader::Save` — `0x00017550`
* `CNGraphicLoader::Load` — `0x000175a0`
* `CNGraphicLoader::m_pObject` — `0x000e33f0`

### `CNScript`

* `CNScript::IsComment` — `0x000235e0`
* `CNScript::CopyGroupName` — `0x00023620`
* `CNScript::GetLine` — `0x00023660`
* `CNScript::Clear` — `0x00023770`
* `CNScript::SetGroup` — `0x000237a0`
* `CNScript::GetValueBool` — `0x00023830`
* `CNScript::GetValueInt` — `0x00023920`
* `CNScript::GetValueFloat` — `0x00023a10`
* `CNScript::GetValueString` — `0x00023b20`
* `CNScript::Destroy` — `0x00023df0`
* `CNScript::RegisterGroup` — `0x00023e80`
* `CNScript::GroupValueProc` — `0x00023f50`
* `CNScript::ParsingScript` — `0x00024440`
* `CNScript::Create` — `0x00024580`
* `CNScript::Load` — `0x00024610`

### `CNProperty`

* `CNProperty::GetType` — `0x0000ab10`
* `CNProperty::Destroy` — `0x00022750`
* `CNProperty::GetName` — `0x00022770`
* `CNProperty::GetBool` — `0x000227a0`
* `CNProperty::GetInt` — `0x000227b0`
* `CNProperty::GetFloat` — `0x000227c0`
* `CNProperty::GetString` — `0x000227e0`
* `CNProperty::Clear` — `0x00022820`
* `CNProperty::Set` — `0x000228d0`

### `CNString`

* `CNString::IsEmpty` — `0x00006a00`
* `CNString::Set` — `0x00006a10`
* `CNString::Add` — `0x00006a30`
* `CNString::GetAt` — `0x00006a50`
* `CNString::Compare` — `0x00006a60`
* `CNString::Clean` — `0x00007470`
* `CNString::Empty` — `0x00007470`
* `CNString::Data` — `0x0000ab10`
* `CNString::GetBuffer` — `0x0000ab10`
* `CNString::GetLength` — `0x0000abe0`
* `CNString::Length` — `0x0000abe0`
* `CNString::Clear` — `0x00027ee0`
* `CNString::Destroy` — `0x00027ef0`
* `CNString::Alloc` — `0x00027f20`
* `CNString::Insert` — `0x00028120`
* `CNString::Delete` — `0x00028250`
* `CNString::Replace` — `0x00028380`
* `CNString::FormatV` — `0x000283d0`
* `CNString::Reserve` — `0x00028480`
* `CNString::Mid` — `0x000284c0`

### `CNAni`

* `CNAni::Forward` — `0x000021d0`
* `CNAni::Rewind` — `0x000021f0`
* `CNAni::IsShuttle` — `0x00002210`
* `CNAni::Get` — `0x00002220`
* `CNAni::GetDelay` — `0x00002240`
* `CNAni::SetLoop` — `0x00002260`
* `CNAni::SetShuttle` — `0x00002270`
* `CNAni::SetDelay` — `0x00002280`
* `CNAni::Clear` — `0x00002410`
* `CNAni::Destroy` — `0x00002440`
* `CNAni::SetLoopFrame` — `0x00002550`
* `CNAni::SetFrame` — `0x00002580`
* `CNAni::SetResource` — `0x000025c0`
* `CNAni::Create` — `0x00002830`
* `CNAni::SetCurrentFrame` — `0x00007fb0`
* `CNAni::GetCurrentFrame` — `0x0000b2a0`
* `CNAni::IsLoop` — `0x00029550`
* `CNAni::IsDone` — `0x00029560`

### `CNFrame`

* `CNFrame::Clear` — `0x000165b0`
* `CNFrame::Destroy` — `0x000165c0`
* `CNFrame::SetResource` — `0x000165d0`
* `CNFrame::Create` — `0x0002d200`
* `CNFrame::ConcreteProc` — `0x0002d260`
* `CNFrame::ConcreteDraw` — `0x0002d270`

## 3. 归档层（Pack）

这一组是引擎的**资源包访问层**，也是理解 NPK 加载路径的关键：

| 函数 | 地址 | 作用 |
|---|---|---|
| `Neof_PackFileOpen` | `0x10037570` | 打开包内文件，返回 `FILE*` |
| `Neof_PackFileOpen` | `0x100375a0` | 同上（带额外 out 参数） |
| `Neof_PackFileClose` | `0x10037120` | 关闭 |
| `Neof_PackFileCloseCP` | `0x10036f50` | 关闭（检查点） |
| `Neof_PackFileLoadAtDir` | `0x10037ec0` | **装载目录下所有 `*.npk`** |
| `Neof_PackFileClear` | `0x10037ee0` | 清空包表 |

`Neof_PackFileLoadAtDir` 的实际逻辑在 `0x10037b90`：切换工作目录 →
按 `*.npk` 枚举 → 逐个 `fopen` → 调用 `0x10037610` 解析索引。
`0x10037610` 读的是**明文名**索引（`magic[16] + count + {offset,size,name[256]}`），
与本客户端 `ImagePacks*` 中的**加密名**变体不同——后者由 `DNF.exe` 处理。

## 4. 字节流原语

解析包/脚本用的全局读取指针与取数函数：

| 函数 | 地址 |
|---|---|
| `GetByte` | `0x1002d7d0` |
| `GetWord` | `0x1002d7f0` |
| `GetDWord` | `0x1002d810` |
| `GetData` | `0x1002d830` |
| `GetReadPointer` | `0x1002d870` |
| `SetReadPointer` | `0x1002d7c0` |
| `GetReadPointerPos` | `0x1002d870` |
| `GetFileSize` | `0x1002d880` |

## 5. 加密原语（重要修正）

引擎导出了一对 `Encrypt` / `Decrypt`，均已完整还原：

```asm
; ?Decrypt@nengine@@YAXPAXI@Z   0x10033100
loop:  al = buf[i]
       al ^= 0x9D
       dl = al >> 6
       al = al << 2
       dl |= al          ; = ROL(al, 2)
       buf[i] = dl

; ?Encrypt@nengine@@YAXPAXI@Z   0x100330d0
loop:  dl = ROR(buf[i], 2) ^ 0x9D
```
即 **逐字节双射** `dec(b) = ROL2(b ^ 0x9D)`。

**用途已定位**：`Encrypt` 的 5 个调用点（`0x100385b3`、`0x100386c3`、
`0x10038714`、`0x10038794`、`0x100387e4`）全部位于日志模块
（`NiLogger` / `NeopleEngine.LOG`），只用于**日志文件混淆**；`Decrypt` 无直接调用点。
→ **它既不是 NPK 索引加密，也不是 PVF 加密**（两者实测均不通过）。

由于是双射，它不改变熵、也不产生零字节——这正好解释了 PVF 密文
"熵 7.25 且零密度 0.1%" 的表象与此无关。

## 6. 命名空间自由函数（73 个）

* `?0IObject::?0IObject` — `0x00001000`
* `?0IObject::?0IObject` — `0x00001020`
* `?4CNTextScroll::?4CNTextScroll` — `0x00001040`
* `?4IControlState::?4IControlState` — `0x00001040`
* `?4IModule::?4IModule` — `0x00001040`
* `?4IObject::?4IObject` — `0x00001040`
* `?4IProcess::?4IProcess` — `0x00001040`
* `?0IImage::?0IImage` — `0x000010c0`
* `?1IImage::?1IImage` — `0x00001110`
* `?0IImage::?0IImage` — `0x00001400`
* `?4IImage::?4IImage` — `0x000014a0`
* `?0CNBitmap16::?0CNBitmap16` — `0x00001590`
* `?1CNBitmap16::?1CNBitmap16` — `0x000015f0`
* `?0CNBitmap16::?0CNBitmap16` — `0x00001650`
* `?0CNBitmap15::?0CNBitmap15` — `0x000016d0`
* `?1CNBitmap15::?1CNBitmap15` — `0x000016f0`
* `?0CNBitmap15::?0CNBitmap15` — `0x00001700`
* `?0CNDib::?0CNDib` — `0x00001780`
* `?1CNDib::?1CNDib` — `0x000017e0`
* `?0CNDib::?0CNDib` — `0x00001840`
* `CopyImageToDC::CopyImageToDC` — `0x000018d0`
* `CopyImageToDC::CopyImageToDC` — `0x00001940`
* `CopyImageToDC::CopyImageToDC` — `0x000019c0`
* `?0CNAlphaBitmap::?0CNAlphaBitmap` — `0x00001a40`
* `?1CNAlphaBitmap::?1CNAlphaBitmap` — `0x00001aa0`
* `?0CNAlphaBitmap::?0CNAlphaBitmap` — `0x00001b10`
* `?4CNAlphaBitmap15::?4CNAlphaBitmap15` — `0x00001b30`
* `?4CNAlphaBitmap::?4CNAlphaBitmap` — `0x00001b30`
* `?4CNBitmap15::?4CNBitmap15` — `0x00001b30`
* `?4CNBitmap16::?4CNBitmap16` — `0x00001b30`
* `?4CND3DBaseImage32::?4CND3DBaseImage32` — `0x00001b30`
* `?4CND3DBaseImage8::?4CND3DBaseImage8` — `0x00001b30`
* `?4CND3DBaseImage::?4CND3DBaseImage` — `0x00001b30`
* `?0CNAlphaBitmap15::?0CNAlphaBitmap15` — `0x00001dc0`
* `?1CNAlphaBitmap15::?1CNAlphaBitmap15` — `0x00001de0`
* `?0CNAlphaBitmap15::?0CNAlphaBitmap15` — `0x00001df0`
* `?1CNFileDialog::?1CNFileDialog` — `0x00002010`
* `?1CNTextScroll::?1CNTextScroll` — `0x00002010`
* `?1CNTimer::?1CNTimer` — `0x00002010`
* `?1IControlState::?1IControlState` — `0x00002010`
* `?1IFsmState::?1IFsmState` — `0x00002010`
* `?1IIme::?1IIme` — `0x00002010`
* `?1IModule::?1IModule` — `0x00002010`
* `?1IObject::?1IObject` — `0x00002010`
* `?1IProcess::?1IProcess` — `0x00002010`
* `?0CNTimer::?0CNTimer` — `0x000020e0`
* `?4CNTimer::?4CNTimer` — `0x00002130`
* `?0CNAni::?0CNAni` — `0x000022a0`
* `?4CNAni::?4CNAni` — `0x00002320`
* `?0CNTimer::?0CNTimer` — `0x000026f0`
* `?0CNAni::?0CNAni` — `0x00002740`
* `?1CNAni::?1CNAni` — `0x00002780`
* `?0CNAni::?0CNAni` — `0x000028f0`
* `?0CNImagePack::?0CNImagePack` — `0x00002bf0`
* `?0CNAnimation::?0CNAnimation` — `0x00004210`
* `?4CNAnimation::?4CNAnimation` — `0x00004280`
* `?0IGraphicSystem::?0IGraphicSystem` — `0x00004300`
* `?1IGraphicSystem::?1IGraphicSystem` — `0x00004370`
* `?0CNAnimation::?0CNAnimation` — `0x00004890`
* `?0IGraphicSystem::?0IGraphicSystem` — `0x00004960`
* `?1CNAnimation::?1CNAnimation` — `0x00004c30`
* `?4IGraphicSystem::?4IGraphicSystem` — `0x00004cd0`
* `?0CNAnimationPack::?0CNAnimationPack` — `0x00005610`
* `?1CNAnimationPack::?1CNAnimationPack` — `0x00005660`
* `?4CNAnimationPack::?4CNAnimationPack` — `0x000056d0`
* `?0CNAnimationPack::?0CNAnimationPack` — `0x00005850`
* `?0CNBitmap8::?0CNBitmap8` — `0x00006200`
* `?1CNBitmap8::?1CNBitmap8` — `0x00006260`
* `?0CNBitmap8::?0CNBitmap8` — `0x000062c0`
* `?0IControlState::?0IControlState` — `0x00006880`
* `?0IControlState::?0IControlState` — `0x00006890`
* `?0CNString::?0CNString` — `0x000068b0`
* `?0CNString::?0CNString` — `0x00006900`
* `?0CNString::?0CNString` — `0x00006950`
* `?0CNString::?0CNString` — `0x00006950`
* `?1CNString::?1CNString` — `0x000069b0`
* `?4CNString::?4CNString` — `0x00006a10`
* `?YCNString::?YCNString` — `0x00006a30`
* `?8CNString::?8CNString` — `0x00006a60`
* `?8CNString::?8CNString` — `0x00006a80`
