# DfoVibration_S4A12 项目索引

版本：**S4A12**（S4 系列；与 S1A12 是两套完全不同的体系）
建立：2026-12-09
状态：**PE 逆向被壳阻塞**（详见 `研究文档/目标识别与加壳分析_20261209.md`）

> **2026-12-23 审计**：截至审计时本地仍无 `DLL源码/` 内容、无新源码/新文档（最后更新 2026-12-09）；2026-12-14/15 的全目录复核与四版震动复核均确认 S4A12 未定位、未制作 DLL。本文件路径已改为 `<PROJECT_DIR>` / `<LX>` 占位。

## 目录说明

| 目录/文件 | 用途 |
|---|---|
| `exe备份/` | 目标镜像副本（`DNF.exe`，25,228,288 B，MD5 `e78a2e0d…`）；解包后放 `DNF.unpacked.exe` 同目录 |
| `参考_现场现有插件/` | 现场原件留档：`GameGaurd.ini`（含 `[Plugins]`）、`DfoVibration.ini`、`Config.toml`（宿主）、旧的 `DfoVibration.dll.bak` |
| `研究文档/` | 分析结论（目标识别、加壳、锚点表、覆盖矩阵） |
| `work/` | 工具与脚本：`dumper32.py`（运行期 dump，已自测） |
| `DLL源码/common/` | 预留：`s4a12_addrs.h`（锚点表，待解包后生成）、`vib_protocol.h` |
| `DLL源码/prod/` | 预留：`dfovib.c` / `hooks.c` / `hooks_asm.s` / `build.bat` |
| `DLL源码/release/` | 预留：产物 `DfoVibration.dll` |
| `release_backup/` | 历史产物备份 |
| `发布包/` | 交付打包 |
| `开发文档/` | 过程记录 |
| `IDA库/` | 预留（本项目默认不建 IDA 库，走 pefile+capstone 直读） |

## 当前唯一阻塞点

`exe备份/DNF.exe` 是**加密壳**（前 12 节 raw=0，负载熵 7.99，`55 8B EC` 命中 0）。
静态拿不到任何代码字节。**必须先拿到运行期解包镜像**：

```bash
# 用户先启动客户端到登录界面，然后：
python "<PROJECT_DIR>\work\dumper32.py" --name DNF.exe \
       --out "<PROJECT_DIR>\exe备份\DNF.unpacked.exe"
```

拿到后按 `研究文档/目标识别与加壳分析_20261209.md` §6 的 13 条清单逐条锚定。

## 与其它版本的关系

| 版本 | 家族 | 可否平移锚点 |
|---|---|---|
| 90JP | ARAD（日服 90 级） | 只可平移**结构签名模板** |
| 90CNX / 95CN | 国服 90/95 | 同上 |
| S4A21 | S4 | 同上；但 `.text` 差 9 MB，**绝对地址不可平移** |
| **S4A12** | S4 | 本目标 |

## 现场事实（需用户确认）

- `GameGaurd.ini [Plugins]` 目前只有 `PreventMinimize` / `86JP` / `MultiInstance`，
  **没有 DfoVibration**；现场那个 89 KB 的 `DfoVibration.dll` 处于"未被加载"状态。
- 适配落地时要么加 `Plugin3=DfoVibration.dll`，要么走独立 Loader（同 S4A21 的做法）。
