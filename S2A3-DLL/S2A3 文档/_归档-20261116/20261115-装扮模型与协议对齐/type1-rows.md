# 真服 op13 (ITEM_LIST) `listType=1` 装扮 60 字节行 —— 内部字段布局解码报告

- 任务：把真实服 `op13 listType=1` 的 60B 行布局解出来，给出可照抄的构造规格；只读，未改任何服务端/客户端代码
- 生成时间：2026-11-14（本地）／解码器：`_tmp/decode_type1.py`（`EXIT=0`，5 项自检全 PASS，见 §1.4）
- 方法：**三条独立证据链**（客户端读包原语抓包 + 客户端反汇编 + Script.pvf/type=0 交叉）互相钉死，不靠猜
- 上一份报告 `_tmp/op13-decode.md` §3.4/§7 留下"60B 行内部布局未定"，本报告补上

---

## 0. 结论速览（直接回答 4 问）

### ① slot / itemId 在第几字节、怎么读

**行首就是**（60B 行内偏移，全部小端）：

| 偏移 | 宽度 | 字段 | 读法 |
|---|---|---|---|
| `+0` | `u16` | **slot**（装扮容器格子号） | `struct.unpack_from('<H', row, 0)` |
| `+2` | `u32` | **itemId**（Script.pvf 物品号） | `struct.unpack_from('<I', row, 2)` |

- 证据 A：客户端读包原语实测序列 `dnf-noti2/livecap_realsrv_20261112.jsonl:16` 的 `reads`
  第 #2 项 `[16,2]`（→行内 +0）、第 #3 项 `[32,4]`（→行内 +2，0 起编号见 §2.4）；
  反汇编 `dnf-noti2/n13_handler.asm:96`（u16 slot）、`:99`（u32 itemId）。
- 证据 B：itemId 用 `Script.pvf` 反查 **11/11 全部命中 `item_type=8`（装扮）**，且
  `[equipment type]` 与物品部位一致（见 §5 表）。例：`41892`=`银质脚镣`
  `equipment/character/swordman/avatar/shoes/afetter_silver.equ`、
  `2684609`=`蓝色末日使者风衣`（`[coat avatar]`）。

### ② 34B 尾巴里确认了哪些字段

> 先把"34B 尾巴"讲准：type=1 行是 **21B 公共前缀 + [u32 len + len 字节] + [u32 extended] + [u8 N + N×u32]**，
> 那个 34B = `u32 len(4B) + 30B 数据`，是 **type=1 专属的变长段**；真正的行尾 5B
> （`extended` + `N`）与 type=0/7 同构。行宽 = **30 + len**，真服 len=30 → 60B。

| 偏移 | 宽度 | 字段 | 真服实测值（13 行去重后） | 状态 |
|---|---|---|---|---|
| `+21` | `u32` | **extra_len** = 后面变长段的字节数 | 恒 `30` | ✅ 实测 |
| `+25` | `extra_len` 字节（=30） | **变长数据块**（真服 30B 全零） | 13 行全 `00×30` | ✅ 实测（语义未定，推断 jewel socket，见 §9） |
| `+55`（=`25+30`） | `u32` | **extended** | 恒 `0xFFFFFFFF` | ✅ 实测 |
| `+59`（=`29+30`） | `u8` | **N**：附加 u32 选项数组个数，后跟 `N×u32` | 恒 `0`（即行尾只多 1 字节） | ✅ 实测 |
| — | — | `u16 durability`（前缀 +11）、`u32 count`（+6）等 | 见 §3 字段表 | ✅ |

- 客户端读法（反汇编逐个调用点，`dnf-noti2/n13_handler.asm`）：
  `0x444EAF` 调 `0x43d540` 处理 type=1 变长段 → `0x43d540` 在 `arg2==1` 时调
  `0xE74EF0`（`dnf-noti2/ctor43d540.asm:6,10`），而 `0xE74EF0` 就是
  `read_u32(len) + read_bytes(len)`（`dnf-noti2/e74ef0.asm:7,12`）。
- 抓包侧同一条链：`dnf-noti2/livecap_realsrv_20261112.jsonl:16` 的 `reads` 里，
  行内 `+21` 之后正好是 `[32,4]`（读 len=30）+ `[0,30]`（RDN 读 30B）+ `[32,4]` + `[8,1]`。
- 关键修正：**行宽不是固定 60，而是 30+len**（客户端按包内 u32 动态读）；
  60B 只是真服 `len=30` 的实例。3 个非空样本 13 行 len 恒 30，所以全部 60B。

### ③ 我们猜法第一个错在哪个偏移

**结构（字段顺序/宽度）0~59 完全正确；唯一的字节级差异在偏移 55**：
`u32 extended` 我们发 `0x00000000`，真服发 `0xFFFFFFFF`（偏移 55/56/57/58 四字节）。

- 逐字节 diff（同一条真服行、公共字段同值喂入我们 `_noti13_row` 的构造代码，`_tmp/decode_type1.py` §[4]）：
  ```
  偏移 55 (0x37)：真服 0xFF  vs  我们 0x00
  偏移 56 (0x38)：真服 0xFF  vs  我们 0x00
  偏移 57 (0x39)：真服 0xFF  vs  我们 0x00
  偏移 58 (0x3a)：真服 0xFF  vs  我们 0x00
  ```
- 另有**数据层**（非布局）差异：偏移 6 `count` 真服装扮行恒 0、我们 `item_row()`
  对可装备类发 1；偏移 11 `durability` 真服装扮填 `0/1/2/4`、我们取 61B 记录（装扮恒 0）。
  这两项不改变行宽（见 §7.3）。
- 注：任务描述里"26B 前缀 + 30B 零填充"与代码实际顺序不符 —— `dungeon.py:508-522`
  实际写的是 **21B 前缀 → u32 len+30B → u32 extended → u8 数组**，与真服同构；
  若真按"26B 前缀 + 30B 填充"写（extended 放在 +21）才会从偏移 21 起错位。**代码顺序是对的。**

