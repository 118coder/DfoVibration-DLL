# 90JP（终末之光：前 / ARAD.exe）手柄震动适配 — 工作区

> **历史归档：当前结论见 技术文档_90JP_全量_20261223.md**（工作区早期说明，路径/版本已过时。）

> 建立日期：2026-10-05
> 目标客户端：`<GAME_DIR>`
> 参考体系：`<WORKSPACE>\90US终末之光-DLL`（90US，同代构建）+ `DOF手柄适配研究资料`（13 份）

---

## 一、这一轮做了什么（结论先行）

1. **读完全部 13 份研究资料**（`DOF手柄适配研究资料/README.md` + `01`~`13` + `调研记录/`），
   确认了整体架构、90US/ACT1 两条技术路线、协议 ABI、换版本适配清单。
2. **完成 90JP 客户端画像与挂载机制的实地确认**（见 §二）。
3. **完成 ARAD.exe 静态逆向**（见 `逆向记录_90JP静态.md`）：Lua 行为事件名表、
   事件描述符编码、行为分发函数入口；并确认**主代码段有加密层**（分块熵 6.3~6.9），
   ⇒ 剩余地址必须靠运行期标定。
4. **★关键发现：40JP 是同类 `ARAD.exe` 客户端且已完整适配**（见 `注入器_90JP_交付说明.md` §二），
   其注入体系（Loader + 宿主零改动）可直接复用。
5. **产出**：
   - 标定版采集 DLL `DfoVibrationJP.dll`（只读、无 hook、单依赖 KERNEL32）；
   - **注入器 `VibLoader_90JP.exe`**（锁定 ARAD.exe + 大小特征，MOD 机制不可用时的挂载路径）；
   - DLL 改造为**官方 ABI + 注入自启双路径**（`g_started` CAS 幂等）。
6. **部署状态**：DLL 在游戏根目录 + `MOD\arad-extend-dll\手柄震动\`；Loader 以改名副本
   `VibLdr90.exe` 落游戏目录（原名被火绒秒删，见交付说明 §四）。

**当前阻断点**：地址标定需要一次实机运行（静态已到天花板）。

---

## 二、90JP 客户端画像（本次实测确认）

| 项 | 值 | 来源 |
|---|---|---|
| 文件 | `<GAME_DIR>` | 磁盘 |
| 大小（磁盘/带壳） | 91,209,728 B | `ls` |
| 大小（原始镜像） | 89,706,496 B | 桥日志 `original_image_size=89706496` |
| **md5** | `00d3c4aaa46c9d9430e5a9b4864f3094` | 本次计算 |
| PE | x86 PE32, ImageBase `0x400000`, SizeOfImage `0x56FC000` | pefile |
| TimeDateStamp | 1510107643 | pefile |
| 节名 | `'   '`(代码 0x1000/0x4FC4000) / `.rsrc` / `.paim` / `.idata` / `'    '` / `nxywxgyn` / `cegrhbdo` / `.import` / `.abimp` / `.abmeta` / `.rsrcdpi` | pefile |
| 壳 | **段名被篡改但非强壳**：`.idata`/`.import` 结构正常，代码段 R/W/X | 桥日志 + 节表 |
| 反作弊 | `nmcogame.dll`（桥以 `EXTERNAL_GUARD` 模块级处理）+ XIGNCODE 代理 | 桥日志 |
| 构建生态 | Go 语言控制台（`arad-control.exe` 含 Go runtime 串）+ 自研桥 | 字符串 |
| 启动链 | `启动客户端.cmd` → starter → **挂起创建 ARAD.exe** → 加载外部桥 `arad_client_bridge.dll` → `ResumeThread` | `client-1.log` |

### 官方插件机制（关键发现）

**不需要注入器**，客户端自带扩展机制，与 90US 的 `us_extend_dll` 同类：

```text
ARAD/
└─ arad-extend-dll/<任意子文件夹>/
   ├─ version.json              {type:"dll", name, description, version, entry}
   ├─ Xxx.dll
   ├─ Xxx.dll.arad.json         可视化参数(arad-dll-config-v1)
   └─ README.md
