# AI 决策脚本格式（`.ai` / `.aic`）

> 规模：4,006 个 `.ai` + 370 个 `.aic` = 4,376 个文件，全部解析成功。
> 数据来源：`tools/ai_vocab.py` 全量统计，产物 `out/ai_model/ai_vocab.json`。

---

## 1. 与引擎的关系

`nengine.dll` 只提供**通用状态机接口** `IFsm`（`AddState` / `Transition` / `Update`，
共 10 个方法），而 DNF 的怪物 AI 实际不是状态机，而是**嵌套决策树**：

```
[think] [<取值源>] `<谓词>` <参数>
    [true]
        ...（动作或下一层判断）
    [false]
        ...
```

引擎的 `IFsm` 服务于别处（如动作状态），**AI 的"逻辑"完全在这 4,376 个文本文件里**。
这对复刻极为有利：不需要反编译，只需要实现这套 DSL 的解释器。

---

## 2. 语法

```
[ai pattern]                       ← 决策树根
    [think] [source] `pred` args   ← 条件节点
        [true]                     ← pred 为真
            [return] n             ← 返回槽号
        [false]                    ← pred 为假
            [think] ...            ← 可继续嵌套
    [/think]                       ← 关闭条件
```

实际规则比初看复杂，以下四条都是全量核对过的：

1. **`[true]` / `[false]` 没有闭标签**。true 块在遇到 `[false]` 或 `[/think]`
   时结束；false 块在 `[/think]` 处结束。
2. **两种分支顺序都存在**：常见 `[true]…[false]`，也大量存在 `[false]…[true]`。
3. **条件可以链式嵌套**（没有 `[true]` 标记）：

   ```
   [think] [void] `get random()` 0.0 100.0
       [think] [last result] `<=` 30.0     ← 直接接下一个条件
           [true]  [return] 0
           [false] [return] -1
       [/think]
   [/think]
   ```

   语义是"先算随机数，再拿结果做比较"。
4. **标签与内容可以同行**（`[true]\t[think]\t[void] ...`），所以必须
   **按 token 解析，不能按行解析**。

### 2.1 参数个数（全量实测，固定不变）

| 谓词 | 参数个数 | 含义 |
|---|---|---|
| `is the skill in cooltime()` | 1 | 技能槽编号 |
| `is target in attack area()` | 4 | `x y w h` |
| `get random()` | 2 | `lo hi` |
| `<=` / `>=` / `%>=` … | 1 | 与常量比较 |

### 2.2 指令一览（全量计数）

| 指令 | 次数 | 作用 |
|---|---|---|
| `[return] n` | 14,959 | 返回整数槽 |
| `[think]` | 14,152 | 条件 |
| `[/think]` | 14,146 | — |
| `[true]` | 12,845 | 真分支 |
| `[false]` | 12,656 | 假分支 |
| `[on attack]` | 920 | 受击时触发 |
| `[import ai] \`xxx.ai\`` | 893 | **引用另一个 AI 脚本** |
| `[return str] \`name\`` | 793 | 返回**具名动作**（如 `combo`/`knee`） |
| `[check use skill] n` | 623 | 取值源：技能 n 是否可用 |

### 2.3 无谓词的条件：查询与赋值

`[think]` 后面**不一定有反引号谓词**。这时取值源自己就是查询，参数跟在后面：

| 写法 | 语义 | 出现 |
|---|---|---|
| `[think] [hit] 1` | 是否被击中 | 122 |
| `[think] [attack success] 1` | 上次攻击是否命中 | 115 |
| `[think] [target state] 4.0` | 目标状态是否等于 4 | 187 |
| `[think] [my attack] 5` | 自己的攻击编号 | 32 |
| `[think] [check use skill] 26` | 技能 26 是否可用 | 147 |
| `[think] [check party buff on] \`priest\`` | 队伍增益是否在（**字符串参数**） | 11 |
| `[think] [set party member] 1` | **赋值**：把 AI 变量 `party member` 设为 1 | 39 |
| `[think] [set target monster] …` | 赋值：设定当前目标 | 15 |
| `[think] [set friend monster] / [set friend character]` | 赋值：设定友方目标 | 11 / 9 |

即 `[set …]` 是**对 AI 内部状态的写入**，其余是**带参查询**。
`[check key cooltime] \`icedrop\`` 也属于后者（按键名作字符串参数）。

### 2.4 运算符

`==` `!=` `<` `>` `<=` `>=`，以及百分比前缀形式 `%` `%<` `%>` `%<=` `%>=`。
裸 `%`（59 次）在语料里只跟在 `[my hp down]` 后面，本实现按"阈值"处理
（等价 `>=`）；这一点**没有独立证据**，属于近似。