### ④ 可直接抄的构造规格（一句话）

`body = u8(1) + u16(count) + count × [u16 slot | u32 itemId | u32 count | u8 attr | u16 dur |
u8 seal | u32 enchant | u8 ampType | u16 ampValue | u32 30 | 30×0x00 | u32 0xFFFFFFFF | u8 0]`
→ 每行 60B，整包 `3 + 60n` 字节（Python 见 §8）。

### ⑤ 仍未定

`30B 变长块`语义（推断 jewel socket）、`u32 extended` 语义（推断期限/剩余天数）、
真服装扮 `durability=0/1/2/4` 的含义、`u8 N + N×u32` 选项数组语义。理由见 §9。

---

## 1. 证据与方法

### 1.1 证据链 A：客户端读包原语抓包（字段宽度/顺序的直接证据）

- 工具：`dnf-noti2/livecap.py`，Frida hook 客户端 dispatcher `0x4140E0` 与读包原语
  `RD8=0xF49DA0 / RD16=0xF49DD0 / RD32=0xF49E00 / RDN=0xF49E30`（`livecap.py:112-115`）。
- 每条记录：`head` = 线上 15B 头 + g7 body；`data`/`full` = 客户端解出的**完整明文 body**；
  **`reads` = 客户端逐次读包原语的 `[位宽, 字节数]` 序列**（`livecap.py:74-85`）。
  一次调用序列 = 客户端反序列化器的真实读取顺序 ⇒ 字段宽度与顺序不用猜。
- 3 个非空样本（本报告全部证据，去重后 13 行）：

| # | 文件:行 | 明文 body | count | 行宽 | reads 个数 | 备注 |
|---|---|---|---|---|---|---|
| A | `dnf-noti2/livecap_realsrv_20261112.jsonl:16` | 123B | 2 | 60 | 28 = 2+13×2 | 真服登录批 |
| A' | `dnf-noti2/livecap_realsrv2_20261112.jsonl:16` | 123B | 2 | 60 | 28 | 与 A 逐字节重复（另一登录批） |
| B | `dnf-noti2/livecap_realsrv2_20261112.jsonl:144` | 183B | 3 | 60 | 41 = 2+13×3 | 真服登录批（A 的超集，多第 3 行） |
| C | `dnf-noti2/livecap_run1.jsonl:563/605/644` | 483B | 8 | 60 | 106 = 2+13×8 | 三条记录 body **逐字节相同**（参考源，来源未逐条核验，见 §9-7） |

> 注：`_tmp/op13-decode.md:177-187` 只列了 3 个"非空样本"，实际 A 在 `realsrv2:16` 还有一份完全重复；
> 去重后就是 A/B/C 三种 body、13 行。

### 1.2 证据链 B：客户端反汇编（判据/语义/条件分支）

image base `0x400000`，DNF.exe（SHA256 前缀 `a977422ab1ef40a2`）。现成反汇编 dump 在 `dnf-noti2/`：

| 地址 | 位置 | 内容 |
|---|---|---|
| `0x444D30` | `dnf-noti2/n13_handler.asm:1` | noti13 handler 入口 |
| `0x444D49` | `n13_handler.asm:13` | 读 `u8 listType` → `[ebp-1]` |
| `0x444DDB` | `n13_handler.asm:60` | 读 `u16 count` → `[ebp-0x18]` |
| `0x444E06` | `n13_handler.asm:73` | `0x479ED0(listType)` 取容器（type1→装扮容器） |
| `0x444E30` | `n13_handler.asm:85` / `dnf-noti2/n13_row.asm:1` | **行循环体**（每行 13 次读，见 §3） |
| `0x444EA2` ~ `0x444EAF` | `n13_handler.asm:124-130` | `0x43D540(arg=&buf, arg=itemId, arg=listType)` ← **type=1 变长段** |
| `0x444EB8` ~ `0x444EBF` | `n13_handler.asm:133-134` | 先 `mov [ebp-0x1c],0xFFFFFFFF`，再读 `u32 extended` |
| `0x444F0D` | `n13_handler.asm:163` | `0x43D5D0(&buf)` 读 `u8 N + N×u32`（选项数组） |
| `0x444F12`/`0x444F2C` | `n13_handler.asm:164/173` | 用 u16（slot）做容器数组下标 → **slot = 容器格子号** |
| `0x444F92` | `n13_handler.asm:216` | `0x65C4D0(itemId,…)` 建物品（非法 itemId 在此崩） |
| `0x444FA6` | `n13_handler.asm:224` | `0x4CA280(容器, slot, item, 1)` 把物品放进 slot |
| `0x444FB7`/`0x444FD0` | `n13_handler.asm:231/241` | 物品虚函数 `+0x98`(变长段) / `+0x9C`(选项数组) |
| `0x43D540` | `dnf-noti2/ctor43d540.asm:1` | `arg2==1 → 0xE74EF0(buf)`；`arg2==3 → 建物品+条件读` |
| `0xE74EF0` | `dnf-noti2/e74ef0.asm:1-20` | `read_u32(len); read_bytes(buf,len)` ← **变长段的读法** |
| `0x43D5D0` | `dnf-noti2/s_43d540.asm:85-120` | `u8 N; N×(read_u32)`，写入 8B 栈缓冲（无边界检查） |

> **对旧文档的修正**：`02-模拟服务端/items-db.md:228-230` 写"字段 8/9 的 u16 值传给 `0x43d540`，
> 值==1 时…宠物名一类"。反汇编显示传进 `0x43D540` 的是 **`[ebp-1]` = listType 字节**
> （`n13_handler.asm:124-126`），判据是 **`listType==1`**（不是某一字段值），
> 且 listType=1 就是**装扮列表**，不是宠物名。另一条 `arg2==3` 分支才是"已装备/封印"路。

### 1.3 证据链 C：Script.pvf 反查 + type=0 交叉验证（语义闭环）

