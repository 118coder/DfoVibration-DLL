# 14｜老版本 DLL 加载/插件机制侦察（SA-LOAD）

> 目标：确认 2008 年代 LMA1S-release 客户端（`F:\A1\LMA1S-release\Client\DNF.exe`，9,846,272 B，
> DB：`work\DNF_OLD_master.i64`）是否存在「放 DLL 就能被游戏加载」的等价机制（对标 1.5 版的
> `us_extend_dll` 目录自动加载）；若无，从证据上确认「外部注入是唯一途径」并记录关键地址。
> 方法：明文/原始字节/Unicode 三重扫描 + xref 过滤 + 手工解析导入表（文件 PE + DB IAT 名字表）
> + FF15/FF25 全代码调用点扫描 + 目录扫描相关性与 EP/WinMain/DllMain 区域核查。
> 原始数据：`数据分析结果\sa_load_result.txt`、`sa_load2_result.txt`、`sa_load3_result.txt`。

---

## 一、结论（先行）

### 【已证实】老版本没有任何「第三方 DLL 自动加载」机制 —— 放 DLL 不会被游戏加载

1. **`us_extend_dll` / `us_ext` / `extend`：全镜像 0 命中**（IDA 字符串、原始字节、UTF-16 双字节变体
   均 0；`extend` 仅命中 7 处游戏内文本，如 `[extended tile]`、PRT `ExtendedPunch` 动画，与插件无关）。
   `plugin` / `addon`：0 命中。
2. **无 ini/配置文件驱动**：`.ini`、`DNF.ini`、`system.ini` 全镜像 0 命中。
3. **无「目录扫描 *.dll → LoadLibrary」模式**：`FindFirstFileA` 的 6 个调用者（NPK 资源扫描
   `sub_40B630`/`ImagePacks2`、`sub_8CCC70`/`*.npk`、CRT `__stat`/`__findfirst`、`sub_4E87C0`、
   `sub_8A7B20`）与 LoadLibrary 调用者集合**交集为 0**（第 5 节相关性表）。
4. **LoadLibraryA 虽有导入，但全部 10 个调用点都是「固定文件名 + 系统/厂商 DLL」**，无一可被
   用户放入的任意 DLL 命中（证据表见 §3），更无枚举目录逻辑。
5. **壳内（`.SCY` / 0xE8D000-0xF33000 区）另有自己的分段加载模式**（`.\?.dll;!\?.dll;!\loadall.dll`、
   TenSS.dll / TenPr3.dll / RS.dll / BugTrap.dll / DumpReport.dll 等），属 Themida 系壳的支撑模块
   与腾讯安全组件，固定名、仅供壳自身使用，同样不能承载用户插件。
6. 无 `SetWindowsHookExA/W`、`WinExec`、`CreateRemoteThread`、`WriteProcessMemory` 导入 → 游戏
   内部没有任何「注入/挂钩第三方模块」的辅助能力。

### 推论（对外部注入方案的确认）

> **外部注入是唯一途径**：老版本无启动器、无挂载目录、无 ini/注册表 DLL 配置、无扫描加载。这与
> `docs\04_实现方案.md` 的判断一致，推荐路径不变：
> Loader（CreateProcess/等待进程 → OpenProcess → VirtualAllocEx+WriteProcessMemory →
> CreateRemoteThread(LoadLibraryA)）→ DLL 内 `GetProcAddress("VibPluginLoaded")`（1.5 版契约可直接复用）。
> 注意：游戏带 **腾讯 TerSafe 反作弊**（`sub_8C70A0` 强制加载 CWD 下 TerSafe.dll）与 BugTrap，
> 注入方案需规避其检测（用户态注入、线程命名、避免加载器残留）。

---

## 二、关键地址表

| 地址 | 名称/性质 | 说明 |
|---|---|---|
| `0x91E6FD` | EP = `start`（MSVC CRT 启动） | GetVersionExA→GetModuleHandleA→CRT init→`_WinMain@16`，无任何模块加载逻辑 |
| `0x8C7DA0` | `_WinMain@16`（WinMain） | BugTrap 初始化（BT_SetAppName("DNF_China") 等）→ 游戏子系统初始化链，无插件扫描 |
| `0x4332B0` | DllMain（引擎对象遗留） | 反编译 = `BOOL DllMain(){ return true; }`，空壳，无加载逻辑 |
| `0x9982C8` | IAT 槽：LoadLibraryA | 唯一 LoadLibrary 导入槽（无 W/ExA/ExW） |
| `0x9982C4` | IAT 槽：GetProcAddress | 48 个调用点 |
| `0x9982A4` / `0x998294` | IAT 槽：FindFirstFileA / FindNextFileA | 仅 NPK 资源枚举与 CRT |
| `0x8C70A0` | TerSafe 加载器 | GetCurrentDirectoryA + "TerSafe.dll" 固定名，GetProcAddress("CreateObj") |
| `0x940C0C` | d3d8 加载器 | "d3d8.dll"/"d3d8d.dll" 固定名 + "DebugSetMute" |
| `0x8F8E00` | imm32 加载器 | GetSystemDirectoryA + "imm32.dll"（系统目录固定名） |
| `0x8F9150` | IME 输入法 DLL 加载器 | `ImmGetIMEFileNameA` → LoadLibraryA（Windows 报告的文件名，非游戏配置） |
| `0x8B33B0`/`0x8B3650`/`0x8B36E0` | 网络栈探测加载器 | snmpapi/ws2_32/inetmib1/Netapi32/rpcrt4 固定名 |
| `0x78C1B0` / `0x831400` | ICMP / psapi 加载器 | "icmp.dll"、"Kernel32.dll"+"psapi.dll" |
| `0x40B630` / `0x8CCC70` | NPK 资源加载器 | 'ImagePacks2/' 路径拼接 / '*.npk' FindFirstFile 扫描——**数据资源，与 DLL 无关** |
| `0x998000`-`0x998670` | DB .idata（壳重建 IAT，391 个命名槽） | 文件原始导入表已被壳销毁，运行时代码全部经此 IAT |

