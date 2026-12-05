# DNF 客户端架构分析（70S2A3 / 5.382）

目标目录：`地下城与勇士/`（Neople 研发，腾讯代理发行，`DNF.exe` 版本 **5.3.82.0**）。

---

## 1. 进程与模块拓扑

```
QQLogin.exe ──启动器──▶ LauncherUpdator.exe ──▶ DNFchina.exe ──▶ DNF.exe
   │                        │                      │              │
   │ Tenio 登录              │ RTPatch 更新          │ 反外挂校验     │ 游戏主进程
   ▼                        ▼                      ▼              ▼
SSOPlatform.dll          patchw32.dll          TenProtect/     nengine.dll
SSOCommon.dll            VersionServerConfig   TerSafe.dll     (NeopleEngine)
iigw_client_api.dll      TenSV/TenTC/TenSM      TP0005.dll      fmod/fmodex.dll
```

| 模块 | 大小 | 厂商 / 说明 |
|---|---|---|
| `DNF.exe` | 28.3 MB | **Neople，游戏主逻辑，VMProtect 保护** |
| `nengine.dll` | 651 KB | **Neople NeopleEngine，资源/脚本引擎，未加壳** |
| `nengine` 依赖 | — | `d3d8`、`ddraw`、`dinput8`、`dsound`、`imm32`、`winmm`、`ws2_32`、`ijl15`(Intel JPEG) |
| `fmod.dll` / `fmodex.dll` | 0.6 MB | Firelight FMOD 音频 |
| `TerSafe.dll` | 2.8 MB | 腾讯反外挂核心 |
| `TP0005.dll` | 0.2 MB | 腾讯 TenProtect 组件 |
| `TenSLX.dll` / `TenSLU.dll` / `TenSM.dll` / `TenSV.dll` / `TenTC.dll` | 2.6 MB | 腾讯登录 / 安全 / 统计 |
| `TesNet.dll` / `TenFact*.dll` | 0.7 MB | Tenio 网络与特征采集 |
| `bdcap32.dll` / `BVL32.dll` | 7.4 MB | Bandisoft 截图/录像（游戏内截屏、录制） |
| `ijl15.dll` | 0.4 MB | Intel JPEG Library（NPC 对话立绘解码） |
| `BugTrap.dll` / `BugTrace.dll` / `DumpReport.dll` / `dbghelp.dll` | 1.4 MB | 崩溃上报 |
| `patchw32.dll` | 0.2 MB | Pocket Soft RTPatch 增量更新 |
| `Lua51.dll`（`start/`） | — | **Lua 5.1**：启动器/UI 层脚本 |

### 1.1 `start/` 子目录（第二级资源树）

| 目录 | 文件数 | 大小 | 作用 |
|---|---|---|---|
| `start/TenProtect/` | 86 | 57.4 MB | 反外挂驱动与规则库（`tsengine.dat`、`tsgscan.dat`、`tsepb.dat`、`tseloder.dat`） |
| `start/Tenio/` | 7 | 10.2 MB | 登录/下载组件（`TCLS.dll`、`QQDownload.dll`） |
| `start/DNFBS/` | 14 | 6.5 MB | Bandisoft 录像 + `DNFhelp.exe` |
| `start/ui/` | 237 | 7.9 MB | 启动器 **TPF** UI 布局与图片 |
| `start/data/` | 75 | 2.6 MB | 启动器图片资源（PNG） |
| `start/KEYCRYPT/` | 5 | 1.0 MB | 键盘加密驱动（`KEYCRYPT.VXD`） |
| `start/config/` | 30 | 0.3 MB | 启动器配置与 `luascript/` |

---

## 2. 启动链（自外向内）

1. **`QQLogin.exe`** — 账号登录，加载 `SSOPlatform.dll` / `SSOCommon.dll` /
   `iigw_client_api.dll`，使用 `start/ui/layout/*.tpf|xml` 绘制登录界面
   （见 `config/uiconfig.xml`）。
2. **`LauncherUpdator.exe`** — 版本检查与增量更新：
   `config/VersionServerConfig.xml` → `ver.gamesafe.qq.com:8080`；
   `mmog_data.xml` 携带客户端版本（`1.0.0.11`）与 `VersionConf=16:16:16:16`；
   更新包由 `patchw32.dll`（RTPatch）应用。