1) itemId 反查（只读 `01-客户端/Script.pvf`，经 `02-模拟服务端/dnf/item_template.py` 的
   `ItemTemplates`）：11 个 itemId 全部 `item_type=8`（`[equipment type]` 均含 `avatar`，
   路径 `equipment/character/swordman/avatar/...`）→ **`[2:6]` 就是物品号**，见 §5。
2) type=0 真服背包帧交叉验证 21B 公共前缀：`tools/bicap4.jsonl:330` 的 slot 9/10/11/12
   装备行 `[11:13]` = `18/33/20/35`，与 PVF `[durability]` 精确相等 8/8
   （18113=18、10401=33、16400=20、35901=35）→ **`[11:13]` = 耐久**；
   同时 type=0 行尾 `[21:25]=0xFFFFFFFF`、`[25]=0`（与 type=1 尾部同构）。

### 1.4 自检结果（`python _tmp\decode_type1.py`，EXIT=0）

```
[自检 1] g7 逆变换往返              : PASS  256/256 bytes + 3000 random blocks OK
[自检 2] 真服已知明文对(livecap)    : PASS  op13 64/64，全部 rx 1380/1678
[自检 3] 读包序列→字段布局          : PASS  op13 帧 64（type0 帧 19/行 366，type1 帧 15/行 31），读包序列/行长全部自洽
[自检 3b] type=1 行长/尾部常量      : PASS  type=1 帧 15、行 31；extra_len=[30] extended=['0xFFFFFFFF'] option_count=[0]
[自检 3c] type=0 前缀 vs PVF 耐久   : PASS  type=0 装备行耐久 vs PVF [durability]：8/8 精确相等；行尾 [21:25]=0xFFFFFFFF & [25]=0 全部成立
```

- 自检 1/2 照抄 `_tmp/decode_op13.py`（`_tmp/decode_type1.py:1` 头部说明）；
- 自检 3 是本报告新增的**核心**：对 livecap 里**每一个** op13 帧，`sum(reads 字节数) == len(明文)`，
  且 `reads` 序列 == `[头 2 读] + count×[13 读]`、type=1 每行 `RDN` 长度 == 行内 `u32@21`、
  每行合计 60B；type=0 每行 11 读=26B、type=2 头 3 读、type=7 头 2 读全部吻合（0 例外）。

---

## 2. 三个样本的完整 hex（分段对齐）

### 2.1 样本 A —— `dnf-noti2/livecap_realsrv_20261112.jsonl:16`（= `realsrv2:16`），123B = 3 + 2×60

```
body = 01 | 0200 (count=2) | row0(60B) | row1(60B)
row0 = 0000 | a4a30000 | 00000000 | 00 | 0200 | 00 | 00000000 | 00 | 0000 | 1e000000 | 00×30 | ffffffff | 00
row1 = 0100 | 4f9d0000 | 00000000 | 00 | 0200 | 00 | 00000000 | 00 | 0000 | 1e000000 | 00×30 | ffffffff | 00
       slot   itemId     count      attr dur    seal enchant    ampT ampV extra_len  extra  extended   N
```
按行分段（每行 13 段 = 每段一个字段）：

| 行 | 00-01 slot | 02-05 itemId | 06-09 count | 10 attr | 11-12 dur | 13 seal | 14-17 enchant | 18 ampT | 19-20 ampV | 21-24 extra_len | 25-54 extra | 55-58 extended | 59 N |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| row0 | `0000` | `a4a30000` | `00000000` | `00` | `0200` | `00` | `00000000` | `00` | `0000` | `1e000000` | `00×30` | `ffffffff` | `00` |
| row1 | `0100` | `4f9d0000` | `00000000` | `00` | `0200` | `00` | `00000000` | `00` | `0000` | `1e000000` | `00×30` | `ffffffff` | `00` |

完整 body hex（可直接 diff）：

```
0102000000a4a300000000000000020000000000000000001e000000000000000000000000000000000000000000000000000000000000000000ffffffff0001004f9d00000000000000020000000000000000001e000000000000000000000000000000000000000000000000000000000000000000ffffffff00
```
完整 row hex：

```
row0 0000a4a300000000000000020000000000000000001e000000000000000000000000000000000000000000000000000000000000000000ffffffff00
row1 01004f9d00000000000000020000000000000000001e000000000000000000000000000000000000000000000000000000000000000000ffffffff00
```

### 2.2 样本 B —— `dnf-noti2/livecap_realsrv2_20261112.jsonl:144`，183B = 3 + 3×60

```
body hex:
0103000000a4a300000000000000020000000000000000001e000000000000000000000000000000000000000000000000000000000000000000ffffffff0001004f9d00000000000000020000000000000000001e000000000000000000000000000000000000000000000000000000000000000000ffffffff000200b0f428000000000000010000000000000000001e000000000000000000000000000000000000000000000000000000000000000000ffffffff00
```

| 行 | slot | itemId | count | attr | dur | seal | enchant | ampT | ampV | extra_len | extra | extended | N |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| row0 | 0 (`0000`) | 41892 (`a4a30000`) | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 30 | `00×30` | `ffffffff` | 0 |
| row1 | 1 (`0100`) | 40271 (`4f9d0000`) | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 30 | `00×30` | `ffffffff` | 0 |
| row2 | 2 (`0200`) | 2684080 (`b0f42800`) | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 30 | `00×30` | `ffffffff` | 0 |

### 2.3 样本 C —— `dnf-noti2/livecap_run1.jsonl:563/605/644`，483B = 3 + 8×60（三份 body 逐字节相同）

