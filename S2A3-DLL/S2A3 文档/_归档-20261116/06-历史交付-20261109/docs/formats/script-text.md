# PVF 文本脚本格式（.act/.atk/.aic/.equ/.stk/.skl/.qst/.etc/.map/.mob/.til/.obj/.ai）

> 状态：**已解析**。这类文件占 PVF 的绝大部分（216,656 个文件里除 `.ani` 外几乎全部）。
> 解析器：`dnf/script.py`（`Script` 类）。

---

## 1. 编码（第 16 轮：改为**逐值**探测）

**同一个文件里可能同时有中文和韩文**，所以"一个文件选一个编码"必然错。
实际观测：`.equ` 的 `[name]` 有时是 `<3::name_x>`（走字符串表，中文），
有时是**内联的韩文原文**（`비노슈 머리장식`）；同一批文件里两者并存。

因此正确做法分两步：

1. **按 latin1 解码整份文件**（字节一一对应 U+0000–U+00FF，无损）；
   结构（`[section]`、键名、数字）全是 ASCII，不受影响。
2. **对每个字符串值单独探测编码**（`dnf/script.py::salvage`）。

探测规则：

| 判据 | 选择 |
|---|---|
| 纯 ASCII | 原样 |
| 所有双字节的**首字节 ∈ 0xB0–0xC8、尾字节 ∈ 0xA1–0xFE** | **EUC-KR**（韩文音节的特征区间） |
| 其它 | 按解码质量打分取最高（GBK 通常胜出） |

为什么需要字节级判据：字符级打分无法区分"谚文音节"和"汉字"——两者都算
"好字符"，所以韩文被 GBK 误解码成一串罕见汉字时反而得分不低
（实测 `비노슈 머리장식` 被解成 `厚畴酱 赣府厘侥`）。而 GBK 中文经常使用
0xB0–0xC8 之外的首字节，用区间就能把两者分开。

修正前后对比（同一批装备）：

| | 结果 |
|---|---|
| 修正前 | `厚畴酱 赣府厘侥`（韩文被 GBK 误解） |
| 修正后 | `비노슈 머리장식`（正确） |
| 中文装备 | `分离的痛苦项链`、`武士的勇气项链`（正确） |

`.str` 表也做了同样的容错改进：候选编码统一用 `errors="replace"` 解码，
替换字符（U+FFFD）重罚，避免一个非法字节把整份 GBK 文件判给 EUC-KR。

---

## 2. 通用结构

```
[section]                      有对应 [/section] 时是块，否则是行内键
[key] v1 v2 v3                 行内键值
`quoted string`                反引号字符串（去引号后作为值）
<12::some_key>                 字符串表引用，保留原文
// comment                     行注释
[/section]
```

一个必须注意的坑：`[icon]` 这类"键后无值、值在下一行"的写法，
若不用**闭标签前瞻**判定块/行内，`[icon]` 会把后面的 `[static data]`、
`[level info]` 全部吞进去。`Script` 已按前瞻实现。

解析结果用 `Script.to_dict()` 转成：
`{ 键名: [每次出现的值列表] }`，块则是 `{"_values": [...], "_items": [...]}`。

---

## 3. 各扩展名的语义

| 扩展名 | 数量 | 内容 | 状态 |
|---|---|---|---|
| `.equ` | 44,274 | 装备（属性、图标、价格） | ✅ 解析 |
| `.ani` | 122,347 | **动画（唯一真正的二进制格式）** | ❌ 见 `ani.md` |
| `.act` | 9,794 | 动作定义：`[MOTION] → [BASE ANI] + [SUB ANI]` | ✅ 解析 |
| `.stk` | 7,502 | 可堆叠物品（消耗品、材料、礼包） | ✅ 解析 |
| `.key` | 4,307 | AI 按键输入定义 | ✅ 解析 |
| `.obj` | 4,151 | 场景对象 | ✅ 解析 |
| `.ai` | 4,006 | AI 行为 | ✅ 解析 |
| `.atk` | 3,852 | **攻击判定**（属性/击退/浮空/命中音） | ✅ 解析 |
| `.qst` | 3,317 | 任务 | ✅ 解析 |
| `.til` | 3,316 | 图块层：`[IMAGE] \`Map/...img\` 索引` | ✅ 解析 |
| `.map` | 2,338 | 地图布局 | ✅ 解析 |
| `.mob` | 1,355 | 怪物（属性、动画引用） | ✅ 解析 |
| `.skl` | 1,351 | 技能（等级表、静态数据、图标） | ✅ 解析 |
| `.ais`/`.als` | 544 | AI 脚本 | ✅ 解析 |
| `.aic` | 370 | AI 角色配置（`[quick skill]`） | ✅ 解析 |
| `.etc` | 171 | 全局配置（687 个不同键） | ✅ 解析 |
| `.dgn` | 140 | 地下城 | ✅ 解析 |
| `.npc` | 90 | NPC | ✅ 解析 |
| `.cre` | 77 | 生物 | ✅ 解析 |