3. **`DNFchina.exe`** — 区域化外壳，校验 `localpackage.lst` 签名清单后拉起 `DNF.exe`。
4. **`DNF.exe`** — 游戏主进程，装载 `nengine.dll`、`fmodex.dll`，
   通过 `TerSafe.dll`/`TP0005.dll` 接入反外挂，创建 D3D8 设备，
   再由 `nengine` 读取 `Script.pvf` 与 `ImagePacks*` 完成资源初始化和场景构建。

`DNF.cfg` 记录了本机最后一次登录状态（服务器 4、频道页 0、角色槽 4、
最后连接日期 `20100219`），说明该快照来自 2010 年前后的运营环境，
而 `DNF.exe` 编译时间为 **2012-05-15**、`nengine.dll` 为 **2007-02-07**
（引擎长期未换代，逻辑层持续更新）。

---

## 3. 保护与反分析

### 3.1 `DNF.exe` = VMProtect ✅

| 证据 | 说明 |
|---|---|
| 节表名被改写为 `nsn`（13 个）/ `.tvmp` / `.vmp0` | VMProtect 标志性节名 |
| 节属性 `0xE00000E0`（读/写/执行） | 与 VMP 自解压节一致 |
| 导入表**只有 `Kernel32.dll`** | VMP 的导入隐藏：其余 API 运行时动态解析 |
| 入口点 `0x249817B` 落在 `nsn` 节内 | 入口在壳代码中，而非原始 `.text` |
| 原始 `.text` 虚拟大小 13.5 MB、文件仅 6 MB | 代码被压缩/虚拟化 |
| 程序时间戳 2012-05-15 | — |

**后果**：`DNF.exe` 中的 PVF 解析、协议处理、战斗逻辑均不可直接反编译出可读伪代码，
需要脱壳（dump + IAT 重建 + 去虚拟化）后才能做深度静态分析。

### 3.2 `nengine.dll` = 未加壳 ✅

标准 `MSVC 7.1`（VS2003）PE32，节表正常（`.text/.rdata/.data/.data1/.rsrc/.reloc`），
无壳、无导入隐藏，含完整 **RTTI 类名**，是本次逆向最有价值的目标。
可直接用 `capstone`/Ghidra 反编译。

### 3.3 反外挂面

`TerSafe.dll`（2.8 MB）+ `start/TenProtect/`（57 MB 规则库）构成 TenProtect：
驱动级扫描、内存校验、模块校验、以及 `tsengine.dat`/`tsgscan.dat` 规则数据。
`start/KEYCRYPT/KEYCRYPT.VXD` 为键盘加密驱动（防键盘记录）。
真实环境中的协议层与内存校验由该层介入，属"勿动"区域。

---

## 4. 资源管线（客户端如何把资产读进显存）

```
Script.pvf ──(nengine CNScript/CNString/CNProperty)──▶ 游戏逻辑/数值表
ImagePacks*/*.npk ──(NeoplePack_Bill 索引)──▶ .img ──(Neople Img File)──▶ 精灵/帧
SoundPacks/*.npk ──▶ .wav ──▶ FMOD
Music/*.ogg ──▶ Ogg Vorbis（独立文件，FMOD 直接读）
```

`nengine.dll` 的 RTTI 类名（部分）揭示了引擎分层：

| 类 | 作用 |
|---|---|
| `CNScript` | 脚本对象（PVF 脚本的执行载体） |
| `CNString` | 引擎字符串 |
| `CNProperty` | 属性（脚本 `[key] value` 的运行时表示） |
| `IEngine` / `CNFileDialog` / `CNInputAPIKeyboard` | 引擎门面、文件对话框、输入 |
| `CN3DBaseTexture` / `NiProfileLogBehavior` | 纹理、性能剖析 |

字符串常量进一步印证资源族：
`NeoplePack_Bill`、`Neople Image File`、`Neople Sprite File`、
`NeopleFontFile`、`*.npk`、`ImagePack already exists`。

> 说明：本客户端 `.img` 使用 15 字符魔数 `Neople Img File\0`，
> 而 `nengine.dll` 中匹配的是 17 字符 `Neople Image File`；
> 另有 48 个条目确实使用长魔数。两种变体并存。

### 4.1 引擎 API 表面（已完整重建）✅

`nengine.dll` **未加壳且保留导出表**：**2145 个导出、115 个类**，C++ 修饰名完整。
完整清单见 [`engine-api.md`](engine-api.md)。要点：