```
body hex:
0108000000c1f628000000000000000000000000000000001e000000000000000000000000000000000000000000000000000000000000000000ffffffff00010044f728000000000000020000000000000000001e000000000000000000000000000000000000000000000000000000000000000000ffffffff00020035f528000000000000040000000000000000001e000000000000000000000000000000000000000000000000000000000000000000ffffffff000300b6f428000000000000040000000000000000001e000000000000000000000000000000000000000000000000000000000000000000ffffffff000400b6f528000000000000020000000000000000001e000000000000000000000000000000000000000000000000000000000000000000ffffffff00050032f628000000000000020000000000000000001e000000000000000000000000000000000000000000000000000000000000000000ffffffff000600bff728000000000000040000000000000000001e000000000000000000000000000000000000000000000000000000000000000000ffffffff00070046f828000000000000020000000000000000001e000000000000000000000000000000000000000000000000000000000000000000ffffffff00
```

| 行 | slot | itemId | count | dur | extra_len | extra | extended | N |
|---|---|---|---|---|---|---|---|---|
| row0 | 0 | 2684609 (`c1f62800`) | 0 | 0 | 30 | `00×30` | `ffffffff` | 0 |
| row1 | 1 | 2684740 (`44f72800`) | 0 | 2 | 30 | `00×30` | `ffffffff` | 0 |
| row2 | 2 | 2684213 (`35f52800`) | 0 | 4 | 30 | `00×30` | `ffffffff` | 0 |
| row3 | 3 | 2684086 (`b6f42800`) | 0 | 4 | 30 | `00×30` | `ffffffff` | 0 |
| row4 | 4 | 2684342 (`b6f52800`) | 0 | 2 | 30 | `00×30` | `ffffffff` | 0 |
| row5 | 5 | 2684466 (`32f62800`) | 0 | 2 | 30 | `00×30` | `ffffffff` | 0 |
| row6 | 6 | 2684863 (`bff72800`) | 0 | 4 | 30 | `00×30` | `ffffffff` | 0 |
| row7 | 7 | 2684998 (`46f82800`) | 0 | 2 | 30 | `00×30` | `ffffffff` | 0 |

（attr=`0`、seal=`0`、enchant=`0`、ampType=`0`、ampValue=`0` 8 行全相同，表内省略列。）

### 2.4 原始读包序列（样本 A 的 28 次读，逐读累计明文偏移）

```
#0   [ 8,  1]  body+0    hdr   RD8  读 u8  listType            -> 0x01
#1   [16,  2]  body+1    hdr   RD16 读 u16 count               -> 2
#2   [16,  2]  body+3    row0  RD16 读 u16 slot                -> 0
#3   [32,  4]  body+5    row0  RD32 读 u32 itemId              -> 41892
#4   [32,  4]  body+9    row0  RD32 读 u32 count               -> 0
#5   [ 8,  1]  body+13   row0  RD8  读 u8  attr                -> 0
#6   [16,  2]  body+14   row0  RD16 读 u16 durability          -> 2
#7   [ 8,  1]  body+16   row0  RD8  读 u8  seal                -> 0
#8   [32,  4]  body+17   row0  RD32 读 u32 enchant             -> 0
#9   [ 8,  1]  body+21   row0  RD8  读 u8  ampType             -> 0
#10  [16,  2]  body+22   row0  RD16 读 u16 ampValue            -> 0
#11  [32,  4]  body+24   row0  RD32 读 u32 extra_len           -> 30
#12  [ 0, 30]  body+28   row0  RDN(len=30) 读 extra 30B         -> 00×30
#13  [32,  4]  body+58   row0  RD32 读 u32 extended             -> 0xFFFFFFFF
#14  [ 8,  1]  body+62   row0  RD8  读 u8  N                   -> 0
... row1 重复 #2~#14（body+63 起）
累计消费 123 == len(plain) 123：OK
```
（表中 `body+` = 明文 body 内偏移；行内偏移 = `body+ - 3 - 60×行号`。）

---

## 3. 60B 行字段表（逐字节，含依据与状态）

> 行宽公式：**row = 30 + extra_len 字节**；真服三样本 `extra_len` 恒 30 → 60B。
> 下表给 `extra_len=30` 时的偏移；`+55` 起随 `extra_len` 平移。
> 全部小端。13 行（去重）全部符合。

| 偏移 | 宽度 | 字段（本报告命名） | 含义 / 真服实测值 | 证据（文件:行 / 反汇编） | 状态 |
|---|---|---|---|---|---|
| +0 | 2 | `slot` | 装扮容器格子号；样本 0..7 | `livecap_realsrv_20261112.jsonl:16` row0 `0000`；`n13_handler.asm:96`(读)+`:164,173`(容器下标)+`:224`(放回 slot) | ✅ 实测 |
| +2 | 4 | `itemId` | Script.pvf 物品号；11/11 反查 item_type=8 | row0 `a4a30000`=41892=`银质脚镣`；`n13_handler.asm:99`+`:216`(建物品) | ✅ 实测 |
| +6 | 4 | `count` | 数量；真服装扮行恒 0（我们的 `item_row()` 会发 1，见 §7.3） | 全 13 行 `00000000`；`n13_handler.asm:102` | ✅ 实测（值语义：quantity/add_info） |
| +10 | 1 | `attr` | 强化/交易打包位；真服 0 | 全 13 行 `00`；`n13_handler.asm:106` | ✅ 实测 |
| +11 | 2 | `durability` | 耐久；type=0 装备行 = PVF `[durability]`（8/8 精确）；真服装扮填 0/1/2/4 | 样本 A row0 `0200`=2；type=0 验证 `tools/bicap4.jsonl:330` r8=18=PVF(18113) 等；`n13_handler.asm:109` | ✅ 实测（真服装扮取值语义未定，§9-3） |
| +13 | 1 | `seal` | 封印/attach；真服 0 | 全 13 行 `00`；`n13_handler.asm:113`（传给建物品的 `seal!=0` 标志） | ✅ 实测 |
| +14 | 4 | `enchant` | 附魔；真服 0 | 全 13 行 `00000000`；`n13_handler.asm:116` | ✅ 实测 |
| +18 | 1 | `ampType` | 增幅类型；真服 0 | 全 13 行 `00`；`n13_handler.asm:120` | ✅ 实测 |
| +19 | 2 | `ampValue` | 增幅值；真服 0 | 全 13 行 `0000`；`n13_handler.asm:123` | ✅ 实测 |
| +21 | 4 | `extra_len` | 变长段字节数；真服 30 | 全 13 行 `1e000000`；`n13_handler.asm:124-130`→`ctor43d540.asm:6,10`→`e74ef0.asm:7` | ✅ 实测（**变长**） |
| +25 | `extra_len`(=30) | `extra` | 变长数据块；真服 30×`00` | 全 13 行 `00×30`；`e74ef0.asm:12`(read_bytes) | ✅ 实测（语义未定，§9-1） |
| +55 | 4 | `extended` | 客户端读前默认值就是 `0xFFFFFFFF`；真服恒发它 | 全 13 行 `ffffffff`；`n13_handler.asm:133-134` | ✅ 实测（语义未定，§9-2） |
| +59 | 1 | `N` | 选项数组个数；真服 0（后跟 N×u32） | 全 13 行 `00`；`n13_handler.asm:163`→`s_43d540.asm:87,105,117` | ✅ 实测（语义未定，§9-4） |
| **Σ** | **60** | | 21B 前缀 + 34B（4+30）+ 4 + 1 = 60 | | |