---

## 三、证据表

### 3.1 关键字明文扫描（`idautils.Strings` + 原始字节 + UTF-16）

| 关键字 | 定义字符串命中 | 原始字节 | UTF-16 | 代码段 xref | 说明 |
|---|---|---|---|---|---|
| us_extend_dll | 0 | 0 | 0 | — | 直接证伪 1.5 版机制 |
| us_ext | 0 | 0 | — | — | |
| plugin / addon | 0 | — | — | — | |
| extend | 7（全部游戏文本） | 5（同文本） | 0 | 6（动画/装备拓展） | 与插件无关 |
| .ini / DNF.ini / system.ini | 0 | 0 | — | — | 无 ini 驱动 |
| .dll | 95 | 100 | 1（壳区 Unicode） | 见 §3.3 | 全固定名系统/厂商 DLL |
| LoadLibrary | 3（名字串，均在数据/壳区） | 0 | — | — | 见 §3.3 调用点 |
| npklist | 0 | 0 | — | — | 老版本无此列表文件概念 |
| ImagePacks2 | 3 | 0 | — | 2（sub_40B630） | NPK 资源加载器 |

> 注：`'DispatchMessageA'` 命中 'patch' 是子串误报（Dis-**patch**-MessageA）；`.SCY` 区的
> FindFirstFileA/LoadLibraryA/GetProcAddress 字符串是壳自身的导入解析表，非游戏逻辑。

### 3.2 导入表（手工解析：文件 PE 头 + DB IAT 名字表）

- 文件 PE：ImageBase=`0x400000`、EntryPoint RVA=`0x51E6FD`、**ImportDir RVA=0x91D000 处为垃圾数据
  （壳已销毁原始导入目录）**；DB 映像基址 0x401000、min/max 0x401000..0xF3C000，`.idata` 全 0xFF。
- 真正可用的导入信息来自 IDA 加载期重建的 IAT 名字表（0x998000-0x998670，**391 槽**）：常规
  kernel32/user32/gdi32/advapi32/ole32/wininet/winmm/ws2_32/dsound/dinput8/fmod/ijl15/msvcrt 等。
- 关键结论列（是否存在）：
  | 导入 | 存在 | 说明 |
  |---|---|---|
  | LoadLibraryA | ✅ @0x9982C8 | 24 xref，10 函数 |
  | LoadLibraryW / ExA / ExW | ❌ | — |
  | GetProcAddress | ✅ @0x9982C4 | 48 xref |
  | FindFirstFileA / FindNextFileA | ✅ | NPK 资源枚举 + CRT |
  | SetWindowsHookExA/W | ❌ | — |
  | CreateRemoteThread / WriteProcessMemory / WinExec | ❌ | — |
  | RegOpenKeyExA / RegQueryValueExA | ✅ | 仅 IME 兼容/文件关联键（`sub_8BCA10` 读 HKCR 默认"application/octet-stream"、`sub_8F9300` 读 IME 键），**与 DLL 路径无关** |

### 3.3 LoadLibraryA 全部调用点（10 个函数，24 个调用指令 → FF15/FF25 + XrefsTo 双源确认）

| 调用函数 | 加载对象（字符串） | 性质 |
|---|---|---|
| `sub_78C1B0` | "icmp.dll" | ICMP ping 支持，固定名 |
| `sub_831400` | "Kernel32.dll" + "psapi.dll" | 模块 API 桥，固定名 |
| `sub_8B33B0` | "snmpapi.dll"/"inetmib1.dll"/"ws2_32.dll" | 网络协议栈探测，固定名 |
| `sub_8B3650` | "Netapi32.dll" | NetBIOS 探测，固定名 |
| `sub_8B36E0` | "rpcrt4.dll"（UuidCreate） | RPC 探测，固定名 |
| `sub_8C70A0` | 当前目录 + "**TerSafe.dll**" | 腾讯反作弊，固定名 |
| `sub_8F8E00` | System32 + "imm32.dll" | IME 支持，系统目录固定名 |
| `sub_8F9150` | `ImmGetIMEFileNameA` 返回的 IME DLL | **唯一"动态文件名"**——文件名由 Windows 输入法布局决定，非游戏配置/目录扫描 |
| `___crtMessageBoxA` | "user32.dll" | CRT 兜底 |
| `sub_940C0C` | "d3d8.dll"/"d3d8d.dll" + "DebugSetMute" | Direct3D8 调试静音，固定名 |