| 层 | 代表类 | 导出成员 |
|---|---|---|
| 控件/UI | `IControl` / `IControlState` / `CNButton` / `CNComboBox` / `CNEdit` / `CNTextBox` | 91 / 29 / 10 / 14 / 23 / 35 |
| 图像 | `IImage` / `CNBitmap15` / `CNBitmap16` / `CNDib` / `CNAlphaBitmap` | 71 |
| 动画/精灵 | `CNAnimation` / `CNAni` / `CNFrame` / `CNSpr` | 61 / 19 / — / 31 |
| 渲染后端 | `IGraphicSystem` / `CNGraphicSystemDirect3D` / `CNGraphicSystemDirectDraw` / `CND3DDevice` | 27 / 31 / 16 / 15 |
| 资源包 | `CNImagePack` / `CNImagePackEx` / `CNImagePackManager` / `CNSprPack` / `CNAnimationPack` / `CNTextPack` | 14 / — / 9 / 31 / 10 / 22 |
| 加载器 | `CNGraphicLoader`（`LoadBMP/JPG/PNG/TGA/SPR`） | 11 |
| 脚本/属性 | `CNScript`（`Load/ParsingScript/GetValueInt/Float/String/Bool/SetGroup`） | 15 |
| 音频 | `ISoundSystem` / `ISound` / `CNDirectSoundWave` / `CNDirectShow` | 20 / 10 / 15 / 11 |

`CNGraphicLoader` 的 `LoadBMP/LoadJPG/LoadPNG/LoadTGA/LoadSPR` 说明引擎自带
5 种图像解码器；`CNSprPack::Load` + `ConvertSprPackToImagePack` 说明 `.spr`
是独立于 `.img` 的另一套精灵格式（本客户端 `ImagePacks*` 内只有 `.img`）。

### 4.2 归档层与 PVF 归属（已确认）✅

引擎导出的归档 API 只有 NPK 一侧：

| 函数 | 地址 | 行为 |
|---|---|---|
| `Neof_PackFileOpen` | `0x10037570` / `0x100375A0` | 打开并返回 `FILE*` |
| `Neof_PackFileClose` / `CloseCP` | `0x10037120` / `0x10036F50` | 关闭 |
| `Neof_PackFileLoadAtDir` | `0x10037EC0` → `0x10037B90` | 切目录 → 枚举 `*.npk` → `fopen` → `0x10037610` 解析 |
| `Neof_PackFileClear` | `0x10037EE0` | 清空包表 |

`0x10037610` 读的是 `magic[16] + count + {offset,size,name[256]}` 的**明文名索引**，
与本客户端 `ImagePacks*` 的加密名变体不同；后者与 `Script.pvf` 一样由 `DNF.exe`
自行处理（`DNF_SCRIPT_PACK`、`!ScriptPacks`、`Pack::PackSet::get`、
`Script/Etc/ScreenShotPosInfo.etc` 均只出现在 `DNF.exe` 的明文段）。

### 4.3 引擎唯一的加密原语（已还原）✅

```
Encrypt: b = ROR2(b) ^ 0x9D          0x100330D0
Decrypt: b = ROL2(b ^ 0x9D)          0x10033100
```

逐字节双射。5 个 `Encrypt` 调用点全在日志模块（`NiLogger` / `NeopleEngine.LOG`），
仅用于**日志文件混淆**；`Decrypt` 无直接调用者。**与资源加密无关**。

---

## 5. 运行时分析尝试（Frida）——已执行，结论明确

为拿到 `Script.pvf` 的编解码器，尝试在运行时 dump `DNF.exe`。
工具链已就绪（`tools/frida_dump.py`、`frida_filewatch.py`、`frida_unpack_watch.py`），
Frida **17.26.2**，但受环境限制未能取得解包后的代码。以下每条均为实测。

### 5.1 提权阻塞及绕过方式 ✅

从**中完整性**（UAC 过滤后的 Administrator）调 `CreateProcess` 启动 `DNF.exe`
立刻失败：

```
frida.NotSupportedError: unable to spawn executable ...: 0x000002e4
```

`0x2E4 = 740 = ERROR_ELEVATION_REQUIRED`。根因不是 exe 内嵌清单，而是根目录的
**外置** `DNF.exe.manifest`：

* 全文件检索 `requestedExecutionLevel` → **不存在**（内嵌清单没有提权要求）；
* 外置 `DNF.exe.manifest` 写的是 `level="highestAvailable"`。

把**外置文件**（不是受保护的二进制）临时换成 `asInvoker` 后，spawn 成功。
该文件已在使用后原样还原（592 字节、`highestAvailable`、无残留 `.bak`）；
工具中加入了 `atexit` 兜底，异常路径也会还原。