补充（判据细节，来自反汇编）：
- `0x43D540` 的 `arg2` 是 **listType**（`n13_handler.asm:124-126` 把 `[ebp-1]` 压栈；`[ebp-1]` 由
  `n13_handler.asm:10-13` 的「读 1 字节」写入）。`arg2==1`（=装扮列表）时**每行无条件**
  调 `0xE74EF0` 读 `u32 len + len 字节`（`ctor43d540.asm:6,10`）；`arg2==3` 时
  先建物品、满足封印条件才读同一变长段（推断为"已装备/封印数据"路；本次抓包里
  noti13 未出现 `listType=3`）。**`arg2==0`（主背包/仓库/宠物）什么都不读** ⇒ 那三种
  行宽 26B。这解释了"为什么只有 type=1 行多 34B"。
- 变长段的读法 `0xE74EF0`（`e74ef0.asm:1-20`）：`read_u32(len)` → `RDN(buf, len)`；
  抓包 `reads` 里第 12 项 `[0,30]` 正是 `RDN`，长度 = 行内 `+21` 的 30。
- 行尾 `N` 的读法 `0x43D5D0`（`s_43d540.asm:85-120`）：`u8 N` → `N×(u32)`，写入调用方
  8 字节栈缓冲（无边界检查，N 恒 0 时只占 1 字节）。

---

## 4. 跨样本逐字段对齐（13 行去重后的取值分布）

| 字段 | 取值 | 恒定? |
|---|---|---|
| slot | 0,1,2,3,4,5,6,7（每样本各自从 0 连续编号） | 变（容器格子号） |
| itemId | 41892, 40271, 2684080, 2684609, 2684740, 2684213, 2684086, 2684342, 2684466, 2684863, 2684998 | 变（=物品） |
| count | 0 | **恒定** |
| attr | 0 | **恒定** |
| durability | 2,1,0,4 | 变（语义未定） |
| seal | 0 | **恒定** |
| enchant | 0 | **恒定** |
| ampType | 0 | **恒定** |
| ampValue | 0 | **恒定** |
| extra_len | 30 | **恒定**（结构上可变，见 §9-5） |
| extra | `00×30` | **恒定（全零）** |
| extended | `0xFFFFFFFF` | **恒定** |
| N | 0 | **恒定** |
| N×u32 | （无） | 行宽内无 |

> 样本 A/B 的 row0、row1 完全重复（同两件装扮，另一登录批）；真正独立的行 = A/B 的 2+3 行 + C 的 8 行，
> 去重后 13 行里 11 个不同 itemId。

---

## 5. itemId 反查（Script.pvf，只读）

`ItemTemplates.lookup(itemId)` + 直接读 `.equ` 文本（`[equipment type]` / `[icon]` / 路径）：

| slot | itemId(hex) | 名称 | item_type | `[equipment type]` | `[icon]` | .equ 路径 |
|---|---|---|---|---|---|---|
| 0 | 41892 (`0xA3A4`) | 银质脚镣 | 8 | `` `[shoes avatar]` 0 `` | `item/avatar/swordman/sm_ashoes.img` 88 | `equipment/character/swordman/avatar/shoes/afetter_silver.equ` |
| 1 | 40271 (`0x9D4F`) | 红色游魂天使翅膀 | 8 | `` `[breast avatar]` 0 `` | `item/avatar/swordman/sm_aneck.img` 63 | `equipment/character/swordman/avatar/neck/awing_rdfallangel.equ` |
| 2 | 2684080 (`0x28F4B0`) | 红色休闲棒球帽 | 8 | `` `[hat avatar]` 0 `` | `item/avatar/swordman/sm_acap.img` 315 | `equipment/character/swordman/avatar/cap/chn_equ_avatar_swordman_cap_2684080.equ` |
| 0 | 2684609 (`0x28F6C1`) | 蓝色末日使者风衣 | 8 | `` `[coat avatar]` 0 `` | `item/avatar/swordman/sm_acoat.img` 415 | `equipment/character/swordman/avatar/coat/chn_equ_upper_avatar_swordman_coat_2684609.equ` |
| 1 | 2684740 (`0x28F744`) | 蓝色末日使者长裤 | 8 | `` `[pants avatar]` 0 `` | `item/avatar/swordman/sm_apants.img` 403 | `equipment/character/swordman/avatar/pants/chn_equ_upper_avatar_swordman_pants_2684740.equ` |
| 2 | 2684213 (`0x28F535`) | 棕色挑染个性短发 | 8 | `` `[hair avatar]` 0 `` | `item/avatar/swordman/sm_ahair.img` 389 | `equipment/character/swordman/avatar/hair/chn_equ_upper_avatar_swordman_hair_2684213.equ` |
| 3 | 2684086 (`0x28F4B6`) | 金色末日使者头饰 | 8 | `` `[hat avatar]` 0 `` | `item/avatar/swordman/sm_acap.img` 360 | `equipment/character/swordman/avatar/cap/chn_equ_upper_avatar_swordman_cap_2684086.equ` |
| 4 | 2684342 (`0x28F5B6`) | 黑色末日使者耳钉 | 8 | `` `[face avatar]` 0 `` | `item/avatar/swordman/sm_aface.img` 317 | `equipment/character/swordman/avatar/face/chn_equ_upper_avatar_swordman_face_2684342.equ` |
| 5 | 2684466 (`0x28F632`) | 白色末日使者肩饰 | 8 | `` `[breast avatar]` 0 `` | `item/avatar/swordman/sm_aneck.img` 328 | `equipment/character/swordman/avatar/neck/chn_equ_upper_avatar_swordman_neck_2684466.equ` |
| 6 | 2684863 (`0x28F7BF`) | 蓝色末日使者腰甲 | 8 | `` `[waist avatar]` 0 `` | `item/avatar/swordman/sm_abelt.img` 318 | `equipment/character/swordman/avatar/belt/chn_equ_upper_avatar_swordman_belt_2684863.equ` |
| 7 | 2684998 (`0x28F846`) | 蓝色末日使者短靴 | 8 | `` `[shoes avatar]` 0 `` | `item/avatar/swordman/sm_ashoes.img` 391 | `equipment/character/swordman/avatar/shoes/chn_equ_upper_avatar_swordman_shoes_2684998.equ` |