---

## 3. 取值源（19 个，左侧 `[source]`）

| 取值源 | 次数 | 含义 |
|---|---|---|
| `[void]` | 8,840 | 谓词自身返回布尔，无左侧值 |
| `[last result]` | 1,709 | 上一条 `[think]` 的结果（用于链式比较） |
| `[hp]` | 534 | 自身 HP 百分比 |
| `[target distance]` | 239 | 到目标距离 |
| `[my level]` | 147 | 自身等级 |
| `[mp]` | 86 | 自身 MP 百分比 |
| `[cube item number]` | 60 | 消耗品数量 |
| `[my hp down]` | 59 | HP 下降量 |
| `[check key cooltime]` | 54 | 按键冷却 |
| `[command]` | 44 | 玩家指令 |
| `[second type]` | 28 | 次要类型 |
| `[party member hp]` | 28 | 队友 HP |
| `[check party buff on]` | 22 | 队伍增益是否在 |
| `[state]` | 12 | 状态 |
| `[map index]` / `[distance]` / `[combo]` / `[my state]` / `[target state]` | 各 1–4 | 地图/距离/连击/状态 |

---

## 4. 谓词（58 个）

### 4.1 数值比较（12 个）

`<=` (1021)、`>=` (841)、`==` (118)、`<` (85)、`>` (41)、
`%>=` (366)、`%<=` (227)、`%` (59)、`%<` (38)、`%>` (11)

`%` 前缀表示**按百分比比较**（配合 `[hp]` / `[mp]`）。

### 4.2 区域判定（6 个）

| 谓词 | 次数 | 说明 |
|---|---|---|
| `is target in attack area()` | 2,881 | 4 参数矩形 |
| `number of in attack area()` | 293 | 区域内目标数 |
| `enemy number of in attack area()` | 191 | 区域内敌人数 |
| `is target in attack area_box()` | 37 | 盒形判定 |
| `is target in attack area_surround()` | 5 | 环绕判定 |
| `is target object in area()` | 4 | 对象在区域内 |

### 4.3 技能与动作（3 个）

| 谓词 | 次数 |
|---|---|
| `is the skill in cooltime()` | **4,042** |
| `is attack action enable()` | 125 |
| `is in range()` | 147 |

### 4.4 随机（2 个）

| 谓词 | 次数 |
|---|---|
| `get random()` | 803 |
| `check random()` | 414 |

### 4.5 其他

`damage check()` (44)、以及少量出现在特定怪身上的自定义名字
（`priest`、`vine`、`icedrop`、`hold`…）。

---

## 5. `[return]` 的取值

| 值 | 次数 | 推断含义 |
|---|---|---|
| `-1` | 6,970 | **不动作 / 继续判断** |
| `0` | 2,025 | 第 0 个动作槽 |
| `1` | 1,400 | 第 1 个 |
| `2`–`31` | 递减 | 第 n 个动作槽（与 `[skill]` / `[quick skill]` 的列表顺序对应） |
| `-2` / `-3` / `-5` | 2 / 4 / 1 | 特殊值（少见） |
| `100` | 3 | 特殊值 |

分布形态（0 最多、按序号递减）符合"槽位编号"的解释。

---

## 6. 其他段落

| 段落 | 次数 | 作用 |
|---|---|---|
| `[ai pattern]` | 4,371 | 决策树本体 |
| `[quick skill]` | 370 | 快捷技能列表 |
| `[skill]` | 368 | 技能列表（与 `[return]` 的槽号对应） |
| `[key stream]` | 369 | 按键序列 |
| `[quick item]` | 366 | 快捷道具 |
| `[equipment]` | 366 | 装备 |
| `[minimum info]` | 369 | 基础属性 |
| `[additional character status]` | 369 | 附加属性 |
| `[targeting bonus]` | 369 | 索敌加成 |
| `[character status rate]` | 339 | 属性成长率 |
| `[speech on situation]` | 338 | 情境台词 |
| `[skill correction]` | 238 | 技能修正 |
| `[custom skill level]` | 146 | 自定义技能等级 |
| `[death tower item]` | 126 | 死亡之塔掉落 |
| `[independent drop]` | 99 | 独立掉落 |
| `[limit passiveobject]` | 73 | 限制被动物件 |
| `[key cooltime]` | 64 | 按键冷却 |
| `[party member]` | 32 | 队友配置 |

`[ai pattern]` 里共出现 **11,001 个 `[true]` 和 10,675 个 `[false]`** 分支。

