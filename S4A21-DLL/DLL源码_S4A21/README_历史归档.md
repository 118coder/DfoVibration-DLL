# 历史归档：DLL源码_S4A21（v0.1 / v0.8 标定版 + recovery 实验）

> **2026-12-23 审计结论**：本目录是 S4A21 的**旧一代**工程（`vib_dll.c` + `hooks.c` + `probe_stubs.s`，
> 11 个探针、`vib_collect` 6ms 轮询冲刷、`DfoVibrationS4A21.ini` 的 `Diag/DiffSec/PdumpSec/MarkKey/ShakeEvent/...` 体系），
> **不是当前生产实现**。当前实现是 `../src/`（R2 重写：锚点表驱动、回调直接入环、每探针汇编桩、VEH/UEF 崩溃取证、
> 冷启动稳定闸门、非阻塞日志队列、相机震动 a8 门禁），权威说明见 `../技术文档_S4A21_全量_20261223.md`。

## 本目录里有什么

| 文件 | 说明 |
|---|---|
| `vib_dll.c` / `hooks.c` / `hooks.h` / `probe_stubs.s` / `s4a21_addrs.h` | v0.1/v0.8 旧工程源码（上游 main 中保存的较早快照） |
| `DfoVibrationS4A21.ini` / `build_s4a21.bat` / `selftest_host.c` | 旧工程配置与构建/冒烟脚本 |
| `vib_protocol.h` | 旧工程附带的协议头副本（与 `../src/common/vib_protocol.h` 不是同一份：本文件 7,788 B，含宿主设置结构；当前契约是 `../src/common/vib_protocol.h`，3,313 B） |

## 本地未合并的实验/恢复文件（明确不入库）

以下文件存在于本地工作区 `E:\DOF LX\DfoVibration_S4A21\DLL源码_S4A21\`，但属于 2026-12-08 的恢复实验，
**本轮（2026-12-23）未合入待提交工作树**，避免与 R2 `src/` 混淆：

- `recovery_runtime.c`、`recovery_patch.h`、`recovery_stubs.s`、`recovery_verify.c`、`recovery_verify.s`、`build_recovery.cjs`
- `backup_recovery_20261208/`、`*.bak_*`、`*.perfmod_*`、`release/`（旧 DLL/日志/release 产物）
- 本地较新的 `hooks.c` / `vib_dll.c` / `s4a21_addrs.h`（含 2026-12-08 恢复修复与 2026-12-14 PE 区间注释修正）

## 与当前实现的关键差异（避免拿旧结论套新代码）

| 项 | 旧 `DLL源码_S4A21/` | 当前 `src/`（R2） |
|---|---|---|
| 探针数 | 11（含 idx9 setter `0x0198CEF0`、idx10 font、TextOutW 等） | 10 个表项：hit/back/die/rank/hp/move/startmap/shake/dstr(默认禁用)/font |
| 震屏通道 | `0x0198CEF0` 场景 setter / 汇聚点轮询，`ShakeEvent=21/22/23` | `0x0198F580` 相机震动收口；`[Camera] Event=22` 默认，21=VEV_KILL，0=关 |
| 事件写入 | `vib_collect` + 6ms 轮询冲刷 | 游戏线程回调直接写共享环；仅 FONT 按 50ms 聚合 |
| 配置键 | `Diag/DiffSec/PdumpSec/MarkEnable/ShakeEvent/CritShake/LegacyFont/FontHook/FontSkipRet/ProbeSkip` | `EmitEvents/LogLevel/LocalActorId/HooksEnable/Probes/Aerial` + `[Camera] Event` |
| 崩溃处理 | recovery 实验（未完成） | VEH+UEF 取证 + 解壳稳定闸门 + 非阻塞日志队列 |
| 地址表 PE 区间 | 上游快照 `0x03029000/0x04E2A000` 是按 ImageBase 0x400000 换算的**正确 VA**；本地 2026-12-14 改成 `0x02C29000/0x04A2A000`（实际是 RVA）属误改，未合并 | `../src/s4a21_addrs.h` 以 `dnf.unpacked.crtfix.exe` 为准（`CODE_END 0x03029000` 正确） |

> 需要查旧版实验结论时请回本地工作区；本仓库只保留上游已存在的历史快照与这份说明。
