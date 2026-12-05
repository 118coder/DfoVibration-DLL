# 17 Citris60 适配 · 调研日志（时序记录，边做边写）

> 目标客户端：`<GAME_DIR>
> 分析样本：`E:\DOF LX\DfoVibration_OLD_Citris60\exe备份\DNF.exe`（与游戏目录当前 exe 逐字节相同，见 §0.2）
> 方法论：复用 ACT5 适配三步法（P0 加密四件套 → P1 玩家对象 → P2 hook 锚点），见 `16` 号文档 §0.5
> 本文是时序流水账；地址定案证据汇总在 `18` 号，总纲/构建/部署在 `19` 号。

---

## 2026-10-15 会话 1：摸底

### §0.1 客户端画像

| 项 | 值 |
|---|---|
| 文件 | `<GAME_DIR> |
| 大小 | 16,666,624 B |
| md5 | `bee05eaa381efba7f9d314f8aac63a82` |
| PE 时间戳 | **2009-06-26 05:12:56 UTC**（介于 ACT1 2008-06-17 与 ACT5 2010-01-08 之间 → 引擎世代更接近 ACT5 侧） |
| ImageBase | 0x00400000，32 位（machine 014C） |
| 节表 | `fbqmbgvw`(0x401000+0xEFD000 主代码) / `.rsrc` / `mttishuk` / `dxqzthqh` / `atzlxlsm` / `.mackt` / `.avui` —— Themida 壳特征（乱序节名 + .mackt/.avui） |
| 入口点 | 0x00C6043F |
| 模块映像上界（VIB_IMAGE_HI 候选） | 0x013E4036 → 取 0x013E5000 |

### §0.2 三个 exe 变体关系【已证实】

| 文件 | md5 | 大小 | 说明 |
|---|---|---|---|
| 游戏目录 `DNF.exe`（当前在用） | `bee05eaa…` | 16,666,624 | **与 `exe备份\DNF.exe` 完全相同** |
| `exe备份\DNF.exe`（参考项目自带） | `bee05eaa…` | 16,666,624 | 同上 → 静态分析样本=现网客户端 |
| 游戏目录 `DNF.exe.before-avatar-20261011-040618.bak` | `3ff14cfd…` | 16,662,528 | 10-11 换补丁前的旧版 |

两版差异：仅 **7 字节**（VA 0x009EA69F–0x9EA6A6，一次 `mov ecx,[ebx]; call X` → `call Y; nop nop` 的调用重定向补丁）+ 当前版多一个 54 字节 `.avui` 节。对锚点定位无影响；**签名一律取当前 exe（bee05eaa）**。

### §0.3 IDA 库

- 现成库：`ida研究资料\DNF_Citris60.i64`（256,745,924 B，2026-10-06 建）。原库只读，分析在副本 `work\ida_citris\Citris60_copy.i64` 上进行（沿用 ACT5 纪律）。
- 库 ↔ exe 对应性：待用 `retrieve_input_file_md5()` 核对（probe C60-1）。
- IDA：`G:\Program Files\IDA Professional 9.4\idat.exe`（批处理模式 `-A -S脚本 -L日志`）。

### §0.4 游戏目录已有第三方文件盘点（避免冲突）

| 文件 | 身份 | 与本项目关系 |
|---|---|---|
| `dinput8.dll`（114,688 B，10-09） | 独立的输入转储/补分代理（串特征 `dinput8_dump` / `dinput8_noscorefix` / `%s\dinput8.dll`），只导出 DirectInput8Create | **不是震动项目的代理，不占用也不冲突**。震动 DLL 走宿主（SorahkDFO）auto_inject 注入路径，部署名 `DfoVibration_OLD.dll`，与此文件互不干扰。**绝不动它** |
| `launch_citris.exe` / `Citris60-Launcher.exe` | 启动器（拉起 DNF.exe） | 宿主注入认进程名 `DNF.exe`，不受启动方式影响 |
| `DNF.exe.i64`（游戏目录里） | 别人做的 IDA 库（10-06） | 不动它；本项目用自己的副本 |

### §0.5 部署路径确认

宿主：`E:\网页小工具\DfoVibration V3版本\SorahkDFO-新UI版.exe`（存在，含 `Config.toml`/`Vibration-ACT.toml` 等）。
ACT5 先例：DLL 以 `DfoVibration_OLD.dll` 之名放客户端目录，宿主 auto_inject 匹配进程名 `DNF.exe` 注入 → Citris60 同路径，**宿主零改动**（协议不变）。

### §0.6 客户端启动方式备注

游戏由 `Citris60-Launcher.exe`（或 `launch_citris.exe`）拉起 `DNF.exe`，服务端是本地 `Citris 60 Data`（17001/17002/10005 端口）。实测时需先起服务端再进游戏（用启动器【开始游戏】即可）。

---

