# 真服 op13（ITEM_LIST）下行 body 解码报告

- 任务：解码真实服抓包里的 op13 body，回答 3 个问题（listType 集合 / type=4 / 0x0b 频次）
- 方式：只读。未改 `02-模拟服务端`、`tools\` 任何文件，未碰进程、未开客户端
- 解码器：`_tmp\decode_op13.py`（可重复运行；自检三项均 PASS，见 §1.3）
- 生成时间：2026-11-14 20:5x（本地）

---

## 0. 结论（三问）

### ① 真服 op13 出现过哪些 listType
**只有 4 种：`0x00`(主背包) / `0x01`(装扮) / `0x02`(仓库) / `0x07`(宠物)。**
本轮共 102 帧真实服 op13（`tools/bicap*.jsonl` 42 帧 + `dnf-noti2/livecap*` 去重 60 帧明文侧），
**0 帧**出现其它 listType（没有 0x04、没有 0x0b、没有 0x0a/0x0f 等）。逐帧清单见 §2。

包头读法（真服实测反推）：

| listType | 包头 | capacity | count | 行宽 | 自洽 |
|---|---|---|---|---|---|
| `0x00` | `u8 type + u16 count`（**3B，无 capacity**） | 无 | 6/8/10/11/12/13/14/16/20/21/25/38/39 | **26 B**（实测） | 30/30 帧 `len == 3 + 26*count` |
| `0x01` | `u8 type + u16 count`（3B，无 capacity） | 无 | 0/2/3/8 | **60 B**（真服实测，非 30B） | 24/24 帧 `len == 3 + 60*count` |
| `0x02` | `u8 type + u16 capacity + u16 count`（5B） | **8**（恒定） | 0（全空） | 26B（推断，未实测） | 24/24 帧 `len == 5`（0 行） |
| `0x07` | `u8 type + u16 count`（3B，无 capacity） | 无 | 0（全空） | 未实测 | 24/24 帧 `len == 3`（0 行） |

> 注：`dungeon.py:436-443` 的 `_noti13_header` **docstring** 写“type 0/2 都带 capacity”，
> 与真服实测不符；该文件代码 `_NOTI13_HAS_CAPACITY = frozenset({2})`（`dungeon.py:433`）
> 才与真服一致 —— **type 0 没有 capacity**，type 2 才有。

### ② 真服发不发 `listType=4`
**不发。本轮 102 帧真实服 op13 里 `listType=4` 出现 0 次。**
所以“完整 body + 样例行”无从提供。`listType=4`（角色自己的装扮数组）只出现在
我们自己的服务端分支 `02-模拟服务端\dnf\game.py:6105-6124`（取数源是空的死分支），
是我们自造的路径，不是真服行为。真服装扮数据只走 **type=1**（见 §4，真服 type=1 非空样本存在）。

### ③ `0x0b`（身上表）是不是每个登录批次只发一次
**前提不成立：真服 op13 里根本没有 `0x0b`（0 次 / 102 帧）。**
每个真服登录批次是固定的 **`0x00 → 0x01 → 0x02 → 0x07` 四连发，每类型每登录恰好一次**（见 §6 表）。
`0x0b` + `u16 seq + u32 0 + count` 这套包头（`dungeon.py:436-457,525-557`）是**我们服务端自造的 workaround**，
只能在我们自己的日志里看到（`game.log` 例如 `L22573 2026-11-09T21:02:54 SENT session=73214 item-list-noti13 type=0x0b count=1 bytes=50 opcode=13`）。

---

## 1. 编码与自检

### 1.1 g7 编码（从源码推出逆变换）
`02-模拟服务端\dnf\game.py:487-489`：

```python
def g7_encode(data: bytes) -> bytes:
    """客户端 G7（seed=0）：解码是 (b ror2) ^ 0xB5，所以发送前做逆变换。"""
    return bytes(((((b ^ 0xB5) << 2) | ((b ^ 0xB5) >> 6)) & 0xFF) for b in data)