- 结论：`+2` 的 u32 **就是 PVF 物品号**（不是内部指针/序列号）——11/11 命中且全是装扮。
- 注：5.382 装扮 `.equ` 里没有任务提到的 `[avatar type]` 键；有的是
  `[equipment type]`（`[shoes avatar]` 这种，第二列恒 0）与 `[avatar type select]`（镶嵌槽 A/B/C/D 那一段）。
  本报告用前者判部位。

---

## 6. slot 与「哪个槽放哪类装扮」的对应规则 —— **没有固定映射**

**结论：`+0` 的 slot 是"装扮容器里的格子号"，不是"穿戴部位槽"。**

证据：
1. 客户端把 slot 当容器数组下标用，不是部位常量：
   `n13_handler.asm:164`（`movzx esi, word[ebp-0x14]` 取 slot）→ `:166-175` 与容器 count 比较、
   `[edi+0x20]+slot*4` 取该格物品 → `:224` `0x4CA280(容器, slot, item, 1)` 把物品放回该格。
2. 跨账号数据反例（同一职业 swordman）：
   - 样本 A/B：slot0=鞋(shoes)、slot1=颈(breast/neck)、slot2=帽(hat)；
   - 样本 C：slot0=上衣(coat)、slot1=裤(pants)、slot2=头发(hair)、slot3=帽(hat)、slot4=脸(face)、
     slot5=颈(breast)、slot6=腰带(waist)、slot7=鞋(shoes)。
   同一 slot 号在不同账号对应不同部位 ⇒ 不存在"slot→部位"固定规则。
3. 部位由**物品自身**的 `[equipment type]` 决定（`[hat avatar]`/`[coat avatar]`/…，见 §5）；
   slot 只是它躺在装扮容器第几格。

实践含义：
- 我们服务端给 type=1 填行时，slot 应填该装扮在**装扮容器（1 号容器）里的实际格子号**，
  不是 0=帽/1=发/…/8=皮肤的穿戴表（那是另一个容器的事）。
  （"type=1 → 装扮容器"的依据：`n13_handler.asm:73` 调 `0x479ED0(listType)`；
  `dnf-noti2/trace_avatar.py` 钩该函数，`dnf-noti2/avatar_trace.jsonl` 里实测
  `{"e":"container","type":1,...}`；`_tmp/op13-decode.md` §5 记录 0x479ED0 认
  0/1/2/4/7/0xb/0xf 七种 listType。）
- 我们服务端当前 `items.py:910-913 avatar_rows()` 来自 `inv.avatar` 的槽号，语义正确；
  `CONTAINER_SLOTS[1]=40` 表示只用了 0..39，真服样本只覆盖 0..7，装扮容器总容量未实测（未定，见 §9-8）。

---

## 7. 与 `02-模拟服务端/dnf/dungeon.py:_noti13_row(listType=1)` 猜法逐偏移对比

### 7.1 对照源（当前代码，只读摘录 `dungeon.py:474-528`）

```python
out += _u16(slot); out += _u32(item_id); out += _u32(count); out += _u8(attr)
out += _u16(durability); out += _u8(seal); out += _u32(enchant); out += _u8(amp_type)
out += _u16(amp_value)
if list_type == 1:                       # dungeon.py:508
    raw = entry.get('extra_str') or b''  # :509
    if AVATAR_ROW60 == '1':              # :516 默认 '1'
        pad = 30                         # :517 默认 30
        raw = raw + b'\x00'*(pad-len(raw))
    out += _u32(len(raw)) + bytes(raw)   # :520  -> len=30 + 30B
out += _u32(entry.get('extended', 0))    # :522  -> 缺省 0
av = entry.get('avatar') or ()
out += _u8(len(av));  for a in av: out += _u32(a)   # :524-527
```

### 7.2 字节级对比（同一条真服行；公共字段同值喂入我们的构造代码）

```
off      00-01    02-05    06-09    10-10    11-12    13-13    14-17    18-18    19-20    21-24
真服       0000     a4a30000 00000000 00       0200     00       00000000 00       0000     1e000000
我们       0000     a4a30000 00000000 00       0200     00       00000000 00       0000     1e000000
                                                                         (extra 30B 全零，两边相同)
off      55-58        59        ← 真服
         ffffffff     00
         00000000     00        ← 我们   <== 唯一差异
```

逐字节 diff（对 13 行全部成立）：