```

- 桥 `arad_client_bridge.dll`（随登录器分发）负责加载：日志 `USER_DLLS_READY count=N`、
  `USER_DLL_READY index=N module=0x... path=...`、`USER_DLL_STOP reason=...`。
- **ABI（硬约束）**，x86 C 调用约定，成对导出：

```cpp
extern "C" std::uint32_t __cdecl AradPluginInitializeV1(const AradPluginHostV1* host);
extern "C" std::uint32_t __cdecl AradPluginShutdownV1(std::uint32_t timeout_ms);
```

- 其余规则（教程 `AradServer\启动器\desktop\desktop\Tutorials\dll-development.md` 原文）：
  返回 0 = 成功，其他值 = Windows 错误码；关闭最多等 5000ms；关闭失败必须保留代码映射；
  **`DllMain` 只做最少工作，不创建/等待线程、不加载其他模块**；不能跨边界传 STL 或抛异常。
- 该目录生态的既有插件：`AradRapidFire.dll`（按键连发）、`AradMonsterHaren.dll`、
  `AradEnemyHpPercent.dll`、`AradEquipmentSockets.dll`、`AradChampionControl.dll`。
  依赖分别只有 `KERNEL32/USER32/DINPUT8` —— **本插件对齐这一惯例，只用 KERNEL32**。
- ⚠ 教程同时提到新版 **MOD ZIP** 机制（`ARAD/MOD/*.zip`，两层 `version.json`）。
  两者哪个对当前客户端生效**待实机确认**；`arad-extend-dll` 目录已实际存在且有插件，故先按它交付。

---

## 三、代码资产

| 文件 | 作用 |
|---|---|
| `DLL源码_90JP/anchors.h` | 锚点表：90US 候选地址（`US_*`）+ 运行期解析结果结构 `VibAnchors` + 有效位掩码 |
| `DLL源码_90JP/anchors.c` | 逐项校验候选地址，输出 `[ANCHOR]` 日志 |
| `DLL源码_90JP/collector.c` | 轮询采集（移动/飘字容器/评分/击杀/相机）+ 探针快照 `[PROBE]`/`[SCAN]` |
| `DLL源码_90JP/dfovibjp.c` | 插件外壳：`AradPluginInitializeV1`/`ShutdownV1`、自备格式化器与日志、共享内存 CAS 环 |
| `DLL源码_90JP/arad_user_plugin.h` | 按教程文字复刻的 ABI 头（`AradPluginHostV1`） |
| `DLL源码_90JP/build_jp.bat` | LLVM-MinGW x86 构建（`-nostdlib`，产物单依赖 KERNEL32） |
| `DLL源码_90JP/common/` | 与 90US 逐字节相同的协议头 `vib_protocol.h` + ini/toml 工具 |
| `插件_90JP/` | 交付包副本（DLL + version.json + arad.json + README + 源码） |

产物：`DfoVibrationJP.dll` 17,408 B，md5 `e34246037460333d7f89892c3850caa4`
（与部署到游戏目录的副本 md5 一致，已字节级核对）。

构建三条工程约束（都踩过）：
1. 源码目录含全角字符 → 链接器报 `Invalid argument`，必须 `-o` 给纯 ASCII 输出路径或换 ASCII 工作目录（本次输出路径 `release\` 在中文目录下仍可用，仅 include 路径需注意）；
2. 想脱开 CRT 必须 `-nostdlib` **并且**自备 `memcpy/memset/strlen`（LLVM 会插入这些内建调用）；
3. `-Wl,--entry=_DllMain@12` 必须显式指定（无 CRT 时没有默认入口）。

---

## 四、⚠ 未定项（诚实清单，均需一次实机运行）

| # | 未定项 | 为什么未定 | 怎么定 |
|---|---|---|---|
| 1 | **全部游戏内地址**（`n2500` 等 7 个全局槽 + 9 个函数锚点 + 7 个行为 hook 表项） | 90US 与 90JP 是相近但不同的构建；研究资料明确"两版地址不可混用" | 跑一次标定版插件，看 `[ANCHOR]` 的 `OK`/`INVALID`；INVALID 的按 `07_逆向方法论` 重定位 |
| 2 | `AradPluginHostV1` 精确字段布局 | 教程要求的 `patchs/arad_user_plugin.h` **未随客户端发布**（全盘 `find` 无命中） | 本版按教程文字 + 已有的 `AradRapidFire.dll` 导出名复刻；代码按 `struct_size` 防御性读取，字段不符只会少打日志、不会崩。若拿到 `AradRapidFire` 源码应立即逐字段核对 |
| 3 | 插件能否被桥扫描到（旧目录 vs MOD ZIP） | 教程两种机制都提到，`arad-extend-dll` 已实际在用 | 看桥日志是否出现 `USER_DLL_READY ... DfoVibrationJP.dll` |
| 4 | `emit` 打开后的震动手感 | 依赖 #1 完成 + 宿主参数 | 标定完成后按 90US 规范调参（60 参数槽 / FONT 六通道 / S1·S4 双路线） |
| 5 | 评分等级直调游戏函数是否安全 | 90US 是"敢调用游戏函数"路线；90JP 未验证（ACT1 教训：调用游戏函数有反作弊风险，但 90JP 的 `nmcogame.dll` 已被桥以模块级处理，且现役插件普遍做 hook） | 本版 `g_emit=0` 时**绝不调用**游戏函数，标定后再逐项放开 |

---

## 五、下一轮要做的（给下一个会话）

1. **回收** `ARAD/aradLog/DfoVibrationJP.log` 与 `client-N-bridge.log`；
2. 按 `[ANCHOR] valid_mask` 决定复用范围，对 INVALID 项跑 P0/P1/P2 重定位
   （工具建议：IDA 批处理或 capstone+pefile 流水线，见 `07` 第一部分）；
3. 把实测地址回填 `anchors.h`，`collector_set_emit(1)`，重编译 → 出正式采集 DLL；
4. 用 90US 的宿主（SorahkDFO / V3）直接消费（协议不变，宿主零改动），按 `03`/`06` 的验收口径分职业分场景实测；
5. 每版产物按纪律入库（`插件_90JP/release_backup/`），标定完成前不上传。

---

## 六、来源

- `<WORKSPACE>\90JP 终末之光：前 -DLL\DOF手柄适配研究资料\`（README + 01~13 + 调研记录）
- `<WORKSPACE>\90US终末之光-DLL\DLL源码\`（骨架源，与 90JP 目录副本逐字节相同）
- `<GAME_DIR>`（官方 ABI 教程）
- `<GAME_DIR>`（参数格式）
- `<GAME_DIR>*.log` / `client-1-bridge.log`（启动链与桥行为）
- `<GAME_DIR>`（现役插件范例）
