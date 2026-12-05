# 交接清单（第 39 轮）

> 面向"接手继续做"的人。本文只写**可执行步骤**，不重复规格内容——
> 规格在其它 20 份文档里，状态判定在 [`status-report.md`](status-report.md)。

---

## 一、十分钟把环境跑起来

### 1.1 依赖

| 用途 | 位置 |
|---|---|
| Python（带 `cryptography` + `numpy`） | `<USERPROFILE>\Desktop\DNF一键包\python\python.exe` |
| 客户端（原始未打补丁） | `<USERPROFILE>\Desktop\70S2A3-交付-20261109\client\` |
| 自研 Python 服务端 | `<USERPROFILE>\Desktop\70S2A3-交付-20261109\server\` |
| 本项目工具 | `tools\`（20+ 个探针，见第三节） |

> 注意：`DNF一键包\python` 有 `cryptography`/`numpy`，DSH 自带 python 没有。
> 需要 AES 的脚本一律用前者。

### 1.2 启动服务端

```powershell
cd <USERPROFILE>\Desktop\70S2A3-交付-20261109\server
<py> server.py --client 5382 --entrance-port 7001 --game-port 7002 `
  --game-ip 127.0.0.1 --role test01 `
  --key-file "_probe\real_keytable.bin" `
  --client-dir "<USERPROFILE>\Desktop\70S2A3-交付-20261109\client"
```

**坑（踩过）**：如果 7001/7002 已被上一个实例占用，新进程会静默绑定失败，
客户端连的其实是旧实例。启动前先确认：

```powershell
foreach($p in 7001,7002){ Get-NetTCPConnection -State Listen -LocalPort $p }
```

要清掉旧实例：`Get-Process python | Where-Object {$_.Path -like '*70S2A3*'} | Stop-Process -Force`

### 1.3 启动客户端并打门控补丁

```powershell
cd <USERPROFILE>\Desktop\70S2A3-交付-20261109\client
Start-Process DNF_unpacked.exe -ArgumentList "99?127.0.0.1?7001?1?1?01?1?0?0?0?0?1?9n2b1c8r3w8y?0?0?19847"
Start-Sleep 8
<py> ..\server\_probe\_retired_patches\force_gate.py <pid>
# 期望输出: FORCE_GATE OK: jne@0x414419 -> nop
```

约 50 秒后客户端会**自动**走完 登录 → 角色列表 → 选角 → **进城镇**，
角色带名字牌渲染（证据：`out/r37_state.png`）。不需要点任何东西。

---

## 二、两个缺口的突破路线

### 2.1 `.ani` 剩余 9.9%（12,097 个文件）

**已知事实**（四轮实验，见 `formats/ani.md` §2.13）：

- 客户端内存里**没有**整份 `.ani` 明文缓冲（1,147 MB 扫描 + 828,063 次释放钩子，0 命中）；
- 解析是**流式解密**的，解析器**尚未定位**（旧说法"在 `.tvmp` 区"已于 2026-11-17 修正，见 `vmp-unpack-attempt.md` §10）。

**路线 A（推荐）：hook PVF 读取层**

1. 在活客户端里找 PVF 读取函数。入口线索：
   - `Script.pvf` 被内存映射或整块读入，搜索内存中的 GUID `13ff9a94-…` 可定位缓存基址；
   - PVF 索引里有 216,656 条路径字符串，**明文**，可用于反查"按名字查表"的函数
     （在字符串附近下读断点，或 hook 字符串比较）。
2. 定位到"给定路径 → 返回解密后字节"的函数后，hook 其返回值，即可拿到**每一次**
   `.ani` 的明文缓冲；
3. 对该缓冲下 PAGE_GUARD / 硬件读断点 → 捕获的指令就是解析器入口；
4. 从解析器里读出它如何确定帧数 K，回填 `formats/ani.md`。

> 工具：`tools/frida_peek.py`（dump 内存并自动识别 `.ani` 头）、
> `tools/frida_memscan.py`（模式扫描）。PAGE_GUARD 的做法本会话早期用过（IMG 游标漂移那轮）。

**路线 B：不脱壳的替代**

剩余 9.9% 分布在 `equipment/character`(6,413) / `monster/newmonsters`(3,626) 等目录，
都是**技能/特效动画**。若不追求 100%，可在复刻时对这 12,097 个文件
**降级为"尽力解析 + 渲染失败则跳过"**，并把清单导出成 `unsupported.txt`。

### 2.2 战斗/技能数值公式

**已知事实**：客户端不做伤害裁决（服务端算）；公式已从官方服务端解出（见 `combat-formula.md`），旧说法"公式在 `.tvmp`"作废。

**路线 A：脱壳后静态读**

