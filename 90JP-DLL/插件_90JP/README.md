# 手柄震动采集插件 (DfoVibrationJP) — 标定版 v0.1.0

> **历史归档：当前结论见 技术文档_90JP_全量_20261223.md**（本文描述的是 v0.1.0 标定版，不是当前 v2.0.1-poll 主线。）

## 这是什么

把 90JP 客户端（`ARAD.exe` / 私服控制台名「终末之光：前」）内的战斗事件**只读**采集到命名共享内存，
由外部宿主 **SorahkDFO / DfoVibration-V3**（Rust）读取、合成震动、经 XInput 驱动手柄马达。

**不改游戏数据、不发送游戏包、不写游戏内存、不 hook 游戏代码**（本标定版连 hook 都没有）。
删除本目录即完全还原。

## 安装位置

```text
ARAD/
└─ arad-extend-dll/
   └─ 手柄震动/                 <- 本目录（可任意改名）
      ├─ version.json
      ├─ DfoVibrationJP.dll
      ├─ DfoVibrationJP.dll.arad.json
      └─ README.md
```

由客户端官方插件机制加载：登录器（`AradServer` 控制台）→ **DLL 管理** → 重新扫描 → 启用。
启用后**下一次启动客户端**时才加载（本插件按规范不提供热重载功能键）。

## 插件导出（ARAD 官方 ABI）

| 导出 | 签名 | 说明 |
|---|---|---|
| `AradPluginInitializeV1` | `uint32_t __cdecl (const AradPluginHostV1*)` | `LoadLibraryExW` 返回后由桥调用；线程/配置都建在这里 |
| `AradPluginShutdownV1` | `uint32_t __cdecl (uint32_t timeout_ms)` | 桥给最多 5000ms；未按期内退出则返回 `ERROR_TIMEOUT` 并保留代码映射 |

与同目录生态的 `AradRapidFire.dll`（ARAD 按键连发）导出名逐一一致。
依赖只有 `KERNEL32.dll`（与 `AradEnemyHpPercent.dll` 同级），**不引入 UCRT/MSVCRT**，符合"插件不加载其他模块"的规范。

## ⚠ 当前状态：标定版（只打日志，不发事件）

90JP 与 90US 是相近但**不同**的构建，资料里 90US 的内存地址**不能直接用在 90JP 上**。
所以本版把"地址是否命中"做成可观测的第一步：

1. 启动时逐项校验 90US 候选地址，输出 `[ANCHOR]` 日志（`OK` / `*** INVALID ***`）；
2. 运行期间每 1.2 秒输出候选全局槽快照 `[PROBE]`，并对位置对象做 `[SCAN]`；
3. `emit_events = false`：**不发任何震动事件**，避免用错地址导致乱震或崩溃；
4. 标定完成后：把实测地址写进 `anchors.h`、把 `collector_set_emit()` 改成 `1`，重新编译即成为正式采集 DLL。

### 测试步骤（一次即可）

1. 登录器 DLL 管理中**启用**「手柄震动采集 (标定版)」，启动客户端并进入一个**有怪物的副本**。
2. 依次做：站桩普攻 20 下 → 被怪打几下 → 放一个技能 → 跑动一段 → 打完一只怪。
3. 退出客户端，把 `ARAD/aradLog/` 下的这些文件发回：
   - `DfoVibrationJP.log` （插件自己的日志，**最重要**）
   - `client-N-bridge.log` （桥日志，确认 `USER_DLL_READY` 里有我们的 DLL）

### 日志怎么读

| 行 | 含义 |
|---|---|
| `[ANCHOR] n2500_ptr slot=0x04294CE8 -> obj=0x... OK` | 该候选地址在 90JP 上仍然有效 → 可直接用 |
| `[ANCHOR] n2500_ptr slot=0x04294CE8 -> obj=0x00000000 *** INVALID ***` | 地址不同，需要按方法重定位 |
| `[ANCHOR] fn_font_init @0x00E010E0 *** NOT CODE ***` | 函数锚点不同 |
| `[ANCHOR] valid_mask=0x...` | 一次性总览：哪些锚点可用 |
| `[PROBE] glob 0x04294CE8 = 0x...` | 候选槽的实时值；攻击/移动时**值变化**的槽就是真地址 |
| `[SCAN] pos? 0x0418Axxx x=.. y=..` | 位置对象候选（跑动时 x/y 应连续变化） |
| `[HB] alive tick=...` | 插件存活心跳 |

## 重定位方法（若 `INVALID` 较多）

按研究资料 `07_逆向方法论与地址速查.md` 第一部分第五节「换版本适配速查」：

1. **P0 加密体系四件套**：加密表基指针全局 / 密钥全局 / 槽解算器 / 槽注册器；
2. **P1 玩家对象 + 核心计数器**：玩家对象全局指针、HP/MP 槽偏移、坐标偏移、被击计数器、评分对象；
3. **P2 hook 锚点**：入口前 16 字节必须是普通指令（**绝不可 E8/E9/JMP rel32 开头**）。

交付格式三件套：**地址 + 反汇编证据 + 一句话确认理由**。
`anchors.h` 的 `US_*` 常量就是这轮的"已知起点"，改完重编译即可。

## 数据通路

```text
ARAD.exe (+ DfoVibrationJP.dll)
  只读轮询 → VibEvent{type,strength,tick,reserved}
           → Local\DfoVibrationShm (VibShm + 256KB 环形队列, CAS)
                    │
SorahkDFO / DfoVibration-V3 (Rust, 独立进程)
  15ms 轮询共享内存 → 60 参数槽合成 → XInputSetState → 手柄马达
```

共享内存协议与 90US 版**逐字节一致**（`common/vib_protocol.h`：magic `0x564F4656`、version 2、
`VEV_*` 0-25 事件），所以**宿主不需要任何改动**。

## 构建

```bat
build_jp.bat        :: LLVM-MinGW x86, 输出 release\DfoVibrationJP.dll
```

本机可直接构建（工具链路径见脚本内 `TOOL=`）。

## 已知未定项（诚实清单）

| 项 | 状态 |
|---|---|
| 全部游戏内地址（全局槽/函数锚点） | **未验证**，待首次实机日志 |
| `AradPluginHostV1` 精确字段布局 | **推测**：教程要求的 `arad_user_plugin.h` 未随客户端发布，本版按教程文字 + 已有的 `AradRapidFire.dll` 导出名复刻；代码按 `struct_size` 防御性读取，字段不匹配只会少打日志、不会崩 |
| 插件是否能被桥扫描到 | 待实机确认（`arad-extend-dll` 旧目录机制 vs 新版 MOD ZIP 机制，教程两者都提到） |
| emit 后的震动手感 | 待标定完成后按 90US 规范调参 |

## 免责

本插件仅做**本地单机只读采集**，用于驱动本地手柄震动反馈。不修改任何游戏数据、不参与网络通信、不影响服务端判定。
