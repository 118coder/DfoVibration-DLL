# DNF 5.382 客户端解析 · 交付包

> 生成日期：2026-11-09
> 内容：22 份中文规格文档 + 解析库 + 100 个工具脚本 + 精选验证产物
> 规模：147 文件 / 11.13 MB

---

## 一、先看这里

| 你想干什么 | 打开 |
|---|---|
| **了解做到哪一步了** | [`docs/status-report.md`](docs/status-report.md) ← **从这里开始** |
| 找某份规格 | [`docs/README.md`](docs/README.md)（总索引） |
| 接手继续做 | [`docs/handover.md`](docs/handover.md)（十分钟重建环境 + 突破路线） |
| 知道还剩什么没解 | `docs/status-report.md` 第五节 |

---

## 二、包里有什么

```
DNF-5.382-解析交付-20261109/
├─ README-从这里开始.md      ← 本文件
├─ docs/                     22 份中文规格文档（0.40 MB）
├─ dnf/                      解析库，12 个模块（0.07 MB）
├─ tools/                    100 个脚本（0.32 MB）
└─ artifacts/                13 个精选产物（10.34 MB）
```

### 2.1 文档（22 份）

| 类别 | 文档 |
|---|---|
| **格式** | `formats.md`（NPK/IMG）、`pvf-runtime.md`、`formats/ani.md`、`formats/ai.md`、`formats/script-text.md`、`formats/field-dictionary.md`（1,807 行字段字典） |
| **引擎** | `engine-model.md`、`engine-internals.md`、`engine-api.md`、`ui-model.md`、`combat-data.md` |
| **协议** | `protocol.md`、`opcodes.md`、`client-dispatch.md`、`entrance-and-login.md` |
| **过程/索引** | `README.md`、`status-report.md`、`handover.md`、`master-plan.md`、`conformance.md`、`architecture.md`、`login-chain-70s2a3.md` |

### 2.2 库（`dnf/`）

```python
from dnf.client import Client          # 统一入口
from dnf.npk import Npk                # NPK 容器
from dnf.img import Img                # IMG 精灵
from dnf.pvf import Pvf                # PVF 容器（读 + 重建）
from dnf.script import Script          # 20 种文本脚本
from dnf.str import StrTable           # .str 本地化
from dnf.ani import parse as ani_parse # .ani 动画（四族）
from dnf.ai import parse as ai_parse   # AI 决策树
from dnf.protocol import parse_c2s, parse_s2c, build_c2s
```

### 2.3 工具（`tools/`，100 个）

- **反汇编**：`pe_disasm.py`（capstone 定点）、`pe_callers.py`、`pe_xrefs.py`、`pe_strings.py`、`pe_imports.py`
- **活进程**：`frida_mods.py`、`frida_memscan.py`、`frida_peek.py`、`frida_gate_chain.py`、`frida_gate_call.py`、`frida_ani_*.py`
- **验证**：`conformance.py`、`conformance_ani.py`、`audit_docs.py`
- **生成器**：`gen_opcodes.py`、`gen_ui_model.py`、`field_dictionary.py`、`ai_*.py`
- **PVF/ANI 批处理**：`pvf_extract_all.py`、`pvf_repack_check.py`、`ani_*` 系列

### 2.4 精选产物（`artifacts/`）

| 文件 | 说明 |
|---|---|
| `nengine_exports.txt` | 2,145 个导出符号（115 KB） |
| `paths.txt` | PVF 里 **164,757 条唯一路径**（9.8 MB） |
| `live_capture_20261109.txt` | 真实抓包：入口服 7 帧 + 游戏服登录包 |
| `r37_state.png` | 客户端进城镇、角色渲染的证据截图 |
| `s2a3_client2.png` | 客户端在游戏内的证据截图 |
| `ai_vocab.json` / `interfaces.json` / `ani_probe/*.json` | AI 词表、引擎接口模型、`.ani` 各轮实验数据 |
| `npk_key.json` | NPK 名称密钥 |

---

## 三、**没有**带什么，以及怎么再生成

包体只有 11 MB，因为**没有带大体积派生数据**。原始数据在
`<USERPROFILE>\Desktop\70S2A3-交付-20261109\client\`（客户端 3.4 GB，含 `Script.pvf`）。

| 没带 | 体积 | 怎么再生成 |
|---|---|---|
| PVF 全量解包（216,656 文件） | 168.6 MB | `python tools/pvf_extract_all.py` |
| 解析后脚本（14 族 JSON） | 110.1 MB | 见 `field_dictionary.py` 用法 |
| PVF 索引解密二进制 | 16.5 MB | 由 `dnf/pvf.py` 直接读 |
| PVF 重建验证产物（2× `Script.*.pvf`） | 336 MB | `python tools/pvf_repack_check.py` |

这些都能从客户端自带的 `Script.pvf`（172 MB）重新生成，不需要额外来源。

---

## 四、一分钟自检

需要 Python 3.10+（`cryptography`、`numpy`）。环境里的可用运行时：
`<USERPROFILE>\Desktop\DNF一键包\python\python.exe`

```powershell
cd DNF-5.382-解析交付-20261109
<python> tools/audit_docs.py          # 文档审计：应报 0 失效引用、0 重复编号
<python> tools/conformance.py         # 只给文档能否从零复现：应 6/6 通过
<python> tools/conformance_ani.py     # .ani 四族全量（约 10 分钟）
```

**路径已可移植**（实测从桌面包直接跑通）：

| 脚本 | 路径来源 |
|---|---|
| `audit_docs.py` | 自动取脚本同级的 `../docs`，可用 `DNF_DOCS` 覆盖 |
| `conformance.py` | 客户端取 `DNF_CLIENT`；解包数据取 `DNF_EXTRACT`，缺省为脚本同级 `../out/pvf_extract` |
| `conformance_ani.py` | 同上（`DNF_EXTRACT`） |

样例：

```powershell
$env:DNF_CLIENT  = 'D:\path\to\client'
$env:DNF_EXTRACT = 'D:\path\to\out\pvf_extract'
<python> tools/conformance.py
```

`out/pvf_extract` 需要先用 `tools/pvf_extract_all.py` 从客户端的 `Script.pvf` 生成（见第三节）。

---

## 五、当前状态（一句话版）

| 目标 | 状态 |
|---|---|
| 1) 全部文件格式规格 | ✅ 全覆盖；`.ani` **90.1%**（剩 9.9% 已证明需 VMP 脱壳） |
| 2) 引擎层逻辑 | 渲染语义（结构）/ UI / AI / 战斗**输入** ✅；战斗**公式** ❌（VMP） |
| 3) 网络协议 | ✅ **完成**（563+607 官方包名、25 项门控黑名单、入口/登录字节级） |

两个缺口的**同一个根因**：`DNF_unpacked.exe` 的 VMProtect 虚拟化区（`.tvmp` 8.9 MB）。
证据链与突破路线见 `docs/status-report.md` 第五节、`docs/handover.md` 第二节。

---

## 六、质量措施

| 措施 | 结果 |
|---|---|
| 可复刻性检查（只给文档从零实现） | **6/6 通过**；`.ani` 四族逐族数字与文档**完全一致**（96,425 / 7,043 / 6,525 / 257 = 110,250） |
| 文档审计 | 0 失效交叉引用 / 0 重复编号 |
| 负结果入档 | 8 条已排除方向，避免重复劳动 |
| 关键实验可重跑 | 100 个探针脚本 |
