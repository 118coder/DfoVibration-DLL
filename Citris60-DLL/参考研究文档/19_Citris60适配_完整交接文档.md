# 19 Citris60 适配 · 完整交接文档（总纲）

> 状态：**静态阶段完成，v0.1 已构建入库；待实机验证**。
> 证据链：`18` 号；时序日志：`17` 号。方法论与总架构沿用 ACT5（`16` 号文档）。

---

## 0. 30 秒现状

| 项 | 值 |
|---|---|
| 目标客户端 | `<GAME_DIR>`，16,666,624 B，md5 `bee05eaa…`，2009-06-26 构建，Themida 壳，ImageBase 0x400000 |
| 分析样本 | `exe备份\DNF.exe`（与现网客户端逐字节相同） |
| 交付物 | **`DfoVibration_Citris60.dll` v0.1**（md5 `24cefed7…`，剖面 `VIB_TARGET=6`），部署名 `DfoVibration_OLD.dll` |
| 已装锚点 | **4/13**：伤害咽喉 sub_4A5770 / 播报层 sub_54BDA0 / 通知38 0x42C9DE / 镜头震动 sub_548E20 |
| 未装锚点 | 发送器（本版无汇聚点）+ 8 个空转位；玩家全局/坐标 UNRESOLVED（实机标定） |
| 宿主 | `<GAME_DIR> V3版本\SorahkDFO-新UI版.exe`，**零改动** |
| 部署 | **已部署**（2026-10-15）：`<GAME_DIR>`（md5 与构建产物一致）；宿主 `Config.toml` 白名单已加 `<GAME_DIR>` |
| 已排除风险 | 游戏目录已有第三方 `dinput8.dll`（输入转储工具）与本项目**无冲突**，不碰它 |

**预期能力（v0.1）**：命中 / 受击 / 暴击 / DOT / 回复（咽喉标志位）+ 评分点（STYLE/TECHNIC）+ 怪物死亡（通知38）+ 技能震屏（镜头震动）。**暂缺**：结算类（通关/评级）、走位移动（等玩家全局标定）。

## 1. 与 ACT5 的版本差异速查

| 维度 | ACT5 | Citris60 |
|---|---|---|
| 客户端年代 | 2010-01 | **2009-06**（引擎世代介于 ACT1/ACT5 之间） |
| 加密四件套 | 0x1274818/1C、sub_402100、0x400000 | **0x1298BC8/BCC、sub_402180、0x400000**（公式同构） |
| 伤害咽喉 | sub_4ACC00（cdecl 6 参） | **sub_4A5770（cdecl 6 参，同布局，stub13）** |
| 播报层 | sub_555D60（a2=6/7） | **sub_54BDA0（a2=6/7，同码）** |
| 通知38 | loc_431386（262 例表） | **0x42C9DE（245 例表 @0x438438，case38 结构同构）** |
| 镜头震动 | sub_552CF0（this+F4/F8） | **sub_548E20（this+EC/F0，同构 -8）** |
| 统一发送器 | sub_44D460（775 调用者） | **无**（状态串在状态机函数，暂 UNRESOLVED） |
| 玩家全局 | dword_10B2FDC/FE0（已定案） | **未定位**（静态无线索，实机标定） |
| 命中合并窗 | 35ms | 35ms（沿用，实机再调） |
| 模块映像上界 | 0x227E000 | **0x13E5000** |

## 2. 构建 / 部署 / 验证 / 回退

```bat
:: 构建（剖面 VIB_TARGET=6）
DLL源码\build_citris60.bat    :: → release\DfoVibration_Citris60.dll

:: 部署（宿主零改动，部署名 DfoVibration_OLD.dll）
DLL源码\install_citris60.bat                    :: 默认 <GAME_DIR>
::  或 install_citris60.bat "其他客户端目录"
::  已有 DfoVibration_OLD.dll 自动备份为 .citrisbak

:: 回退（30 秒）
copy /y "<GAME_DIR>" "<GAME_DIR>"
```

部署前 `tasklist | findstr /i "DNF Sorahk"` 查进程；**绝不覆盖运行中的文件**。
启动确认（`<GAME_DIR>`）：

```
[hook] target=Citris60 anchors=13
[hook] idx=1 OK 0x0054BDA0 len=6
[hook] idx=8 OK 0x004A5770 len=5
[hook] idx=9 OK 0x0042C9DE len=6
[hook] idx=12 OK 0x00548E20 len=6
[hook] idx=0 UNRESOLVED in Citris60 -> skip   (2..7,10,11 共 9 个)
hooks installed: 4/13 (Citris60)
tick hooks=1 shm_ok=1 push=N mv=0 hm=K hev=X hgrp=Y font a=.. h=.. sp=.. dot=..
```

- `sig mismatch -> REFUSE` = 保护生效（地址与现网 exe 不符），不是失败——出现即回报。
- 战斗日志看 `[f] a5=XX`（命中 0x01 / 受击 0x02 / 回复 0x04 / 状态 0x08 / 特殊 0x10 / DOT 0x20）、`[sd] broadcast a2=6/7`（评分）、`[shake]`（技能震屏）、`[die]`（怪物死亡）。

## 3. 下一步（实机阶段）

1. **v0.1 实机验收**：DLL 已就位；确保宿主白名单含 Citris60 路径（⚠ `Config.toml` 由宿主 GUI 自动管理——若 2026-10-15 的手改条目被宿主退出时回写覆盖，需在宿主 GUI 里重新添加 `<GAME_DIR>`）→ 起服务端（启动器【开始游戏】）→ 进副本打怪 → 核对启动日志 + 手柄实震（分职业分场景：近战/远程、群怪/单体、城镇/副本）。
2. **玩家全局标定（v0.2，启用走位震动）**：
   - CE：城镇/副本走路时扫变化的 float 对 → 对象基址 → 找指向它的全局（副本源+城镇源应为相邻成对，参考 ACT5 0x10B2FDC/0x10B2FE0）；
   - 或在剖面填候选全局后开 `VIB_POS_PROBE=1`（dfovib_old.c），跑 [pos] 探针对比字段变化 → 回填 `TGT_PLAYER_OBJ / TGT_PLAYER_XOFF / TGT_PLAYER_YOFF`；
   - 坐标偏移不要套 ACT5 的 0x16C/0x170（2009 客户端结构不同），必须实测。
3. **结算类（可选）**：钩 0xA9F499（VICTORY 串 push 点）附近，需自写 stub（重放 `push offset` 前后指令）；或接受暂缺。
4. 每版入库 `release_backup\`；用户确认手感 OK 才标稳定版。

## 4. 排障总账

（空，实机阶段追加。宿主侧既有经验见 `16` 号 §9：评分点需关「风暴期静音评分族」、移动强度 100 已内置。）

## 5. 流程纪律

沿用 vib-mod：一次一事四步闭环（patch→构建→字节验证→部署）；数据先于假设；每版入库 `release_backup\`；签名校验 + UNRESOLVED 哨兵 + 只 hook 普通指令开头。