1. ~~用 VMProtect 脱壳工具（VMUnprotect / 手工 dump `.tvmp` 段）拿到未虚拟化代码~~（2026-11-17 修正：`.tvmp` 是混合段而非纯代码容器，脱壳不是读引擎的必要路径，见 `vmp-unpack-attempt.md` §10）；
2. 找 `.atk` 字段的消费点：搜索读取 `weapon damage apply` / `attack type` 的代码；
3. 反推公式。

**路线 B（成本低得多）：标定**

1. 起官方/自研服务端，制造可控战斗；
2. 用 `docs/combat-data.md` 的输入清单，采集 `(攻方属性, 招式参数, 守方属性, 实际伤害)` 样本；
3. 拟合系数——输入侧已经完整，缺的只是系数与取整规则。

> 建议先做 B：它不依赖脱壳，且能直接产出一个"可用"的公式。

### 2.3 剩下 7 个密码器

`KASUMI / Khazad / Skipjack / Multi2 / Anubis / Twofish / Noekeon`。

**已有成功先例**：packs 那边用 `proxy\x86emu.py`（最小 x86 解释器）**直接执行服务端自己的
密码函数**（`noekeon_setup@0x5aef40` / `ecb@0x5af0d7`），因为服务端实现被改过、非标准算法。

照做即可：给 `x86emu.py` 补 `call / sar / test / lea / jg`，跑
`twofish_setup@0x5af7e4` / `twofish_ecb_encrypt@0x5b01de`。

---

## 三、工具清单（`tools/`）

| 工具 | 用途 |
|---|---|
| `pe_disasm.py` | **capstone 定点反汇编**（`PE_TARGET` 环境变量指向任意 PE） |
| `pe_callers.py` / `pe_xrefs.py` | 调用点扫描（后者用原始 `E8 rel32`，不怕错位） |
| `pe_strings.py` / `pe_imports.py` | 字符串与导入表 |
| `frida_mods.py` | 活进程模块枚举（`tasklist` 对 32 位进程不可靠） |
| `frida_memscan.py` / `frida_scanpat.py` / `frida_peek.py` | 内存扫描与 dump |
| `frida_gate_chain.py` | 读门控对象链（跨运行复核） |
| `frida_gate_call.py` | **直接调用门控**，复现 25 项黑名单 |
| `frida_ani_find.py` / `frida_ani_alloc.py` / `frida_ani_free.py` / `frida_ani_boot.py` | `.ani` 缓冲区的四次搜索（全为负结果，见 §2.1） |
| `audit_docs.py` | 文档审计：失效引用 / 重复编号 / 过期标记 |
| `conformance.py` | 只给文档能否从零复现（7 项） |
| `conformance_ani.py` | `.ani` 四族全量一致性 |
| `gen_opcodes.py` / `gen_ui_model.py` / `field_dictionary.py` | 文档生成器 |
| `ai_vocab.py` / `ai_tree.py` / `ai_eval_all.py` | AI 词表 / 语法树 / 全量求值 |
| `ani_*` 系列 | `.ani` 各族布局搜索与验证 |
| `pvf_extract_all.py` / `pvf_repack_check.py` | PVF 全量解包 / 重建校验 |

### 3.1 一定要知道的坑

| 坑 | 说明 |
|---|---|
| `tasklist /m` 对 32 位进程只报 6 个 WOW64 模块 | 用 `frida_mods.py` |
| REA/Ghidra 分析调用超时 | 本环境不可改超时；用 capstone 自建工具 |
| PowerShell here-string 里反引号是转义符 | 写文档/脚本时别在 PS 字符串里塞 `` ` ``（`` `v `` = 垂直制表符） |
| `Get-Content` 默认按 ANSI 读 | 中文文档要用 `-Encoding UTF8` |
| 游戏内光标 ≈ OS 坐标 × 1.36 | 需要点击时换算；且必须先 `SetForegroundWindow` |
| Frida 反复 attach 可能弄崩客户端 | 实验前先重启客户端 |

---

## 四、数据产物位置

| 产物 | 路径 | 说明 |
|---|---|---|
| PVF 全量解包 | `out/pvf_extract/` | 216,656 个文件，176 MB |
| 解析后的脚本 | `out/pvf_parsed/*.json` | 14 族 |
| 字段字典源数据 | `out/pvf_parsed/` | 同上 |
| nengine 导出表 | `out/nengine_exports.txt` | 2,145 符号 |
| 真实抓包 | `out/live_capture_20261109.txt` | 入口服 + 游戏服登录包 |
| 客户端截图证据 | `out/r37_state.png` 等 | 城镇渲染、选图界面 |

---

## 五、继续时第一步该做什么

1. `python tools/audit_docs.py` —— 确认文档仍自洽；
2. `python tools/conformance.py` + `conformance_ani.py` —— 确认解析结论仍成立；
3. 按 §2 选一条路线。

**不要**从头重读 20 份文档：先看 [`status-report.md`](status-report.md) 的判定表，
再按需跳具体文档。