| 偏移 | 真服 | 我们 | 差 |
|---|---|---|---|
| 55 | `0xFF` | `0x00` | extended 低字节 |
| 56 | `0xFF` | `0x00` | |
| 57 | `0xFF` | `0x00` | |
| 58 | `0xFF` | `0x00` | |
| 其余 0..54、59 | — | — | **完全一致** |

**结论：字段顺序/宽度/总长 0..59 全部正确（100% 同构）；第一个也是唯一一个字节差异 = 偏移 55。**

### 7.3 数据层差异（不是布局差，来自 `items.py:1048-1061 item_row()` 的取值策略）

| 偏移 | 真服装扮行 | 我们服务端会发的值 | 影响 |
|---|---|---|---|
| +6 `count` | 恒 0 | `1 if item.equipable() else add_info` → 装扮(item_type=8) 属可装备 ⇒ **1** | 不改变行宽/结构；客户端对装扮是否用这个字段未验证（未定，§9-6） |
| +11 `durability` | 0/1/2/4 | 61B 记录 `endurance`（装扮 `.equ` 无 `[durability]`，新建时恒 0） | 不改变行宽；语义未定（§9-3） |
| +55 `extended` | `0xFFFFFFFF` | `entry.get('extended', 0)` → 0 | 见 §7.2；客户端读前默认值就是 0xFFFFFFFF，建议照发 |

> 说明：`items-db.md:208-214` 的协议表也写"u32 尾巴（固定 0xFFFFFFFF）"，
> 但当前 `dungeon.py:522` 的缺省值是 0 —— **代码与自家文档不一致**，真服实测支持文档值。

### 7.4 结论

1. **布局没问题**：位置/宽度/顺序 0..59 与真服逐字节同构；`AVATAR_ROW60`（`extra_str` 补零到 30B +
   `u32 len=30`）方向正确，补出来的 34B 与真服完全一致（len=30 + 30×00）。
2. **值只差 extended**：偏移 55 应发 `0xFFFFFFFF`，不是 0。
3. 旧 30B 行（`len=0`）在**结构上其实也合法**（客户端读 `u32 len=0` 后 0 字节）——
   所以 2026-11-10 带 9 行装扮崩溃（`AV 0x30303037`，见 `dnf-noti2/append4.md`）**不应简单归因于行长**，
   更可能是物品号/容器状态的问题（推断；本次未复现验证，见 §9-9）。但无论如何，
   **要与真服逐字节同构就发 60B**。

---

## 8. 可直接照抄的构造规格

### 8.1 字段顺序与行宽

```
body  = u8 listType(=0x01) + u16 count + count × row        # 3B 包头，无 capacity
row   = 21B 前缀 + [u32 extra_len + extra_len 字节] + u32 extended + u8 N + N×u32
      = 30 + extra_len 字节                  # extra_len=30 → 60B，与真服样本一致
整包长度 = 3 + Σ(30 + extra_len_i)
```

**21B 前缀（与 type=0 的 21B 前缀逐字段同构，已用 type=0 真服帧+PVF 验证）**

| 偏移 | 宽度 | 字段 | 装扮行填什么（真服实测/建议） |
|---|---|---|---|
| +0 | u16 | slot | 该装扮在装扮容器里的格子号 |
| +2 | u32 | itemId | PVF 物品号 |
| +6 | u32 | count | 真服 0（我们现发 1，见 §7.3） |
| +10 | u8 | attr | 0 |
| +11 | u16 | durability | 真服装扮 0/1/2/4（语义未定）；发 0 不破坏结构 |
| +13 | u8 | seal | 0 |
| +14 | u32 | enchant | 0 |
| +18 | u8 | ampType | 0 |
| +19 | u16 | ampValue | 0 |
| +21 | u32 | extra_len | **30**（真服实测；也可变，见 §9-5） |
| +25 | bytes | extra | **30×0x00**（无镶嵌数据时） |
| +55 | u32 | extended | **0xFFFFFFFF**（真服实测） |
| +59 | u8 | N | **0**（无选项时；后跟 N×u32） |

### 8.2 Python（可直接抄进 `dungeon.py` 的 type=1 分支）

```python
def build_type1_row(slot, item_id, *, count=0, attr=0, durability=0, seal=0,
                    enchant=0, amp_type=0, amp_value=0,
                    extra=b"", extended=0xFFFFFFFF, options=()):
    """真服 op13 listType=1 行；extra=30B 零 → 60B，与真服逐字节同构。"""
    out = bytearray()
    out += struct.pack("<H", slot & 0xFFFF)          # +0  slot
    out += struct.pack("<I", item_id & 0xFFFFFFFF)   # +2  itemId
    out += struct.pack("<I", count & 0xFFFFFFFF)     # +6  count
    out += struct.pack("<B", attr & 0xFF)            # +10 attr
    out += struct.pack("<H", durability & 0xFFFF)    # +11 durability
    out += struct.pack("<B", seal & 0xFF)            # +13 seal
    out += struct.pack("<I", enchant & 0xFFFFFFFF)   # +14 enchant
    out += struct.pack("<B", amp_type & 0xFF)        # +18 ampType
    out += struct.pack("<H", amp_value & 0xFFFF)     # +19 ampValue
    out += struct.pack("<I", len(extra) & 0xFFFFFFFF) + bytes(extra)  # +21 len + extra
    out += struct.pack("<I", extended & 0xFFFFFFFF)  # +25+L extended
    out += struct.pack("<B", len(options) & 0xFF)    # +29+L N
    for o in options:
        out += struct.pack("<I", o & 0xFFFFFFFF)
    return bytes(out)                                # 30+L 字节

def build_type1_body(rows):                          # rows = list[dict]
    body = bytearray(struct.pack("<BH", 1, len(rows) & 0xFFFF))
    for r in rows:
        body += build_type1_row(**r)
    return bytes(body)
```

### 8.3 与现有服务端代码的最小对齐

- 现有 `_noti13_row` 的 type=1 分支（`dungeon.py:508-522`）结构正确，只差：
  **+55 `extended` 应发 `0xFFFFFFFF`**（当前 `entry.get('extended', 0)` 缺省 0）。