### 3.1 `.atk` 示例（攻击判定）

```
// 뱀파이어 어퍼 ...（韩文注释）
[attack type] `[physic]`
[weapon damage apply] 1
[elemental property] `[no element]`
[damage reaction] `[damage]`
[push aside] 0
[lift up] 0
[attack direction] `[hit horizon]`
[hit wav] `DSTRAIGHT_HIT`
[hit info] `[blow]` `[no blood]` -1 -1
```

解析后：

```json
{"attack type": [["[physic]"]],
 "weapon damage apply": [[1]],
 "elemental property": [["[no element]"]],
 "damage reaction": [["[damage]"]],
 "push aside": [[0]], "lift up": [[0]],
 "attack direction": [["[hit horizon]"]],
 "hit wav": [["DSTRAIGHT_HIT"]],
 "hit info": [["[blow]", "[no blood]", -1, -1]]}
```

### 3.2 `.act` 示例（动作定义）

```
[MOTION]
	[BASE ANI] `fm_skill.ani`
	[SUB ANI]
		`fm_skill_hand.ani` 0 0
		`fm_skill_tigern.ani` 0 0
	[/SUB ANI]
[/MOTION]
```

即：一个动作 = 一个基础动画 + 若干叠加动画（各带 2 个参数）。
**帧数据不在 `.act` 里，全在 `.ani` 里。**

### 3.3 `.til` 示例（图块）

```
[IMAGE] `Map/Act3/act3_1st_tile.img` 0
[pass type] ...
```

---

## 4. `.str` 本地化字符串（独立格式，已完整解析）

格式极简：

```
// 注释行
key>value
```

* 分隔符是 **`>`**（取第一次出现）
* 行尾 `CRLF`
* 文件名决定语言：`<base>.<lang>.str`（`.chn` / `.kor` / `.jpn`）
* 编码：`.chn` 是 **GBK**，`.kor` 是 **EUC-KR**

全量解析结果（`dnf/str.py`）：

| 语言 | 文件数 | 条目数 |
|---|---|---|
| chn | 22 | **169,503** |
| kor | 22 | 154,798 |
| jpn | 11 | 2,471 |
| **合计** | **55** | **326,772** |

最大的是 `equipment/equipment.chn.str`（**114,290 条**），
其次是 `stackable.chn.str`（27,221）、`quest.chn.str`（10,591）、
`skill.chn.str`（5,149）。

无重复键。产物：`out/pvf_parsed/strings-{chn,kor,jpn}.json`。

### 4.1 与脚本里的 `<N::key>` 引用打通

脚本里的字符串引用可以直接查这张表。实测：

```
.equ 文件里:  [name] <3::name_410993>
equipment.chn.str 里查 name_410993
→ 精 · 加持的禁锢之限手镯 : [湮灭黑洞]
```

即**装备/道具/技能的中文名与描述现在全部可读**。

---

## 5. 验证

| 项 | 数值 |
|---|---|
| 已结构化解析 | 56,600 个文件，**0 错误** |
| 覆盖族 | skills 1,349 / items 7,495 / quests 3,316 / equipment 40,435 / monsters 1,354 / maps 2,337 / dungeons 139 / etc 165 |
| 结构化产物 | `out/pvf_parsed/*.json`（约 71 MB） |

---

## 6. 结论：只剩一个二进制格式

之前用"ASCII 可打印比例"判断文本/二进制是**误判**——韩文/中文字节 ≥0x80
会把比例拉低，导致 `.atk`（1.7%）、`.aic`（0.0%）、`.stk`（33.6%）被错标成二进制。

实际核对后：

> **整个 PVF 里只有一个真正的二进制格式：`.ani`（122,347 个文件 / 27 MB）。**

其余全部是上面这套文本格式或 `key>value` 字符串表。
