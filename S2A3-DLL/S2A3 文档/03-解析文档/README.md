# DNF 5.382 客户端解析文档 · 总索引

> 22 份文档 / 7,795 行 / 约 411 KB。
> 所有结论都标注了是**实测**、**反汇编实证**还是**推断**；已排除的假设也留在文档里。
> **交付状态与完成度判定见 [`status-report.md`](status-report.md)。**

---

## 一、按目标分类

### 1) 文件格式与数据

| 文档 | 内容 | 验证度 |
|---|---|---|
| [formats.md](formats.md) | NPK / IMG / 通用格式总览 | ✅ 全量校验 |
| [pvf-runtime.md](pvf-runtime.md) | **PVF 容器**：加密、索引、重建 | ✅ 216,655 文件、重建 SHA256 一致 |
| [formats/script-text.md](formats/script-text.md) | 文本脚本 + `.str`、**逐值编码探测** | ✅ 含韩文字节区间判据 |
| [formats/ani.md](formats/ani.md) | **`.ani` 动画**：四个族、块结构、tag 表 | ⏳ **90.1%**（110,250/122,347），数值合理性 99.04% |
| [formats/ai.md](formats/ai.md) | **AI 决策树**：语法、58 谓词、19 取值源、求值器 | ✅ 4,376 文件 0 解析错误，求值 85.1% |
| [formats/field-dictionary.md](formats/field-dictionary.md) | **14 族 / 8.6 万文件的字段字典** | ✅ 字段类型、取值域、最常见值、字符串表解析 |

### 2) 引擎

| 文档 | 内容 | 验证度 |
|---|---|---|
| [engine-model.md](engine-model.md) | 27 个接口 / 312 个类的子系统分解、资源管线映射 | ✅ 导出表 |
| [engine-internals.md](engine-internals.md) | **反汇编实证**：`CNAni` 8 字节帧、`STKEYFRAME` 19 字段、**`STANIFRAME` 40 字节全局静态缓冲**、`CNAnimation` 读写格式、主程序导入面 615 项 | ✅ capstone 定点反汇编 |
| [engine-api.md](engine-api.md) | 2,145 个导出 / 312 类的 API 清单 | ✅ 导出表 |
| [ui-model.md](ui-model.md) | **UI 模型**：21 个控件类 / 263 个方法、四态按钮、纹理类≈IMG 像素格式、为什么 UI 不能靠 `.ui` 还原 | ✅ 导出表 |
| [server-reverse.md](server-reverse.md) | **服务端逆向**：`df_game_r` 未加壳、`.map` 92k 符号、伤害管线函数名、按 `.pdata` 定位函数的可用方法 | ✅ 已定位到伤害函数 |
| [combat-formula.md](combat-formula.md) | **战斗伤害公式（服务端实证）**：减伤曲线 `def/max(def+lv*k,1)`、伤害倍率链、`STComputeDamageVariable` 字段偏移、常量 C=0.01 | ✅ 反汇编 |
| [combat-data.md](combat-data.md) | **战斗数据输入**：伤害链路的 5 段、攻方/守方/招式/等级缩放全部字段的实测值域、`weapon damage apply` 开关、公式为何给不出 | ✅ 8.6 万文件统计 |

### 3) 协议

| 文档 | 内容 | 验证度 |
|---|---|---|
| [protocol.md](protocol.md) | 帧格式、自定义 CRC、14 图密码、真实抓包 | ✅ + 真实流量 |
| [opcodes.md](opcodes.md) | **563 noti + 607 cmd 官方名**、25 项门控黑名单 | ✅ 官方服务端枚举 + 活体实测 |
| [client-dispatch.md](client-dispatch.md) | 客户端收包四层结构、noti 表、op2 案例、**黑名单独立复现** | ✅ 活体探针 |
| [entrance-and-login.md](entrance-and-login.md) | 入口四命令、时间戳密钥、`0x03`/`0x12` 记录、Garena 令牌、`session` 类型门控 | ✅ 官方服务端对打 |

### 4) 过程与运维

| 文档 | 内容 |
|---|---|
| [architecture.md](architecture.md) | 客户端整体架构 |
| [login-chain-70s2a3.md](login-chain-70s2a3.md) | **怎么把客户端跑进游戏**（可复现步骤） |
| [vmp-unpack-attempt.md](vmp-unpack-attempt.md) | **VMP 脱壳尝试**：工具选型、32 位 vmemu 移植、PEB 环境模型、1.2 亿指令实测、卡在两处、镜像未变 | ⛔ 未完成 |
| [门控决策-20261117.md](门控决策-20261117.md) | **门控决策记录（一页纸）**：打掉 vs 留着的最终结论＝**留着**；carrier 补丁仅调试用；含四个重新评估触发条件 | ✅ 决策 |
| [master-plan.md](master-plan.md) | 路线图、完成矩阵、剩余缺口、已排除方向 |
| [handover.md](handover.md) | **交接清单**：十分钟重建环境、两个缺口的突破路线、工具与坑、数据产物位置 |
| [status-report.md](status-report.md) | **交付状态报告**：三项目标的逐项判定、两个缺口的同源根因、判定标准 |
| [conformance.md](conformance.md) | **可复刻性检查**：只给文档能否从零写出解析器（**7/7 通过**，`.ani` 四族数字逐个一致）|