## 2026-10-15 会话 1：静态定位 + v0.1 构建（同日续）

### §1.1 定位成果总览（细节与反汇编证据在 `18` 号）

| 项 | 结果 | 方法 |
|---|---|---|
| P0 加密四件套 | **全部定案**：ctx=0x1298BC8、key=0x1298BCC、解算器=sub_402180、容量=0x400000 | 唯一立即数 0xA1B2C3D4 全库扫描（probe C60-1）→ 解算器全量反汇编（C60-3） |
| P2 伤害咽喉 | **sub_4A5770**（cdecl 6 参，stub13，14 调用点） | RTTI→CNRDNumberObject vftable 0xD23654→ctor sub_4A5350→唯一调用者（C60-4/5/6） |
| P2 播报层 | **sub_54BDA0**（cmp 6/7 同码） | HK_STYLE/HK_TECHNIC 宽串引用点（c60_scan1.py + C60-7） |
| P2 通知38 | **0x0042C9DE**（245 例跳转表 case38） | switch 表逐例读取 + RTDynamicCast/IRDMonster 结构确认（C60-8） |
| P2 镜头震动 | **sub_548E20**（102 调用点） | 调用方特征 `mov ecx,[reg+114h]` 收敛扫描（ACT5 侧交叉验证 82 处命中已知函数） |
| P2 发送器 | 未定位（无汇聚式发送器，负结果） | 结算串收敛在状态机函数（thiscall/跳转表），非 cdecl 广播 |
| P1 玩家全局/坐标 | 未定位（保持 UNRESOLVED 哨兵） | CNUser 构造链 + 成对全局存储扫描均无定论 → 实机 CE/[pos] 标定 |

### §1.2 方法论备忘（对 07 号文档的增量）

1. **镜头震动定位法升级**：入口序言法（ACT5 用 `55 8B EC 8B 45 0C`+调用者数）在本版本失效（640 候选）。新方法：扫调用方 `mov ecx,[reg+114h]`（相机句柄取用）+ push×2 + call 的收敛目标，ACT5 侧先用已知函数验证模式（82 处命中 0x552CF0）再套到目标 exe——**交叉验证式迁移**比裸模式匹配可靠。
2. **正则陷阱**：字节正则里写 `14` 是 ASCII 字符 '1''4' 不是 0x14——浪费一轮空结果（教训已记）。
3. **IDA switch_info_t**：IDAK 9.4 无 `elsize`/`get_elsize()` 成员，跳转表元素大小直接按 dword 硬编码。
4. **IDA 字符串列表不可信**（本库仅 4024 条）：锚串定位一律 exe 裸扫（双编码）再回 IDA 查函数。

### §1.3 产出物

- 剖面：`DLL源码\vib_target_old.h` 增 `VIB_TARGET_CITRIS60=6` 段；引擎 5 处条件改 `>= VIB_TARGET_ACT5`。
- 构建：`build_citris60.bat` → `release\DfoVibration_Citris60.dll`（md5 `24cefed7…`）；字节级验证通过；ACT1 重建零回归；入库 `release_backup\DfoVibration_Citris60_v0.1_静态四锚_20261015.dll`。
- **部署（同日完成，游戏进程未运行时执行）**：
  - DLL → `<GAME_DIR> 复核一致）；
  - 宿主 `E:\网页小工具\DfoVibration V3版本\Config.toml` 白名单追加 `'<GAME_DIR>'`；
  - ⚠ 注意：该 Config.toml 由宿主 GUI 自动管理（手改内容可能在宿主下次保存时被覆盖）——若发现白名单条目消失，在宿主 GUI 里重新添加；游戏目录已有第三方 `dinput8.dll` 未触碰。
- 预期启动日志：`[hook] target=Citris60 anchors=13` + `idx=1/8/9/12 OK` + `idx=0 UNRESOLVED -> skip` + `hooks installed: 4/13 (Citris60)`。

### §1.4 下一步（实机阶段，需用户配合）

1. 部署 v0.1 → 宿主（`E:\网页小工具\DfoVibration V3版本\SorahkDFO-新UI版.exe`）开 auto_inject → 启动 Citris60 进副本。
2. 核对日志：无 `sig mismatch -> REFUSE`；打怪看 `[f] a5=XX`（标志位标定）、`[shake]`、`[die]`、`[sd] broadcast a2=6/7`；宿主侧看手柄是否震（命中/技能/评分/死亡）。
3. 玩家全局标定：CE 扫走路 float 坐标对 → 对象基址 → 回推全局；或填候选全局后开 `VIB_POS_PROBE=1` 跑 [pos] 探针 → 回填 `TGT_PLAYER_OBJ/XOFF/YOFF` → 启用走位震动（v0.2）。
4. 若结算类（通关/评级）需要震动：钩 0xA9F499 附近（VICTORY 串 push 点），需自写 stub。

---

## （以下随分析进度追加）