```

即逐字节 `w = rol2(b ^ 0xB5)`；逆变换 `b = ror2(w) ^ 0xB5`
（`ror2(w) = ((w>>2) | ((w<<6)&0xFF)) & 0xFF`）。纯 xor + 循环移位，**完全可逆，无 zlib**。
真服 op13 的线上首字节是 `d6/d2/de/ca`（不是 `0x78`），确认没有 zlib 层；
（我们的服务端只有 op2 会先 zlib 再 g7，见 `game.py:2172-2173`。）

### 1.2 【重要修正】任务给的 “game.log 里 FRAME/PLAIN 是 g7 线上/明文对照” 不成立
- `game.log` 的 `FRAME ... body=` / `PLAIN ... body=` 是**上行 C2S**：
  `PLAIN` = `self.cipher.decrypt(body)`（`dnf\game.py:7011-7019`），
  cipher 是 **AES-128-ECB** 的 `UpstreamCipher`（`dnf\crypto.py:235-255`）。
- 实测：把 32122 组 FRAME body 用 g7 解，**0 组**命中紧随的 PLAIN（负对照）；
  帧长规则 `bytes == 13 + len(body)` 例外 0。
- 因此它对 g7 只能当**负对照**；g7 的**正**对照改用 `dnf-noti2/livecap_*.jsonl`：
  每条 `{"ev":"rx", ...}` 的 `head` = 线上 15B 头 + g7 body，`data`/`full` = 客户端解出的明文。

### 1.3 自检结果（`python _tmp\decode_op13.py`，EXIT=0）
```
[自检 1] g7 逆变换往返       : PASS  256/256 bytes + 3000 random blocks OK
[自检 2] 真实服已知明文对     : PASS  op13 64/64，全部 rx 1380/1678
[负对照] game.log FRAME/PLAIN : PASS  FRAME/PLAIN 对 32122，帧长规则例外 0，g7 对照命中 0/32122
```
- 自检 2 的 **op13 已知明文对 64/64 全匹配**（overlap-prefix 比较；大部分记录 `head` 只截到
  body 前 2 字节，`full`/`data` 是完整明文）。
- 全部 rx 1380/1678 中非 op13 的 298 条不匹配，原因**未定**（疑似截断/时序残片），
  不影响 op13 结论（op13 全过）。

---

## 2. 抓包清单

### 2.1 主证据：`tools/bicap*.jsonl`（真实服 S2C 原始帧，g7 形态；解码器输出）
`总长len` = 15B 下行头 + wire body；`wire/plain` 为 body 长度。
行号 = jsonl 文件行号；`会话s` = `s` 字段（socket 句柄，注意 Windows 会复用，见 §6 注）。

| 文件:行 | s | 总长len | wire | plain | listType | 包头解读 | 自洽 |
|---|---|---|---|---|---|---|---|
| bicap.jsonl:20 | 7428 | 174 | 159 | 159 | 0x00 | count=6 | 159=3+6*26 ✓ |
| bicap.jsonl:21 | 7428 | 18 | 3 | 3 | 0x01 | count=0 | 3=3+0 ✓ |
| bicap.jsonl:22 | 7428 | 20 | 5 | 5 | 0x02 | cap=8,count=0 | 5=5+0 ✓ |
| bicap.jsonl:23 | 7428 | 18 | 3 | 3 | 0x07 | count=0 | 3=3+0 ✓ |
| bicap.jsonl:77 | 7428 | 174 | 159 | 159 | 0x00 | count=6 | ✓ |
| bicap.jsonl:78 | 7428 | 18 | 3 | 3 | 0x01 | count=0 | ✓ |
| bicap.jsonl:79 | 7428 | 20 | 5 | 5 | 0x02 | cap=8,count=0 | ✓ |
| bicap.jsonl:80 | 7428 | 18 | 3 | 3 | 0x07 | count=0 | ✓ |
| bicap2.jsonl:9 | 7428 | 174 | 159 | 159 | 0x00 | count=6 | ✓ |
| bicap2.jsonl:10 | 7428 | 18 | 3 | 3 | 0x01 | count=0 | ✓ |
| bicap2.jsonl:11 | 7428 | 20 | 5 | 5 | 0x02 | cap=8,count=0 | ✓ |
| bicap2.jsonl:12 | 7428 | 18 | 3 | 3 | 0x07 | count=0 | ✓ |
| bicap2.jsonl:67 | 7428 | 174 | 159 | 159 | 0x00 | count=6 | ✓ |
| bicap2.jsonl:68 | 7428 | 18 | 3 | 3 | 0x01 | count=0 | ✓ |
| bicap2.jsonl:69 | 7428 | 20 | 5 | 5 | 0x02 | cap=8,count=0 | ✓ |
| bicap2.jsonl:70 | 7428 | 18 | 3 | 3 | 0x07 | count=0 | ✓ |
| bicap3.jsonl:7 | 7428 | 174 | 159 | 159 | 0x00 | count=6 | ✓ |
| bicap3.jsonl:8 | 7428 | 18 | 3 | 3 | 0x01 | count=0 | ✓ |
| bicap3.jsonl:9 | 7428 | 20 | 5 | 5 | 0x02 | cap=8,count=0 | ✓ |
| bicap3.jsonl:10 | 7428 | 18 | 3 | 3 | 0x07 | count=0 | ✓ |
| bicap3.jsonl:68 | 7428 | 226 | 211 | 211 | 0x00 | count=8 | 211=3+8*26 ✓（背包刷新帧） |
| **bicap4.jsonl:17** | 7428 | 174 | 159 | 159 | 0x00 | count=6 | ✓ |
| bicap4.jsonl:18 | 7428 | 18 | 3 | 3 | 0x01 | count=0 | ✓ |
| bicap4.jsonl:19 | 7428 | 20 | 5 | 5 | 0x02 | cap=8,count=0 | ✓ |
| bicap4.jsonl:20 | 7428 | 18 | 3 | 3 | 0x07 | count=0 | ✓ |
| bicap4.jsonl:72 | 7428 | 174 | 159 | 159 | 0x00 | count=6 | ✓ |
| bicap4.jsonl:73 | 7428 | 18 | 3 | 3 | 0x01 | count=0 | ✓ |
| bicap4.jsonl:74 | 7428 | 20 | 5 | 5 | 0x02 | cap=8,count=0 | ✓ |
| bicap4.jsonl:75 | 7428 | 18 | 3 | 3 | 0x07 | count=0 | ✓ |
| bicap4.jsonl:330 | 7428 | 538 | 523 | 523 | 0x00 | count=20 | 523=3+20*26 ✓（孤立刷新帧） |
| bicap4.jsonl:347 | 8032 | 538 | 523 | 523 | 0x00 | count=20 | ✓ |
| bicap4.jsonl:348 | 8032 | 18 | 3 | 3 | 0x01 | count=0 | ✓ |
| bicap4.jsonl:349 | 8032 | 20 | 5 | 5 | 0x02 | cap=8,count=0 | ✓ |
| bicap4.jsonl:350 | 8032 | 18 | 3 | 3 | 0x07 | count=0 | ✓ |
| bicap4.jsonl:417 | 8068 | 434 | 419 | 419 | 0x00 | count=16 | 419=3+16*26 ✓ |
| bicap4.jsonl:418 | 8068 | 18 | 3 | 3 | 0x01 | count=0 | ✓ |
| bicap4.jsonl:419 | 8068 | 20 | 5 | 5 | 0x02 | cap=8,count=0 | ✓ |
| bicap4.jsonl:420 | 8068 | 18 | 3 | 3 | 0x07 | count=0 | ✓ |
| bicap4.jsonl:470 | 8172 | 434 | 419 | 419 | 0x00 | count=16 | ✓ |
| bicap4.jsonl:471 | 8172 | 18 | 3 | 3 | 0x01 | count=0 | ✓ |
| bicap4.jsonl:472 | 8172 | 20 | 5 | 5 | 0x02 | cap=8,count=0 | ✓ |
| bicap4.jsonl:473 | 8172 | 18 | 3 | 3 | 0x07 | count=0 | ✓ |

合计 **42 帧**，全部解出、全部 listType ∈ {0,1,2,7}、全部自洽。
（`bicap4` 覆盖 5 个完整登录批次 + 1 个孤立 type=0 刷新帧；`bicap/bicap2/bicap3` 各 2/2/1 批次。）

### 2.2 交叉证据：`dnf-noti2/livecap*.jsonl`（客户端 dispatcher 层明文，op13 共 64 条，去重 60 条）
来源标注：`livecap_realsrv*`、`livecap_newchar` 明确为真服；`livecap_prev/run1/run3/login1`
内容结构一致（且 type=1 非空行是 60B，不可能是我们当前服务端产物），但**来源未逐条核验 → 未定**，只作交叉参考。

| 文件 | op13 条数 | listType 计数 | 说明 |
|---|---|---|---|
| livecap_realsrv_20261112.jsonl | 4 | t0×1 t1×1 t2×1 t7×1 | 真服登录批 |
| livecap_realsrv2_20261112.jsonl | 8 | t0×2 t1×2 t2×2 t7×2 | 真服 2 个登录批（第二批 t0=1017B/39 行） |
| livecap_newchar_20261112.jsonl | 4 | 各 1 | 真服新角色登录批 |
| livecap_old_2026-11-12T15-02-52.jsonl | 4 | 各 1 | **与 newchar 逐字节重复，已从合计去掉** |
| livecap_prev.jsonl | 8 | t0×2 t1×2 t2×2 t7×2 | 参考（来源未定） |
| livecap_run1.jsonl | 24 | t0×9 t1×5 t2×5 t7×5 | 参考（含 4 个 type0 背包刷新；t1 非空 8 行） |
| livecap_run3.jsonl | 8 | t0×2 t1×2 t2×2 t7×2 | 参考（来源未定） |
| livecap_login1.jsonl | 4 | 各 1 | 参考（来源未定） |

**所有 64 条 op13 明文首字节都只落在 0x00/0x01/0x02/0x07**，没有 4、没有 0x0b。

---

## 3. 各 listType 的实测 body 十六进制

以下 `plain` 为 g7 解码后的明文 body（`wire` 为 jsonl 里的线上形态）。

### 3.0 type=0（主背包），样本 `tools/bicap4.jsonl:17`
- wire（159B，g7 形态，节选完整）：
  `d6ced6d6d6d6d6d6d6d6d6d6d6d6d6d6d6d6d6d6d6d6d6d629292929d6d2d6d2d6d6d6d6d6d6d6d6d6d6d6d6d6d6d6d6d6d629292929d6ded6ded6d6d6d6d6d6d6d6d6d6d6d6d6d6d6d6d6d629292929d673d65c4976d6ded6d6d6d6d6d6d6d6d6d6d6d6d6d629292929d67fd6184976d6e2d6d6d6d6d6d6d6d6d6d6d6d6d6d629292929d67bd60c1d72d6dad6d6d6d6d6d6d6d6d6d6d6d6d6d629292929d6`
- plain（159B，**完整**）：
  `000600000000000000000000000000000000000000000000ffffffff00010001000000000000000000000000000000000000ffffffff00020002000000000000000000000000000000000000ffffffff006900a2e72800020000000000000000000000000000ffffffff006a00b3e728000d0000000000000000000000000000ffffffff006b00b6f22900030000000000000000000000000000ffffffff00`
- 解读：`[0]=00` type，`[1:3]=06 00` count=6（u16 LE），`159 = 3 + 6×26` ✓。

### 3.1 type=2（仓库），样本 `tools/bicap4.jsonl:19`
- wire（5B）：`def6d6d6d6` → plain（5B）：`0208000000`
- 解读：`02` | `08 00` capacity=8 | `00 00` count=0；无行，`len=5` ✓。

### 3.2 type=7（宠物），样本 `tools/bicap4.jsonl:20`
- wire（3B）：`cad6d6` → plain（3B）：`070000`
- 解读：`07` | `00 00` count=0 ✓。

### 3.3 type=1（装扮）空表，样本 `tools/bicap4.jsonl:18`
- wire（3B）：`d2d6d6` → plain（3B）：`010000`（count=0）✓。

### 3.4 type=1（装扮）**非空**，真服样本 `dnf-noti2/livecap_realsrv_20261112.jsonl:16`
- plain（123B，**完整**）：
  `0102000000a4a300000000000000020000000000000000001e000000000000000000000000000000000000000000000000000000000000000000ffffffff0001004f9d00000000000000020000000000000000001e000000000000000000000000000000000000000000000000000000000000000000ffffffff00`
- 解读：`[0]=01` type，`[1:3]=02 00` count=2，`123 = 3 + 2×60` → **真服 type=1 行宽 = 60B**。
  两行（各 60B）：
  - row0：`0000a4a300000000000000020000000000000000001e000000000000000000000000000000000000000000000000000000000000000000ffffffff00`
  - row1：`01004f9d00000000000000020000000000000000001e000000000000000000000000000000000000000000000000000000000000000000ffffffff00`
- 其它非空样本：`livecap_realsrv2:144`（183B，count=3，`183=3+3×60`）、
  `livecap_run1:563/605/644`（483B，count=8，`483=3+8×60`）。
- 60B 行内部字段布局**未定**（只确认行宽 60 与 count 自洽；按 26B 公共前缀硬套可解析出
  slot 0/1/2、dur 2/1/4 等，但字段语义与后 34B 未核验）。

---

## 4. type=1 行宽：B 线“30 字节”说法 vs 真服实测 60 字节

- **真服实测：60 B/行**。3 个独立非空样本：
  - `livecap_realsrv_20261112.jsonl:16`：123B = 3 + **2×60**
  - `livecap_realsrv2_20261112.jsonl:144`：183B = 3 + **3×60**
  - `livecap_run1.jsonl:563/605/644`：483B = 3 + **8×60**
  - 三种 (count, 剩余字节) = (2,120)/(3,180)/(8,480)，严格成 60 倍比例 → 不可能是 30B 行。
- **B 线“30 字节”的来源（推断）**：我们服务端 `dungeon.py:_noti13_row`（`:508-512`）对
  `listType==1` 只在 26B 公共前缀后多写 `u32 len + 空串`，即 **26+4 = 30B**；
  `game.log` 里我们自己的 `type=1 count=10 bytes=318` 正是 `15+3+10*30`。
  → B 线量的是**我们服务端的包**，不是真服。**结论：真服 60B，30B 说法不成立。**
- 影响（推断，非本次验证）：若我们将来给 type=1 发非空行，客户端会按 60B/行读 → 我们 30B 行会错位。

---

## 5. type=4 结论

**真服不发 `listType=4`**（本轮 102 帧，出现 0 次）。因此没有“真服 type=4 的 body/样例行”可贴。
证据：
1. `tools/bicap*.jsonl` 42 帧 op13 的首字节集合 = {0x00,0x01,0x02,0x07}（§2.1 表）。
2. `dnf-noti2/livecap*` 64 条 op13 明文首字节集合 = {0x00,0x01,0x02,0x07}（§2.2）。
3. 解码器统计：`listType=0x04 出现次数: 0`、`未知 listType 帧: 0`。

`listType=4` 只存在于我们自己的代码：`02-模拟服务端\dnf\game.py:6105-6124`
（注释称 0x479ED0(4)=角色自己的装扮数组；取数源 `worn_bag` slot<9，当前 DB 为空 → 死分支）。
真服的装扮数据走 **type=1**（§3.4 有非空实例：2 行/3 行/8 行）。

---

## 6. 0x0b 频次表

**真服：所有会话 `0x0b` 出现次数 = 0。** 每个登录批次的固定形态是
`type0(主背包) → type1(装扮) → type2(仓库, cap=8, count=0) → type7(宠物)` 四连发，各一次。

### 6.1 tools/bicap*.jsonl 按 (文件, s) 统计

| 文件 | s | t0 | t1 | t2 | t7 | **t4** | **0x0b** |
|---|---|---|---|---|---|---|---|
| bicap.jsonl | 7428 | 2 | 2 | 2 | 2 | 0 | **0** |
| bicap2.jsonl | 7428 | 2 | 2 | 2 | 2 | 0 | **0** |
| bicap3.jsonl | 7428 | 2 | 1 | 1 | 1 | 0 | **0** |
| bicap4.jsonl | 7428 | 3 | 2 | 2 | 2 | 0 | **0** |
| bicap4.jsonl | 8032 | 1 | 1 | 1 | 1 | 0 | **0** |
| bicap4.jsonl | 8068 | 1 | 1 | 1 | 1 | 0 | **0** |
| bicap4.jsonl | 8172 | 1 | 1 | 1 | 1 | 0 | **0** |

> 注：`s` 是 socket 句柄，Windows 会复用（`bicap4` 里 7428 同时出现在第 1/2 批和 L330），
> 所以 `s` ≠ 唯一会话 id。判“登录批次”用 0/1/2/7 四连发来切。
> t0 多出来的帧 = 登录后的背包刷新（`bicap3:68`、`bicap4:330`、livecap_run1 的 4 条，**推断**）。

### 6.2 livecap 文件级计数
`realsrv:{t0:1,t1:1,t2:1,t7:1}`、`realsrv2:{2,2,2,2}`、`newchar:{1,1,1,1}`、
`prev:{2,2,2,2}`、`run1:{t0:9,t1:5,t2:5,t7:5}`、`run3:{2,2,2,2}`、`login1:{1,1,1,1}` —— 全部 t4=0、0x0b=0。

### 6.3 对照：我们自己的服务端才有 0x0b
`0x0b` 的包体形态（`dungeon.py:436-457 noti13_worn_body`：`u8 0x0B + u16 seq + u32 0 + u16 count + rows`）
只出现在我们自己的日志，例如
`02-模拟服务端\logs\game.log:22573`：
`2026-11-09T21:02:54 SENT session=73214 item-list-noti13 type=0x0b count=1 bytes=50 opcode=13`。
→ 所以“真服 0x0b 是否每登录一次”**无法从真服回答（前提不成立）**；
我们服务端那套“每会话只发一份”的去重逻辑（`game.py:2207-2220`）是我们自定的，不是真服依据。

---

## 7. 未定 / 不确定

1. **未定**：type=1 非空 60B 行的字段布局（26B 之后那 34B 的语义、以及 26B 段内个别字段
   与 type=0 是否完全同构）；本次只确认“行宽 60、count×60 自洽”。
2. **未定**：type=2 的 `capacity=8` 语义（是真实容量上限还是本客户端固定值），
   以及 type=2/7 非空时的行宽（真服样本全空表，26B 属**推断**，未实测）。
3. **未定**：`type=4`/`0x0b` “真服不发”的边界 —— 本轮覆盖登录/进城镇/背包刷新等场景，
   不排除其他 UI 操作（打开装扮栏、金库等）触发其它 op13 变体；本轮未覆盖全部操作。
4. **未定**：`livecap_prev/run1/run3/login1` 的“真服”来源未逐条核验（内容上不像我们当前服务端产物，
   但只作交叉参考，主结论仅依赖 `tools/bicap*` + `livecap_realsrv*` + `livecap_newchar`）。
5. **未定**：livecap 全部 rx 已知明文对 1380/1678 中不匹配的 298 条（非 op13，疑似截断/时序残片）；
   op13 部分 64/64 全匹配。
6. **未定**：`game.log` FRAME/PLAIN 判为 AES 上行密文，依据是代码路径
   （`crypto.py:235-255` + `game.py:7011-7019`）+ g7 负对照，本次未在运行时验证 AES 解密。

---

## 8. 复现

```bat
<USERPROFILE>\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe ^
  <USERPROFILE>\Documents\deepseek-harness\default-workspace\_tmp\decode_op13.py
```
只读；输出自检三项 + 全帧清单 + 每类型统计 + type4/0x0b 专项 + 每会话频次表。EXIT=0 表示自检全过。