- `AVATAR_ROW60_LEN=30` 与真服一致；变成其它值也是合法 wire（客户端按 len 动态读），但就不是逐字节同构。
- `items.py:1048-1061 item_row()` 的 `count=1`、`durability=记录值` 不影响行宽，改与不改都不破坏结构。

---

## 9. 未定项（含"为什么未定"）

1. **`30B 变长块`（extra）的语义 —— 未定（推断：装扮镶嵌/jewel socket 数据）**
   证据只有"13 行全零"：没有非零样本，无法从数据反推。
   支持推断的旁证：rednf 1031 参考实现的对照手册
   （`02-模拟服务端/rednf-对照手册.md:49`）写 "type=1（avatar/时装）…含剩余天数/jewel socket(30B)/expansion(4B)"；
   且客户端 `0x43D540` 的 `arg2==3` 分支（推断为已装备/封印数据路径）也读同一变长段
   （`ctor43d540.asm:16` 起）。`0x43D540` 之后
   `item->vfunc+0x98(&buf)` 的语义（`n13_handler.asm:231`）本次未深解，故只作推断。
2. **`u32 extended` 的语义 —— 未定（推断：期限/剩余天数，-1=永久）**
   依据：客户端读它之前先置 `0xFFFFFFFF`（`n13_handler.asm:133`），真服 13 行恒发
   `0xFFFFFFFF`（=signed -1）；rednf 文档提到 type=1 含"剩余天数"。但客户端拿它做什么
   （存哪个字段、UI 怎么用）未验证。注意：我们 type=0 一直发 0 且背包显示正常，**未发现功能影响**。
3. **真服装扮行 `durability`（+11）的取值 0/1/2/4 含义 —— 未定**
   PVF 装扮 `.equ` 没有 `[durability]` 键；试相关性：11 行里 7 行等于 `[grade]`、
   4 行不等（2684609→0、2684213→4、2684086→4、2684863→4），相关性不足以下结论。
   可能是参考服自家 DB 的某字段（如等级/品质/期限类），但无证据 → 未定。
4. **`u8 N + N×u32` 选项数组的语义 —— 未定**
   真服 13 行全 N=0，没有正样本；反汇编只看到它写入 8 字节栈缓冲并在
   `item->vfunc[0]==2` 时传给 `item->vfunc+0x9C`（`n13_handler.asm:235-241`），
   与"史诗词条/随机选项/装扮附加"哪一类对上未验证。
5. **`extra_len` 是否可为非 30 —— 未定（结构上可变）**
   客户端按包内 u32 动态读（`e74ef0.asm:7,12`），所以 30 只是真服选择；
   0（旧 30B 行）在结构上也合法。真服 13 行全 30，其它取值未观测到样本。
6. **我们服务端装扮行发 `count=1` 是否正确 —— 未定**
   真服全 0。我们的 `count=1` 是为修复"背包里装备不显示"加的（`items.py:1052-1054`），
   对**装扮容器**是否也需要/是否会造成显示异常，没有真机验证。
7. **`livecap_run1.jsonl` 的来源未逐条核验（承上一份报告 §7-4）**
   但样本 C 的行结构与 A/B（已确认真服 `livecap_realsrv*`）逐字节同构、字段宽度和常量完全一致，
   作为布局证据是安全的。
8. **装扮容器总容量未实测**：真服样本 slot 只到 7；rednf 文档称 slot0..0x68，
   我们服务端 `CONTAINER_SLOTS[1]=40`。仅影响容量规划，不影响行格式。
9. **旧 30B 行崩溃（2026-11-10）的根因未复验**：本报告只证明"行宽不是唯一可能原因"
   （len=0 结构合法），真因（物品号/容器初始化/其它包）本次未查。

---

## 10. 复现与证据文件索引

```bat
<USERPROFILE>\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe ^
  <USERPROFILE>\Documents\deepseek-harness\default-workspace\_tmp\decode_type1.py
```
只读；输出 5 项自检 + 读包序列还原 + 3 样本完整 hex/字段表 + 跨样本对齐 + PVF 反查 +
与我们构造的逐字节 diff + 构造规格。`EXIT=0` 表示自检全过。不写任何文件、不碰服务端/客户端。

| 证据 | 位置 |
|---|---|
| 抓包明文 + 读包原语序列（主证据） | `dnf-noti2/livecap_realsrv_20261112.jsonl:16`、`dnf-noti2/livecap_realsrv2_20261112.jsonl:16,144`、`dnf-noti2/livecap_run1.jsonl:563,605,644` |
| 抓包工具/`reads` 语义 | `dnf-noti2/livecap.py:74-85,112-115` |
| noti13 handler 反汇编 | `dnf-noti2/n13_handler.asm`（行号见 §1.2） |
| 行循环反汇编 | `dnf-noti2/n13_row.asm` |
| type=1 变长段分支 | `dnf-noti2/ctor43d540.asm:1-29` |
| 变长段读法（u32+RDN） | `dnf-noti2/e74ef0.asm:1-20` |
| 选项数组读法（u8+N×u32） | `dnf-noti2/s_43d540.asm:85-120` |
| PVF 反查 | `01-客户端/Script.pvf`（只读）＋ `02-模拟服务端/dnf/item_template.py` |
| type=0 前缀交叉验证 | `tools/bicap4.jsonl:330`（+ `dnf-noti2/livecap_realsrv_20261112.jsonl` 其它 type=0 帧） |
| 我们猜法源码 | `02-模拟服务端/dnf/dungeon.py:474-528`、`02-模拟服务端/dnf/items.py:1048-1061` |
| 上一份报告 | `_tmp/op13-decode.md` §3.4/§4/§7 |
| 旧文档需修正处 | `02-模拟服务端/items-db.md:228-230`（"字段 8/9 的 u16 值传给 0x43D540/宠物名"与反汇编不符） |
