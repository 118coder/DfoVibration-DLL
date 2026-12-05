# 战斗数据规格：伤害计算的输入

> **先划清边界**：本文**不给伤害公式**。
> 公式（系数、运算顺序、取整规则）在 `DNF.exe` 的 VMProtect 虚拟化区里，
> 静态拿不到、运行时也没能观测到（见 `docs/engine-internals.md` §4.6）。
>
> 本文给的是**公式的输入**——全部来自数据文件，数字是 8.6 万文件全量统计出来的实测值域。
> 复刻时按这份清单准备数据，公式再另行标定。

---

## 1. 数据描述的伤害链路

把三份数据放在一起看，客户端侧参与一次伤害计算的东西是：

```
攻方装备/属性     .equ   physical attack / magical attack / equipment * attack / critical hit
      ↓
招式定义         .atk   attack type / elemental property / damage / damage bonus /
                        absolute damage / weapon damage apply / lift up / push aside …
      ↓
招式等级缩放     .skl   level property（含 <int> 占位模板）/ static data
      ↓
守方装备/属性     .equ   * defense / * resistance / hp max
      ↓
受击表现         .atk   damage reaction / attack direction / knuck back / bounce / stuck
```

`.atk` 是**判定框 + 招式参数**，`.equ` 是**双方属性**，`.skl` 是**等级到数值的映射**。
三者没有硬编码耦合——`.atk` 里只写"类型/元素/加成"，不写"伤害 = 攻击 × 系数"。

---

## 2. 攻方属性（`.equ`，40,435 个文件全量统计）

| 字段 | 覆盖文件 | 实测值域 | 值种数 |
|---|---|---|---|
| `physical attack` | 18,125 | 1 … 111 | 87 |
| `magical attack` | 17,414 | 1 … 111 | 83 |
| `equipment physical attack` | 5,750 | 1 … 891 | 605 |
| `equipment magical attack` | 5,741 | 1 … 809 | 570 |
| `physical critical hit` | 5,078 | −2 … 100 | 18 |
| `magical critical hit` | 3,818 | −2 … 100 | 12 |
| `light attack` | 65 | 3 … 40 | 13 |
| `attack speed` | 7,879 | −130 … 150 | 40 |

**注意 `physical attack` 与 `equipment physical attack` 是两个字段**：
前者值域窄（≤111）、覆盖广，后者值域宽（≤891）、覆盖窄。
合理推断：前者是**基础值/等级值**，后者是**装备加成**。二者在公式里大概率相加，
但**相加关系未证实**。

---

## 3. 守方属性（`.equ`）

| 字段 | 覆盖文件 | 实测值域 | 值种数 |
|---|---|---|---|
| `equipment physical defense` | 11,249 | 4 … 4,740 | 553 |
| `equipment magical defense` | 4,964 | 10 … 6,240 | 251 |
| `physical defense` | 6,734 | −43 … 111 | 79 |
| `magical defense` | 8,871 | −43 … 111 | 79 |
| `hp max` | 8,328 | −500 … 550 | 136 |
| `mp max` | 8,268 | −300 … 500 | 110 |
| `all elemental resistance` | 320 | −12 … 15 | 15 |
| `fire resistance` | 117 | −10 … 20 | 17 |
| `dark resistance` | 141 | 2 … 20 | 13 |
| `water resistance` | 90 | −5 … 20 | 12 |
| `light resistance` | 84 | −10 … 20 | 11 |
| `stuck resistance` | 1,910 | −10 … 80 | 12 |
| `all activestatus resistance` | 114 | 3 … 50 | 12 |

同样是**两套防御字段**并存（`physical defense` 与 `equipment physical defense`），
与攻方对称。

四种元素抗性各自独立（火/水/暗/光）+ 一个 `all elemental resistance`。
`.atk` 的 `elemental property` 只有 `no element / fire / dark / light` 四种实测值
——**没有水属性招式**，但装备侧有水抗性字段（可能是防御通用，或来自其它版本）。

---

## 4. 招式参数（`.atk`，3,852 个文件）

### 4.1 决定伤害的字段

| 字段 | 覆盖 | 实测取值 | 说明 |
|---|---|---|---|
| `attack type` | 3,809 | `[physic]` / `[magic]` / `[ignore defense]` | 选哪套攻防对 |
| `elemental property` | 3,742 | `[no element]` / `[fire element]` / `[dark element]` / `[light element]` | 选哪种抗性 |
| **`weapon damage apply`** | 3,007 | 0 / 1 | **武器攻击力是否参与**（见 4.2） |
| `damage` | 686 | −1000 … 1,000,000（94 种） | 招式基础伤害 |
| `damage bonus` | 1,841 | −2300 … 5000（89 种） | 附加伤害 |
| `absolute damage` | 167 | 0 … 40000（30 种） | 固定伤害（不受攻防影响？未证实） |
| `hit info` | 3,571 | −8 … 500（72 种，4–5 个值） | 命中信息（多值，语义未定） |