---

## 二、已验证的核心数字（可直接引用）

| 对象 | 数字 |
|---|---|
| NPK | 1,184 文件 / 60,507 条目 / 49,866 唯一路径 / 0 名字错误 |
| IMG | 7,222,589 图像记录 / 554,550 链接 / 精确 99.991% / 游标落 EOF 99.985% |
| PVF | 216,655 文件 / 154,552,278 B / 0 失败；重建 SHA256 完全一致 |
| `.ani` | 110,250/122,347 = **90.1%**；521,515 帧 + 59,623 块；数值合理性 99.04% |
| AI | 4,376 文件 0 解析错误；14,140 条件节点；求值 85.1% 出具体结果 |
| 字段字典 | 14 族 / 86,486 文件 / 203+95+57+52+177+65+123+687+53+88+19+56+54+3 字段 |
| 协议 | 563 noti + 607 cmd 官方名；25 项门控黑名单（本项目独立复现） |

---

## 三、还剩什么没解开（诚实清单）

| 缺口 | 为什么难 | 需要什么 |
|---|---|---|
| `.ani` 剩余 9.9%（12,097 个） | 帧数**不在文件里**；解析器**尚未定位**（旧说法"在 VMP 区"已修正：`.tvmp` 是混合段，解析器应在明文 `nsn`，见 `vmp-unpack-attempt.md` §10），且 `.ani` 是**流式解密**（1,147 MB 扫描 + 82 万次释放钩子均 0 命中） | 在明文 `nsn` 里定位解析器，或 hook PVF 读取层 |
| ~~伤害/技能数值公式~~ | ✅ **已解出**：不在客户端（不做裁决），在官方服务端 `df_game_r`（ELF32，未 strip，未加壳） | 见 [`combat-formula.md`](combat-formula.md) |
| 门控为何拒 op2 | 判定代码是 **VMP 运行时生成到堆**的，每次运行地址都变 | 只能补丁绕过（`0x414419` → 6×NOP） |
| 14 图中 7 个密码器 | 只影响用到对应 opcode 的包 | 用 `x86emu` 跑服务端自己的函数 |
| `noti29`（START_MAP）真实布局 | 服务端字段顺序与客户端读取顺序不一致 | 按已反编译的读序重建 |
| 堆上记录表 `0x058E61A0` 的语义 | 只知道 32 字节一条、有 `0x72xx`/`0x80xx` 规律 | 继续逆向 |

---

## 四、怎么复现关键实验

### 4.1 把客户端跑进游戏

见 [login-chain-70s2a3.md](login-chain-70s2a3.md)。要点：自研 Python 服务端（7001/7002）
+ 客户端 `DNF_unpacked.exe` + 运行后立刻打 `force_gate.py`。

### 4.2 工具（`tools/`）

| 工具 | 用途 |
|---|---|
| `pe_disasm.py` / `pe_callers.py` / `pe_xrefs.py` / `pe_strings.py` / `pe_imports.py` | capstone 定点反汇编、调用点扫描、字符串与导入表（`PE_TARGET` 环境变量指向任意 PE） |
| `frida_mods.py` / `frida_memscan.py` / `frida_scanpat.py` / `frida_peek.py` | 活进程模块枚举、内存扫描、地址 dump 并自动识别 `.ani` 头 |
| `frida_gate_chain.py` | 读门控对象链（可跨运行复核） |
| `frida_gate_call.py` | **直接调用门控**，独立复现 25 项黑名单 |
| `gen_opcodes.py` | 从官方枚举生成 `opcodes.md` |
| `field_dictionary.py` | 生成 `field-dictionary.md` |
| `ai_vocab.py` / `ai_tree.py` / `ai_eval_all.py` | AI 词表统计、语法树、全量求值 |
| `ani_*` 系列 | `.ani` 各族布局搜索与验证 |

### 4.3 库（`dnf/`）

`npk.py` `img.py` `pvf.py` `script.py` `str.py` `ani.py` `ai.py` `ai_eval.py` `protocol.py` `client.py` `cli.py`

---

## 五、阅读建议

- **想理解格式** → 先 `formats.md`，再按需跳 `pvf-runtime.md` / `formats/ani.md`
- **想理解协议** → `protocol.md` → `opcodes.md` → `client-dispatch.md` → `entrance-and-login.md`
- **想理解引擎** → `engine-model.md`（结构）→ `engine-internals.md`（实证细节）
- **想自己复现** → `login-chain-70s2a3.md` + `tools/`
- **想知道进度和阻塞** → `status-report.md`（判定标准 + 逐项完成度）+ `master-plan.md`