---

## 7. 带注释的实例

摘自 `aicharacter/chn_aic/magician/pink_clock_girl/ai/ai_pattern4.ai`：

```
[ai pattern]

[think] [mp] `%>=` 20                 ← 自身 MP 百分比 >= 20
	[true]
		[think] [void] `is target in attack area()` 20.0 20.0 13.0 13.0
		                              ← 目标是否在 20×13 的判定区内
			[true]
				[return] -1            ← 不动作（把机会让给下一层/其他 AI）
			[false]
				[think] [void] `is target in attack area()` 90.0 90.0 22.0 22.0
					[true]
						[think] [my level] `is in range()` 29 32
							[true]
								[think] [target state] 0.0
									[true]
										[think] [void] `is the skill in cooltime()` 4
											[true]
												[think] [void] `get random()` 0.0 100.0
													[think] [last result] `<=` 35.0
														[true]
															[return] 3
```

读法：MP 够、目标在近区 → 不出手；否则目标在远区、等级在 29–32、
目标处于状态 0、4 号技能在冷却、随机数 ≤35 → 返回 3 号动作。

---

## 8. 解析器与验证

`dnf/ai.py` 已实现完整解析器（token 化 → 递归下降 → AST）。

| 验证项 | 结果 |
|---|---|
| 文件数 | 4,376（4,006 `.ai` + 370 `.aic`） |
| 解析异常 | **0** |
| 原始 `[think]` 计数 | 14,152 |
| 解析出的条件节点 | **14,140**（99.9%） |
| 不匹配文件 | **2 个**（格式本身异常） |
| 条件节点 / 返回节点 / 具名返回 | 14,140 / 14,959 / 792 |
| 最大嵌套深度 | 25 |

99.9% 的 `[think]` 都能被解析成条件节点，说明语法模型是完整的——
剩下 2 个文件是真格式错误，不是理解偏差。

解析结果示例（`aicharacter/atgunner/gale2/ai/action.ai`）：

```
[think] [void] `is target in attack area()` 200 200 100 100
  [true]
    [think] [void] `is target in attack area()` 150 150 20 20
      [true]  [import ai] `fight.ai`
      [false] → gale / runner / -1
  [false]
    → robotics / gale / runner / -1
```

读法：目标在 200×100 内 → 若在 150×20 内则**交给 `fight.ai` 处理**，
否则按技能可用性依次返回 `gale` / `runner`；目标不在范围内则走
`robotics` / `gale` / `runner`。

## 9. 求值器与语义验证

`dnf/ai_eval.py` 实现了谓词语义与一个 `World` 抽象接口，用 `MockWorld`
（全假/全零）把全部 4,376 个脚本跑了一遍：

| 结果 | 脚本数 | 占比 |
|---|---|---|
| 返回整数槽（`[return] n`） | 3,414 | 78.0% |
| 返回具名动作（`[return str]`） | 82 | 1.9% |
| 转交其它 AI（`[import ai]`） | 229 | 5.2% |
| 无分支命中（合法"不动作"） | 620 | 14.2% |
| **因未实现谓词卡住** | **31** | **0.7%** |

**85.1% 的脚本在模拟世界里跑出了具体结果，只有 0.7% 卡在未实现的谓词上。**

这说明语义模型基本完整：如果谓词理解错了，绝大多数脚本会走进
`unknown` 或在解析阶段就失败，而不是给出槽号。

### 9.1 剩余 0.7% 的构成

| 项 | 数量 | 原因 |
|---|---|---|
| `damage check()` | 14 | 语义未知（可能是"本次是否受到伤害"） |
| `[void]` 后接空谓词 | 9 | 文件本身格式异常 |
| 其它零散 | 8 | 罕见组合 |

### 9.2 `none` 的含义

14.2% 的脚本在"全部条件为假"的模拟世界里没有任何分支命中。
这在语义上是**合法的**——AI 这一帧就是"不动作，继续观察"，
不是模型缺失。真实运行时会按实际世界状态走进某个分支。

### 9.3 复刻 AI 需要做什么

1. 实现四个原语：**取值源求值**、**谓词求值**、**分支**、**返回**。
2. 提供世界查询接口：目标位置/状态、自身 HP/MP/等级、技能冷却表、
   区域内目标计数。
3. `[return] n` 映射到 `[skill]` 列表第 n 项；`[return str] \`name\``
   映射到具名动作；`[import ai]` 递归交给另一个脚本。

**不需要反编译引擎**——决策逻辑是数据，引擎只提供查询和动作执行。
这是整个客户端里"逻辑"部分最容易复刻的一块。