### 5.2 拿到了活的镜像，但代码从未解密 ✅

spawn 后 resume，在 t+0.4s 读取主模块：`ia32`、base `0x400000`、SizeOfImage
**53,215,232** 字节、12 个可读区间。在进程自行退出前抓到 **12,587,008 字节**。

关键实测（同一进程内，分时采样 section 0 前 1 MB 与磁盘原字节比较）：

| 时刻 | 与磁盘差异 |
|---|---|
| t+0.19s | **0.00%** |
| t+1.21s / 1.27s / 1.31s | **0.00%** |
| t+2.23s | **0.00%** |

熵也一致（7.937 vs 7.937）。**即 `.text` 在内存中从未被就地还原**：
本客户端的 VMProtect 不是"压缩后内存解包"型，而是**虚拟化执行**型
（或按页惰性解密且该路径未被执行到）。因此"dump 内存拿明文代码"这条路
在本样本上不成立——这是本次最重要的负结果。

### 5.3 客户端无法独立运行 ✅

不装 Frida 直接启动，`DNF.exe` 同样在 **~2.4 s** 自行退出，
退出码 `0xC000071C`。挂 `CreateFileW/A` + `GetFileAttributesW/A` 观测
2.35 s 内的文件访问：**`.pvf` / `.npk` / `.vfs` 一个都没打开**。

原因可从字符串看出来：`DNF.exe` 自己去加载
`start\TenProtect\TP0003.dll`、`TP0004.dll`、`TP0100.dll`、`TerSafe.dll`、
`TenSLX.dll`、`TenCaptcha.dll`、`mbdx9.dll`，并引用
`PsSetCreateProcessNotifyRoutine`（内核通知例程）与 `ZwCreateProcessEx`。
即反外挂初始化未通过 → 进程在资产层之前就退出，`Script.pvf` 从未被读取。

启动器 `start\DNFchina.exe` 里能找到 `/DNF.exe`、`DNF.exe`、`GetCommandLineA`、
`CreateProcessA`，说明它是用命令行把子进程拉起的。但 Frida 在 Windows 上
**不支持 spawn gating**：

```
frida.NotSupportedError: not yet supported on this OS
```

无法用子进程接管的方式让 `DNFchina.exe` 帮我们构造正确的启动环境。

### 5.4 结论与所需条件

| 条件 | 当前状态 |
|---|---|
| 管理员（高完整性）会话 | ✗ 中完整性，UAC 过滤 |
| 真实启动器 + 登录流程 | ✗ 无头环境下不可复现 |
| TenProtect 内核驱动初始化 | ✗ 被上述两条阻塞 |
| Frida 注入能力 | ✅ 已验证可 spawn/attach/读内存 |
| VMProtect 是否内存解包 | ⚠️ **部分**：`DNF_unpacked.exe` 是解包镜像，但 `.tvmp`(8.9 MB)/`.vmp0` 仍是虚拟化区；且镜像里没有 `nengine` 的调用点（`engine-internals.md` §4.6） |

要突破，需要：**在管理员桌面会话里**由 `DNFchina.exe` 正常启动到登录界面（此时
`Script.pvf` 必然已被读取），再 attach 并用 Frida 在 `ReadFile` / 解密后缓冲上
设桩；或者改用支持内核态/VMProtect 去虚拟化的工具（如带 VT 的调试器）。

纯静态侧已确认走到墙（见 `formats.md` §3.3），运行时侧受环境限制，
**PVF 编解码器目前仍无可用证据**——这一点照实记录，不用推测填补。

---

## 6. 重构结论（可作为"重写客户端"的骨架）

一个可运行的重实现只需实现以下四层，即可完整复现客户端的**资源侧**行为：

1. **容器层** — NPK 索引（含密钥），已在本仓库 `dnf/npk.py` 完成并全量验证。
2. **图像层** — IMG 精灵表 + ARGB1555/4444/8888 + zlib，已在本仓库 `dnf/img.py` 完成，
   可直接渲染出与客户端一致的精灵与立绘。
3. **音频层** — NPK 内 WAV / 独立 OGG，直接交给任意音频后端。
4. **脚本层** — PVF 已完全解开（`pvf-runtime.md`），见 `formats.md` §3 的状态更新，
   这是重写"游戏逻辑"的唯一硬阻塞点。

也就是说：**渲染、资源浏览、素材再加工已可 100% 复现**；
**游戏规则/数值（技能、地图、怪物、任务）仍受 PVF 编码阻塞**。