**目录扫描相关性（第 6 节）**：调用 FindFirstFileA 的函数集合 ∩ 调用 LoadLibraryA 的函数集合 = **∅**
（`funcs w/ .dll-string-execref=33; LoadLibrary funcs=10; FindFirstFile funcs=6; 三路交集全为 0`）。

### 3.4 壳（保护）内加载模式

- `.SCY` 段（0xF39000-0xF3C000）字符串表：kernel32/user32/advapi32/BugTrap.dll/DumpReport.dll/
  RS.dll/TenSS.dll/TenPr3.dll/dinput8/dsound/fmod/ijl15 等，xref @0xF39680-0xF39810（壳解包桩）。
- 0xE8D000-0xF33000 区：`'.\?.dll;!\?.dll;!\loadall.dll'`（Themida 系"loadall"分段加载模式）、
  `GetModuleFileNameA/LoadLibraryA/GetProcAddress/sethook/VirtualAllocEx` 名字串——壳的 API 解析表。
- 全部固定名、由壳/腾讯安全组件使用——**不是用户可用插件槽**。

### 3.5 EP / WinMain / DllMain 区域

- EP `0x91E6FD`（`start`，0x1D5 B）：GetVersionExA → GetModuleHandleA(NULL) 校验自身 PE →
  `_heap_init/_mtinit/_ioinit` → GetCommandLineA → GetStartupInfoA → `call _WinMain@16`。**全程无
  LoadLibrary、无目录枚举**。
- WinMain `0x8C7DA0`（0x26C B）：BugTrap 上报初始化（BT_SetAppName("DNF_China")、BT_SetSupportServer
  ("121.14.108.36",10000)、`http://down.dfighter.net/bug_mail/bug_...`）→ 若干子系统 init
  （sub_8FDD40/sub_8C7C40/sub_8DD550）→ 注册窗口。无插件逻辑。
- DllMain `0x4332B0`：`BOOL DllMain(){ return true; }`（0x8 B），空壳。

---

## 四、结论性判定

| 候选机制（任务书） | 判定 | 依据 |
|---|---|---|
| ① NPK 资源加载器（NpkList/ImagePacks2） | 【已证实】存在但**只是数据资源** | 'ImagePacks2/'、'*.npk' FindFirstFile 扫描，加载的是贴图/音频，不经 LoadLibrary |
| ② ini 配置驱动（DNF.ini 等） | 【已证实】**不存在** | .ini 全镜像 0 命中；WritePrivateProfile/GetPrivateProfileString 虽导入，仅为遗留 CRT/杂项，无 DLL 挂钩用途 |
| ③ 目录扫描 *.dll 自动加载 | 【已证实】**不存在** | FindFirstFile ∩ LoadLibrary 调用者交集 = ∅ |
| ④ 注册表/启动参数读 DLL 路径 | 【已证实】**不存在** | 注册表仅 IME/文件关联；EP 仅 GetCommandLineA 传参给 CRT/WinMain，无 DLL 分支 |
| ⑤ LoadLibraryA 字符串命中 | 【已证实】存在但全部固定名系统/厂商 DLL | §3.3 证据表 |

**唯一动态文件名的 `sub_8F9150`（IME DLL）也不能当插件槽**：其文件名来自 Windows 输入法布局 API，
游戏目录下放任意 DLL 只会被当作无效 IME 被 GetProcAddress 探测失败后忽略，且加载发生在输入法切换
场景，不可控。

---

## 五、下一步建议

1. **加载方案**：按 `docs\04_实现方案.md` 推荐——独立 32 位 Loader（CreateProcess-SUSPENDED 或
   等待进程 → VirtualAllocEx/WriteProcessMemory → CreateRemoteThread(LoadLibraryA)），DLL 内
   复用 1.5 版 `VibPluginLoaded` 注入契约（`GetProcAddress → 调用`）。
2. **规避反作弊**：游戏强制加载 TerSafe.dll（`sub_8C70A0`），注入线程建议用合法线程入口
   （LoadLibraryA 路径）并尽快完成挂钩；避免与 TerSafe/BugTrap 检测特征冲突；测试时注意
   TerSafe 不存在/可被替换的私服环境差异。
3. **后续基址链**：本任务无关的评分/飘字/音效链定位可并行推进（`docs\02_基址定位报告.md`）。
4. **可选加固**：如果希望"看起来像官方挂载"，可复刻 1.5 版 `DfoVibrationLoaded` 导出供启动器
   调用——但对老版本**没有**官方启动器会调它，仍须外部注入先把它弄进进程。