### 4.2 `weapon damage apply` 是最关键的开关

只有 0/1 两个值，覆盖 3,007/3,852 个招式。它直接决定公式里
**要不要乘武器攻击力**——技能类招式通常为 0（用技能自带伤害），普攻类为 1。

复刻时这是**第一个必须先读对的字段**：读错它，之后所有系数都谈不上。

### 4.3 决定表现的字段（不影响数值，但影响观感）

| 字段 | 覆盖 | 实测取值 |
|---|---|---|
| `damage reaction` | 3,837 | `[damage]` / `[down]` / `[none]` / `[damage except human]` |
| `attack direction` | 3,049 | `[hit horizon]` / `[hit down]` / `[hit lift up]` / `[hit horizontal]` |
| `lift up` | 3,200 | −1000 … 2000（60 种） | 浮空高度 |
| `push aside` | 3,163 | −850 … 7100（58 种） | 击退距离 |
| `knuck back` | 541 | −1 … 1000（7 种） | 硬直 |
| `bounce` | 119 | 1 … 100（3 种） | 弹跳次数/高度 |
| `stuck` | 124 | −1000 … 20（7 种） | 吸附 |
| `active status` | 825 | 0 … 60000（80 种，4–6 个值） | 施加状态 |
| `attack enemy` / `attack friend` | 3,458 / 132 | 0…1 / −1…1 | 目标阵营 |
| `hit wav` | 3,258 | 4 … 9（2 种） | 打击音效 |

---

## 5. 等级缩放（`.skl`，1,349 个文件）

| 字段 | 覆盖 | 实测 |
|---|---|---|
| `maximum level` | 1,349 | 1 … 100（9 种） |
| `required level` | 1,336 | 0 … 70（30 种） |
| `skill class` | 1,349 | 0 … 4（5 种） |
| `skill fitness growtype` | 1,349 | 0 … 5（6 种） |
| `level property` | 994 | −6 … 99（68 种数值）+ **模板串** |
| `static data` | 671 | −5000 … 2,000,000（168 种） |
| `pvp` | 940 | −1 … 7（4 种） |

### 5.1 `level property` 是"等级 → 数值"的映射

它的值有两种形态：

1. **纯数值**（68 种，−6 … 99）——直接是某一级的取值，按行对应等级；
2. **模板串**，含 `<int>` 占位符，用于技能说明文本，例如：

```
填充数增加率 : <int>\n发射速度增加 : <int>%%\n投掷时间间隔减少率 : <int>%%
```

即同一份 `level property` 既是**数值表**又是**说明模板**，`<int>` 按等级填入。
复刻技能面板时需要同时处理这两种形态。

### 5.2 `static data` 是最像"系数表"的字段

值域 −5000 … 2,000,000、168 种取值，每个技能一组。它**可能**直接就是
公式里按等级/按段的系数数组，但**没有证据**——要确认必须在运行时看它被谁读。

---

## 6. 复刻战斗需要准备什么（按依赖顺序）

1. **`.atk` 的 `weapon damage apply`** —— 决定公式分支；
2. **`attack type` + `elemental property`** —— 决定用哪套攻防/抗性；
3. **`damage` / `damage bonus` / `absolute damage`** —— 招式侧数值；
4. **`.equ` 的攻防两组字段** —— 双方属性；
5. **`.skl` 的 `level property`** —— 等级缩放；
6. **公式本体** —— 只能标定，不能读出（见第 7 节）。

## 7. 公式本体：为什么给不出

| 障碍 | 证据 |
|---|---|
| ~~在 VMP 虚拟化区~~ **已修正** | 伤害公式**已在官方服务端 `df_game_r` 解出**（见 `combat-formula.md`），不再需要从客户端找；`.tvmp` 是混合段（含 VM 引擎，见 `vmp-unpack-attempt.md` §10），不是纯数据容器 |
| 客户端不裁决伤害 | 伤害由服务端算，客户端只做表现；`docs/entrance-and-login.md` 的登录流程里没有伤害相关交互 |
| 无法运行时观测 | 客户端只到"选图界面"，进不了真正战斗（`docs/formats/ani.md` §2.14 同源限制） |

**建议**：复刻时先实现一个**结构正确、系数可调**的公式（例如
`damage = (attack × weaponApply + skillDamage) × elementFactor − defense`），
把上表所有输入接进去，再用可观测的量（血量变化、`.atk` 的 `damage` 值域）
反推系数。这比继续挖 VMP 现实得多。

---

## 8. 与其它文档的关系

| 主题 | 在哪 |
|---|---|
| 全部 14 族的字段字典（含本节所有字段的完整值域） | `docs/formats/field-dictionary.md` |
| 引擎对象与结构体 | `docs/engine-internals.md` |
| 为什么数值公式拿不到 | `docs/engine-internals.md` §4.6 |
