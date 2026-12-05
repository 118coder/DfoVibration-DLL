# proto-align 报告 — 模拟服务端 noti2 / 下行包的「字节 + 行为」对齐真服

> 任务：① zlib 级别全局对齐（真服 level 0）；② noti2 subtype0 尾部 77B 对齐；③ subtype0 增量行为；
> ④（2026-11-15 补）op13 `listType=1` 装扮 60B 行的 extended/quantity 字节对齐 → 见 **§8**；
> ⑤（2026-11-15 补）重选补发实验开关 `N2_SELECT_RESEND`（选角/进世界完成后延迟补发全量 noti2）→ 见 **§9**。
> 本轮**只改了 3 个源文件 + 本报告**：`dnf/crypto.py`、`dnf/dungeon.py`、`dnf/game.py`。
> **没有**启动/重启/杀服务端（第一轮时 PID 16016 在跑；第二/三轮开始时已由 lead 停下，本轮**保持停止**、没有启动）、
> **没有**开客户端、**没有**写 `items.db`/任何数据库（第二轮期间 `items.db` 有一处 lead 停服引起的外部改动，见 §7）、
> **没有**改 `tools/` 或 `_probe/` 里的现有文件。
> 自检脚本全部经 stdin 跑（`python -B -`），不落盘、不产 pyc。
> 自检时间：第一轮 2026-11-14 23:53、第二轮（type=1）2026-11-15 00:1x、第三轮（N2_SELECT_RESEND）2026-11-15 00:2x，全部 PASS。

---

## 0. 一句话结论

1. **zlib**：真服游戏服下行 = `zlib(level 0)( g7(明文) )`。`crypto.zlib_compress` 改为读 `ZLIB_LEVEL`（默认 **0**），
   `send_noti` 的 op2 分支不再写死 level 1。用新实现 `zlib.compress(g7(明文), 0)` **逐字节复现 bicap 全部 110/110 帧 op2 线上 body**
   （subtype 0:73 / 1:22 / 2:15；其中 subtype0 73/73）；livecap 136/136 帧 `len(zlib0(g7(true_plain))) == hlen-15`。
2. **noti2 尾部**：从 `tools/bicap*.jsonl` 的 **44 帧「无名称装饰卡 + 无公会」subtype0**（11 个角色 / 5 个会话）对最后 77B
   逐字节取众数，替换 `dungeon.py` 的旧模板。新模板与旧模板**只差 +63 一个字节（0x08 → 0x00）**；
   `NOTI2_TAIL_MODE=legacy` 可回退。教程路径 `REF_TUT_TAIL_HEX` 88B→**77B**（多出的 11B 是 zlib 封装开销），
   并让 `noti2_own_ref_body` 走同一模板；教程 NPC 包 126B→**115B**。
3. **额外发现并修掉的字节差**：`noti2_own_body` 的六字节头里 **growType 以前恒发 0**，真服 39/73 帧 ≠0 →
   修正后 **「头部+装备段」209/209 帧逐字节相等**（之前那份 209/209 结论只在"回灌 grow"的重实现里成立，现网代码其实差这一字节）。
4. **增量**：登录/选角/进世界仍发一次全量；`MOVE_ITEMSPACE` 触发的 `equip-changed-noti2` 默认只发 cmd19 两端里属于
   身上容器(3)的槽（1~2 个，最多 3 个），日志标签 `equip-changed-noti2 delta slots=...`；`N2_EQUIP_DELTA=0` 回退全量。
5. 整包明文对比：选中的 4 个真实样本里，**除模板中归 0 的 9 个动态字节外，0 个非动态差异**；其中一个样本整包 0 差异。
6. **（2026-11-15 补）op13 `listType=1` 装扮行**：真服唯一布局级字节差是行内 **+55 `u32 extended` 恒 `FF FF FF FF`**
   （我们缺省 0）→ 已改为 type=1 缺省 `0xFFFFFFFF`、加 `N13_AVATAR_EXTENDED=0` 回退；数据层 `quantity`（+6）归 0。
   对 3 个真服样本重建：**13/13 行 +55..58 与 +6..9 逐字节相等**，全行只剩 +11 durability 一处（按 lead 指示不改，见 §8）。
7. **（2026-11-15 补）重选补发实验**：新增环境变量 `N2_SELECT_RESEND`（空=关闭，例 `1200,3000`），在每次 cmd4 选角/
   进世界完成后按延迟**额外补发**全量 `own-character-noti2`（登录首条不动），带代际保护（选角/回选角/回城/断线作废旧线程），
   用来验证 `_tmp/reselect-revert.md` 的「重选后 noti2 到得太早、actor 未建好」假设（见 §9）。

---

## 1. 改动清单（文件:行号，均为**改动后**的行号）

### 1.1 `02-模拟服务端/dnf/crypto.py`（共 276 行）

| 行号 | 改动 |
|---|---|
| **L13** | 新增 `import os` |
| **L190-L208** | `zlib_compress(data)`：`zlib.compress(data, 9)` → 读 `ZLIB_LEVEL`（默认 0，越界/非法值回 0）；docstring 记录真服 level 0 证据 |

### 1.2 `02-模拟服务端/dnf/dungeon.py`（共 2220 行）

| 行号 | 改动 |
|---|---|
| **L872-L929** | 新增尾部模板区：`NOTI2_TAIL_LEN=77`、`NOTI2_TAIL_HEX_REF`（新众数模板）、`NOTI2_TAIL_HEX_LEGACY`（旧模板）、`noti2_tail(mode=None)`、`noti2_body_len()`；上方注释记录样本来源、动态字节列表、`+71` 例外、`NOTI2_TAIL_MODE` 三值语义 |
| **L967-L971** | `noti2_own_body`：第 2 个 u8 由恒 0 改为 `role.get('grow', 0)`（growType） |
| **L934-L957** | `noti2_own_body` docstring 更新（77B 尾巴、长度公式、增量说明） |
| **L991-L996** | `noti2_own_body` 尾部：旧的 `if NOTI2_TAIL_MODE=='ref': ... return` 分支 → `out += noti2_tail()`（**未知 mode 不再返回 None**，统一回 ref） |
| **L474-L499** | `_noti13_row` docstring：补 `listType=1` 60B 行结构（`u32 extra_len + extra` → `u32 extended` → `u8 N`） |
| **L503-L507** | `_noti13_row` **quantity**（行内 +6）：`entry` 没显式 `count` 就发 0；显式给了就尊重（真服 type=1 恒 0，见 §8） |
| **L531-L544** | `_noti13_row` **extended**（type=1 行内 +55）：`listType==1` 且 entry 未显式给 `extended` 时默认 **`0xFFFFFFFF`**（真服 13/13 行）；其它 listType 仍发 0；`N13_AVATAR_EXTENDED=0` 回退成 0；显式 `extended` 优先 |

新模板（77B，hex）：
```
0000000000000000000000000000000000000000000000000000000000000000000000000000010000000000000000000001000000000000000000000000640000010000000000ff00ff000000
```
旧模板（legacy，77B）与之只差 `+63: 0x08`：
```
0000000000000000000000000000000000000000000000000000000000000000000000000000010000000000000000000001000000000000000000000000640800010000000000ff00ff000000
```

### 1.3 `02-模拟服务端/dnf/game.py`（共 7342 行）

| 行号 | 改动 |
|---|---|
| **L25-L31** | `from .dungeon import ...` 增加 `noti2_tail` |
| **L93-L115** | `REF_TUT_TAIL_HEX` **88B→77B**；注释写明「88B 是抓包把 zlib(level0) 的 11B 封装开销读多了」；`REF_TUT_NPC_HEX` **126B→115B**（=93+8+14*1，同样裁掉 11B 封装开销） |
| **L1647-L1679** | `noti2_own_ref_body`：docstring 纠正 88B→77B；尾部 `bytes.fromhex(REF_TUT_TAIL_HEX)` → `noti2_tail()`（与主路径同一模板，受 `NOTI2_TAIL_MODE` 控制）；growType 本来就发角色值，保留 |
| **L1682-L1702** | 新增模块级 `noti2_equip_delta_enabled()`（`N2_EQUIP_DELTA`）与 `noti2_delta_slots(src_type,src_slot,dst_type,dst_slot)` |
| **L2235-L2240** | `send_noti` 的 op2 zlib 分支：`zlib.compress(g7_encode(body), 1)` → `zlib_compress(g7_encode(body))`（级别统一由 crypto 的 `ZLIB_LEVEL` 控制） |
| **L3169-L3184** | `_refresh_own_equips` 新增**增量分支**（`rows is not None` 且开关开）：只发本次变更槽，标签 `equip-changed-noti2 delta slots=...`；`rows=None`（登录/进世界）仍走原全量路径 |
| **L3305-L3318** | `_handle_move_item_space`：从 cmd19 两端取「容器 3」的槽（穿=仅 dst、脱=仅 src、两槽互换=两个都带），每行取移动**完成后**的物品号（脱下/清空为 0），交给 `_refresh_own_equips` |
| **L898-L913** | **数据层** `RoleStore.avatar_rows`（type=1 装扮行来源）：把 `item_row()` 对可装备物品的 `count=1`（主背包口径）归 **0** → 所有 type=1 下发路径（L3622/L3722/L6056）的 quantity 与真服一致；durability 不动（见 §8） |
| **L3107-L3190** | 新增 **`N2_SELECT_RESEND` 实验块**（详见 §9）：`_n2_resend_delays()`（解析环境变量）、`_bump_n2_resend_gen()`（代际作废）、`_arm_n2_select_resend()`（按延迟起线程）、`_n2_resend_worker()`（延迟补发全量 `own-character-noti2`） |
| **L2502 / L2704 / L6022 / L6779 / L6853 / L6890** | `N2_SELECT_RESEND` 触发/作废点：cmd7 回选角 bump(L2502)、进世界完成 arm(L2704)、回城 bump(L6022)、cmd4 选角 bump(L6779)+arm(L6853)、教程 `tutorial-enter-complete` arm(L6890) |

---

## 2. 尾部 77B 模板推导（可复核）

### 2.1 样本筛选

`tools/bicap*.jsonl` 里 op2 subtype0 可解帧 **73** 帧（线上 body = zlib+g7，用 `zlib.decompress` 后 `g7_decode` 得明文）。
其中：

| 集合 | 帧数 |
|---|---|
| 全部 subtype0 | 73 |
| 无公会（`guildNameLen==0`） | 61（有公会 12 帧，全是 `bicap4.jsonl`，公会名 "Citris"，len=6） |
| 无公会里「名称装饰卡非 0」 | 17（例 `bicap.jsonl:25` tail[0:8]=`e2e92800e20b1c6b`） |
| **干净样本（无名称装饰卡 + 无公会）** | **44**（11 个角色 / 5 个 socket 会话 / 4 个抓包文件） |

### 2.2 44 帧逐字节分布（只列有变化的偏移；其余 68 字节恒定）

| 尾部偏移 | 44 帧取值分布 | 众数 | 新模板取 |
|---|---|---|---|
| +13 | `00×44` | 00 | 0 |
| +14 | `00×33, 90×11` | 00 | **0（动态）** |
| +15 | `00×33, ea×11` | 00 | **0（动态）** |
| +16 | `00×33, 29×11` | 00 | **0（动态）** |
| +22 | `00×33, 01×11` | 00 | **0（动态）** |
| +23 | `00×29, 01×15` | 00 | **0（动态）** |
| +24 | `00×29, 01×15` | 00 | **0（动态）** |
| +63 | `00×17, 04, 08×5, 0d×2, 0e, 13, 16×2, 38×4, 40, 94×6, cb×4` | 00 | **0（动态）** |
| +64 | `00×44` | 00 | 0 |
| +69 | `00×32, 02×9, 05, 06, 08` | 00 | **0（动态）** |
| +70 | `00×44` | 00 | 0 |
| +71 | `ff×42, 00×2`（11 个角色全员 ff） | **ff** | **ff（按任务「恒 ff」）** |
| +73 | `ff×44` | ff | ff |

- 恒定字节：`+38=01, +49=01, +62=0x64, +65=01, +73=0xff`，其余恒定位为 0（共 68 个）。
- **动态字节列表（写进代码注释）**：`[14,15,16,22,23,24,63,69,71]`；`+71` 例外取 0xff。
- 44 帧里有 **10 帧**的尾部与模板逐字节完全相同（例 `bicap.jsonl:29`，uid=1 `fdsgsg`，N=0 → 该帧整包 0 差异）。
- 交叉验证：把 `dnf-noti2/livecap*.jsonl` 的 `full` 按已知规则裁掉尾部 11B 后可得 **136** 帧 subtype0；
  与 bicap 合计 **209 帧**（与 `_tmp/op2-decode.md` 的 209 一致）。合并后的干净样本并集把动态集合扩为
  `[13,14,15,16,22,23,24,63,69,71]`（+13 仅 2 帧非 0，`op2-decode §5.2` 也记 +13 有 2 帧），
  按任务要求「动态字节归 0、+71=ff」得到的模板与 bicap-only 众数模板**完全相同**。

### 2.3 与旧代码模板的差异

只有 `+63`：旧 `0x08` → 新 `0x00`（旧值来自单条 livecap 采样，不是众数）。

---

## 3. 自检

> 所有自检都**只读**：解码抓包、import 我们的模块（`python -B`，不写 pyc）、不连网、不碰数据库。
> 导入前后 `items.db` / `characters.json` 的 `(size, mtime_ns)` 均未变（脚本内断言，见 §3.6）。

### 3.1 py_compile（3/3 通过）

```
py_compile OK  crypto.py  sha256=8993ffa1417769a0…
py_compile OK  dungeon.py sha256=1c19bda82e2afdbb…
py_compile OK  game.py    sha256=ee97a6edaae8b2ee…
```
（用 `py_compile.compile(src, cfile=<系统临时目录>, doraise=True)`，不在项目里产生 pyc。）

### 3.2 字节自检 ①：头部 + 装备段 209/209

把 209 帧真实 subtype0 的字段（uid / GBK 名字 / job / **grow** / level / 全部装备行）回灌
`dungeon.noti2_own_body`，比较 `built[:equip_end]` 与真实明文：

```
[0] subtype0 样本：bicap 73 + livecap(裁11B) 136 = 209 帧  (op2-decode 报告为 209)
[2] 头部+装备段逐字节相等：209 / 209
    (growType 参与比较：旧版恒 0 时有 39/73 bicap 帧在 +10+nameLen 处不等)
```
装备行补充事实（73 帧 / 209 行）：`slot` 只出现 0..10（0-8 装扮 103 行、9 武器 50 行、10 称号 42 行）；
`flags` 全 0（209/209）、`clearAvatarItemId`/`enchant` 全 0；`N` 分布 `{0:20,1:9,2:22,3:7,4:3,10:9,11:3}`。
→ 说明装备段布局/行宽/字段顺序与真服一致，且我们发 `upgrade=0/amplified=0` 时 flags 字节也一致。

### 3.3 字节自检 ②：整包明文比较（新 77B 尾部模板，动态字节逐个列出）

| 样本 | uid/名字 | N | 我方 len（公式 93+nameLen+14N） | 真服 len | 差异字节 |
|---|---|---|---|---|---|
| `tools/bicap.jsonl:29` | 1 / fdsgsg | 0 | 99 (99) | 99 | **0 个（整包逐字节相等）** |
| `tools/bicap.jsonl:24` | 3 / 木子言 | 1 | 113 (113) | 113 | 5 个，全为动态：尾巴 `+14/+15/+16/+22/+63` |
| `tools/bicap.jsonl:26` | 5 / 麻花疼 | 2 | 127 (127) | 127 | 3 个，全为动态：尾巴 `+23/+24/+63` |
| `tools/bicap.jsonl:27` | 6 / Citris | 3 | 141 (141) | 141 | 8 个，全为动态：尾巴 `+14/+15/+16/+22/+23/+24/+63/+69` |

44 个干净样本里「非动态字节」与模板不一致的总次数 = **0**；其中 10 帧尾部与模板逐字节完全相同。
（注：名称装饰卡/公会帧不在此表，因为模板按任务只覆盖「无卡无公会」形态，见 §5。）

### 3.4 行为自检：全量帧 / delta 帧（构造函数级 + 方法分支级）

构造函数断言（`noti2_own_body`，角色 test01 nameLen=6）：

```
全量帧:   rows=17  len=337  公式=337  tail=77B
delta 帧: slots=[9]     -> rows=1  len=113  公式=113  实际槽=[9]      (a)(b)(c) ✔
delta 帧: slots=[9,10]  -> rows=2  len=127  公式=127  实际槽=[9,10]   (a)(b)(c) ✔
脱下 delta: slots=[9]   -> rows=[(9,0)]（item=0 表示清槽，属推断，见 §6.3）
```
（a）delta 帧行数 == 变更槽数；（b）明文长度 == 93+nameLen+14N；（c）delta 帧只含指定 slot —— 全部断言通过。

`noti2_delta_slots`（cmd19 两端 → 身上容器槽）用例全过：
`(0,5)->(3,9)=[9]`、`(3,9)->(0,5)=[9]`、`(1,2)->(3,0)=[0]`、`(3,0)->(1,2)=[0]`、
`(3,4)<->(3,7)=[4,7]`、`(0,5)->(0,6)=[]`、`(3,9)->(2,7)=[9]`、`(2,7)->(3,10)=[10]`、同槽去重 `[9]`。

`GameSession._refresh_own_equips` 用 `__new__` 造哑会话（不连网）实测分支：
```
N2_EQUIP_DELTA 默认/1 -> 包数=1 label='equip-changed-noti2 delta slots=9 (容器0->容器3 slots=9)' 行数=1
N2_EQUIP_DELTA=0     -> 包数=1 label='equip-changed-noti2 full rows=1 (…)'（旧全量分支）
rows=[]              -> 包数=0（不发空包）
rows=None (登录全量)  -> 走原全量路径（哑会话 role_store=None 时无行可发=0 包；真实登录由调用方带全量装备行）
```

### 3.5 zlib 自检

```
[4] zlib.compress(g7(明文), 0) 逐字节复现 bicap 线上 body：全部 op2 110 / 110
    （subtype 0:73 / 1:22 / 2:15 —— 即 op2 的压缩层对所有 subtype 都一致）
    livecap 136/136 帧：len(zlib0(g7(true_plain))) == hlen-15
    例：明文 113B -> 线上 body 124B（level0 封装开销恒定 11B = 2 头 + 5 块头 + 4 adler32）

ZLIB_LEVEL=None -> level 0；'0'->0；'9'->9；'7'->7；'abc'/'-3'/'99' -> 0（全部与 zlib.compress 对应级别逐字节一致）
game.zlib_compress is crypto.zlib_compress: True
game.py 里 send_noti 用 zlib_compress(g7_encode(body)): True；已无 zlib.compress(...,1): True
```

### 3.6 其它断言（常量/回退/未改动）

```
game.REF_TUT_TAIL_HEX 77B == dungeon.NOTI2_TAIL_HEX_REF ? True
game.REF_TUT_NPC_HEX 115B；长度公式 93+nameLen(8)+14*1 = 115 ? True
旧88B 去掉末尾 11B(zlib封装) 后 == 115B NPC 的尾部 ? True
NOTI2_TAIL_MODE=legacy -> 77B, +63=0x08（旧模板）；未知值 -> 按 ref
教程帧 noti2_own_ref_body(name=风暴剑圣,N=1) len=115 == 93+8+14 ? True；尾部 == noti2_tail()
导入前后 items.db / characters.json (size,mtime_ns) 未变: True True
```

### 3.7 复现方式（不落盘）

```powershell
# 在 <USERPROFILE>\Documents\deepseek-harness\default-workspace 下：
$code = @'
import glob,json,struct,sys,zlib
from collections import Counter
sys.path.insert(0, r"<USERPROFILE>\Desktop\DNF-5.382-完整打包-20261109-141404\02-模拟服务端")
from dnf.dungeon import noti2_own_body, noti2_tail, noti2_body_len, NOTI2_TAIL_HEX_REF
def g7(w):
    o=bytearray(len(w))
    for i,x in enumerate(w): o[i]=((((x>>2)|((x<<6)&0xFF))&0xFF)^0xB5)
    return bytes(o)
def parse(p):
    if p[:1]!=b"\0" or struct.unpack_from("<H",p,1)[0]!=1: return None
    uid=struct.unpack_from("<H",p,3)[0]; n=struct.unpack_from("<I",p,5)[0]; off=9+n
    name=p[9:9+n]; six=p[off:off+6]; off+=6; ec=p[off]; off+=1
    rows=[]
    for _ in range(ec):
        r=p[off:off+14]; rows.append((r[0],struct.unpack_from("<I",r,1)[0],r[5],
            struct.unpack_from("<I",r,6)[0],struct.unpack_from("<I",r,10)[0])); off+=14
    gl=struct.unpack_from("<I",p,off+30)[0]
    if gl>64 or off+77+gl!=len(p): return None
    return dict(uid=uid,name=name,six=six,ec=ec,rows=rows,plain=p,ep=off,tail=p[off:off+77])
frames=[]
for path in sorted(glob.glob(r"tools\bicap*.jsonl")):
    for line in open(path,encoding="utf-8",errors="replace"):
        if not line.startswith("{"): continue
        rec=json.loads(line)
        if rec.get("op")!=2 or rec.get("d")!="in": continue
        body=bytes.fromhex(rec["body"]); p=parse(g7(zlib.decompress(body)))
        if p: p["wire"]=body; frames.append(p)
# 1) 尾部模板 == bicap 干净样本众数
clean=[f for f in frames if f["tail"][:8]==b"\0"*8 and struct.unpack_from("<I",f["plain"],f["ep"]+30)[0]==0]
tpl=bytes(Counter(f["tail"][i] for f in clean).most_common(1)[0][0] for i in range(77))
print("tail mode == REF:", tpl==bytes.fromhex(NOTI2_TAIL_HEX_REF), "clean n=",len(clean))
# 2) 头部+装备段
print("prefix bicap:", sum(noti2_own_body({"id":f["uid"],"name":f["name"].decode("gbk","replace"),
    "job":f["six"][0],"grow":f["six"][1],"level":f["six"][2]}, f["uid"],
    [{"slot":s,"item_id":i,"upgrade":0,"amplified":0,"clear_avatar":c,"enchant":e} for (s,i,fl,c,e) in f["rows"]]
    )[:f["ep"]]==f["plain"][:f["ep"]] for f in frames), "/", len(frames))
# 3) zlib level0 线上复现
def g7e(d): return bytes(((((b^0xB5)<<2)|((b^0xB5)>>6))&0xFF) for b in d)
print("zlib0 wire:", sum(zlib.compress(g7e(f["plain"]),0)==f["wire"] for f in frames), "/", len(frames))
# 4) 行为
b=noti2_own_body({"id":24,"name":"test01","job":0,"grow":0,"level":4},24,[{"slot":9,"item_id":27600},{"slot":10,"item_id":26001}])
print("delta rows=%d len=%d(公式%d)" % (b[21], len(b), noti2_body_len(6,2)))
'@
$code | & "<USERPROFILE>\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe" -B -
```
（注意：上面的第 2 项在 `tools/bicap*.jsonl` 上应输出 `73/73`；含 livecap 的 209/209 版本需先把 `full` 裁 11B，见 §2.2。）

---

## 4. 回退开关（全部运行时生效，不用改代码）

| 开关 | 默认 | 含义 |
|---|---|---|
| `ZLIB_LEVEL` | `0` | 游戏服下行 zlib 级别。**`ZLIB_LEVEL=9` = 旧行为**；`0..9` 可调 |
| `NOTI2_TAIL_MODE` | `ref` | `ref`=新 77B 众数模板；**`legacy`=旧模板（+63=0x08）**；其它值按 ref |
| `N2_EQUIP_DELTA` | `1` | `1`=换装只发变更槽 delta；**`0`=回退旧的全量重建**（仍受 `_probe/equip_mode.txt` 控制，当前该文件=`full`） |
| `NOTI2_ZLIB` | `1` | 既有开关：op2 是否套 zlib（与上述 level 叠加） |
| `NOTI2_LAYOUT` | `count` | 既有开关：subtype0 是否带 u16 条数 |
| `NOTI2_EXP` | 空 | 既有开关：登录 noti2 装备段过滤（none/armor/slot:N） |
| `N2_EQUIP_MAXSLOT` | `10` | 既有开关：`worn()` 过滤槽位上限（真服样本只见 0..10） |
| `N13_AVATAR_EXTENDED` | `1` | op13 `listType=1` 行 extended 缺省值：`1`=`0xFFFFFFFF`（真服值）；**`0`=回退旧值 `0x00000000`**；entry 显式 `extended` 始终优先 |
| `AVATAR_ROW60` / `AVATAR_ROW60_LEN` | `1` / `30` | 既有开关（本次未动）：type=1 行 30B extra 补零长度 |
| `N2_SELECT_RESEND` | 空（关闭） | 【实验】逗号分隔毫秒；每次 cmd4 选角/进世界完成后按各延迟**额外补发**一次全量 `own-character-noti2`。例 `1200,3000`（见 §9） |

---

## 5. 仍未对齐的字节（逐项，含观测分布）

> 说明：模板只覆盖「**无名称装饰卡 + 无公会 + 无强化/附魔**」这一种形态（44/73 帧，真服最常见的形态）。
> 下面按「真服观测 → 我方现在发什么」逐项列出，**没有一项是未知的静默差异**。

| 位置/字段 | 真服观测（bicap 73 帧） | 我方现在 | 状态 |
|---|---|---|---|
| 尾部 `+0..+7` 名称装饰卡（u32 id + u32 到期） | 61 个无公会帧里 **17 帧非 0**（例 `bicap.jsonl:25` = `e2e92800e20b1c6b`） | 恒 `00×8`（无卡形态） | **未对齐（数据缺失：我们没有名称装饰卡数据）**；无卡角色与真服一致 |
| 尾部 `+13` | bicap 全 0；livecap 有 2 帧非 0 | 0 | 动态，未对齐（2/209 帧） |
| 尾部 `+14/+15/+16` | `00×33` vs `90 ea 29 ×11`（4/11 角色，疑某 id=0x0029ea90） | `00 00 00` | **动态，未对齐**（语义未定） |
| 尾部 `+22` | `00×33 / 01×11` | 0 | **动态，未对齐** |
| 尾部 `+23`、`+24` | 各 `00×29 / 01×15` | 0 | **动态，未对齐** |
| 尾部 `+30` 起的公会段（u32 guildNameLen + 公会名） | 73 帧里 **12 帧** `guildNameLen=6` + 名字（全是 "Citris"，`bicap4.jsonl`）；变长 | 恒 `guildNameLen=0`（不支持公会名） | **未对齐（功能未实现）**；无公会角色与真服一致 |
| 尾部 `+63` | 11 种取值：`00×17, 04, 08×5, 0d×2, 0e, 13, 16×2, 38×4, 40, 94×6, cb×4`（疑疲劳值/动态计数，随时间变） | 0 | **动态，未对齐**（我们算不出这个值） |
| 尾部 `+69` | `00×32, 02×9, 05, 06, 08` | 0 | **动态，未对齐** |
| 尾部 `+71` | `ff×42 / 00×2`（11 个角色全员 ff） | `ff` | 按任务「恒 ff」；2/44 帧真服为 00（已知例外） |
| 名字后装备行 `flags` | 209/209 行 = 0 | `(upgrade<<1)|amplified`（当前 DB 全 0 → 也发 0） | 无强化时一致；**有强化/增幅的角色无真服对照（未定）** |
| 装备行 `clearAvatarItemId` / `enchant` | 209/209 行 = 0 | 取 DB 字段（当前全 0） | 一致；非 0 时无真服对照（未定） |
| 装备行 slot 11-18（我方防具槽） | **209 行里 0 次出现**（真服样本只穿 0-10） | `worn()` 已过滤 `slot<=10`（`N2_EQUIP_MAXSLOT`），不会多发 | 不发即不会错；「真服是否本应发 11-18」**未定**（无对照） |
| 线上 body 长度 | 明文 + 11（zlib0） | 明文 + 11 | ✅ 已对齐 |

**未覆盖/未改的路径（明确列出）**：

1. `n2own_compact=on` 时 `noti2_compact_body` 仍用 `REF_ENTITY_HEX` 那条**真实抓包样本原样**作尾部（它自己的 +23/+24=1 属动态值，不是模板）；
   当前 `dungeon_mode.txt` 里 `n2own_compact=off`，登录主路径不走它，未改。
2. `noti2_party_body`（**subtype 1** 队伍/自己完整信息，87B 属性块）不在本任务三项内，未动。
3. 7001 频道服（`entrance.py`）的 `zlib.compress(..., 9)` 是另一套（AES 后压缩），**不在允许改的文件内**，未动；
   「全局 zlib level」只覆盖 `crypto.zlib_compress` 的全部调用点 + `send_noti`。
4. 抓包侧 `livecap` 的 `full` 多 11B 是**抓包工具行为**，不是服务端问题；本轮未改任何抓包/工具文件。

---

## 6. 风险

1. **zlib level 0 会让所有游戏服下行 body 变大**（比 level 1/9 大，最多约等于「明文 + 压不动时」的大小；对 op19/op29/noti13 这类几百字节包影响很小）。
   真服本来就是 0，客户端按真服包长工作，理论安全；但**线上流量/单包字节数**会变，日志里的 `bytes=` 会变大，属预期。
2. **delta 帧不再包含未变更槽**：如果客户端某些分支其实要求「每帧全量重建」（此前 `_probe/equip_mode.txt=full` 就是全量），
   表现可能是换装后其它部位/面板不刷新 → **回退：`N2_EQUIP_DELTA=0`**（重启服务端后生效）。
3. **脱下装备的 delta 用「item_id=0 行」表达清槽**，真服抓包里**没有脱下样本**可对照（属推断）。
   若客户端对 item 0 行处理异常（理论上=空槽），同样 `N2_EQUIP_DELTA=0` 回退。
4. **growType 改为角色真实值**：当前 20 个角色 `grow` 全 0，故对现网**零可见变化**；将来出现 grow≠0 的角色时客户端表现未验证。
5. **教程 NPC 包裁 11B（126→115）**：被裁的 11B 是客户端解码缓冲里的残留（zlib 封装开销 `d629d629d6d6d6882b57f8`），理论上更接近真服；
   若教程流程出现异常，把 `REF_TUT_NPC_HEX` 末尾加回这 11B 即可恢复旧值（126B）。
6. **改动只在服务端下次启动后生效**：第一轮结束时 PID 16016 仍在跑旧代码；第二轮开始时已由 lead 停止（本轮**没有启动**）。
   下次启动即加载新代码。
7. `NOTI2_TAIL_MODE` 设成**非 ref/legacy 的字符串**时：旧代码会让 `noti2_own_body` 返回 `None`（包发不出去→客户端等价丢实体），
   现在统一按 ref 发；若外部脚本依赖「未知值=不发包」这个副作用，行为会变（已在此说明）。
8. 本报告**只对齐了字节与换装增量行为**，没有验证客户端实际渲染效果（任务禁止开客户端）；「模型是否刷新/装备栏是否正确」
   仍需用户下次进游戏真机确认。
9. **type=1 extended=0xFFFFFFFF**：客户端读它之前自己先把栈值置 0xFFFFFFFF（type1-rows.md §1.2），所以发 FFFFFFFF 与客户端
   缺省一致、风险低；真机若出现装扮期限/图标异常 → `N13_AVATAR_EXTENDED=0` 回退。
10. **type=1 quantity 归 0 没有单独环境开关**：改动在数据层 `game.RoleStore.avatar_rows`（装扮行 count→0）。
    真服样本 13/13 行是 0，但也无真机验证；若要回退，把这 3 行还原成直接 `return self.item_store.avatar_rows(...)` 即可。

---

## 7. 未改动证据（本轮只写了 3 个源文件 + 本报告）

| 对象 | 证据 |
|---|---|
| 服务端进程（第一轮） | `Get-Process -Id 16016` 仍在；`Get-NetTCPConnection` 7001/7002 的 OwningProcess=16016；启动时间 2026-11-14 23:41:55（早于本轮改动） |
| 服务端进程（第二轮） | 本轮开始时已**由 lead 停止**（进程不存在）；本轮**没有启动/重启**，只做只读构建与自检 |
| `items.db` | **外部改动（非本次 agent）**：mtime=2026-11-15 00:01:21，同时 `items.db-wal/-shm` 消失（观测）；00:00:00 出现备份 `items.db.bak-before-slots-20261115-000000`（观测）。**推断**：lead 停服流程（killhint.txt.beat mtime 00:00:29）关闭 SQLite → WAL checkpoint。本 agent 全程**没有打开/写 DB**：只 `import dnf.*`；静态核对 `dnf/items.py` 的 `sqlite3.connect` 只在 `ItemStore` 方法内（L456），模块顶层无可执行 DB 语句；该写入时间也早于本 agent 第一次自检运行（≈00:03） |
| `characters.json` | mtime=2026-11-14 23:58:33（lead 停服前服务端自己落盘，早于第二轮开始 00:00:48）；本 agent 未写 |
| `killhint.txt.beat` / `_probe/equip_mode.txt` | 均外部文件：`killhint.txt.beat` mtime 00:00:29（lead 停服流程）；`_probe/equip_mode.txt` size=5（内容仍为 `full`），mtime 2026-11-14 11:23:25 未变 |
| `tools/bicap.jsonl` | size=22873，mtime=2026-11-13 23:46:53 未变 |
| `dnf-noti2/livecap_realsrv_20261112.jsonl` / `livecap_realsrv2_20261112.jsonl` / `livecap_run1.jsonl` | 只读；mtime 均早于本轮（2026-11-12 及以前） |
| 客户端 | 未启动（未执行任何 client 命令） |
| 自检脚本 | 全部 `python -B -` stdin 执行，不落盘、不产生 pyc |

改动文件 sha256（前 16 位，最终版）：
`crypto.py 8993ffa1417769a0…`（未变） / `dungeon.py 5108d1440e7625ee…`（二轮） / `game.py b786d20c159f0bd5…`（三轮，见 §9）（完整值见自检输出）。

---

## 8. type=1 行对齐（op13 / ITEM_LIST 装扮 60B 行，2026-11-15 补）

> 依据：`_tmp/type1-rows.md`（客户端 `reads` 序列 + 反汇编 + 3 个真服登录批样本）。
> 本轮仍**只改 3 个源码文件 + 本报告**；服务端由 lead 停着，**没有启动**。

### 8.1 结论

真服 `op13 listType=1`（装扮）行 = **60B**，我们的**布局/字段顺序/行宽本来就全对**，只有两处差异：

| 项 | 真服 | 我们（改前） | 性质 |
|---|---|---|---|
| 行内 **+55 `u32 extended`** | **恒 `FF FF FF FF`**（13/13 行） | 缺省 `00 00 00 00` | **布局级字节差（本次对齐）** |
| 行内 **+6 `u32 quantity`** | 恒 `0`（13/13 行） | `1`（`items.py item_row()` 对可装备物品发 1，主背包口径） | **数据层差异（本次对齐）** |
| 行内 +11 `u16 durability` | `0/1/2/4`（13 行：12 行非 0） | 记录值（装扮恒 0） | 按 lead 指示**不改** |

### 8.2 改动（文件:行号）

| 文件:行号 | 改动 |
|---|---|
| `dungeon.py:503-507` | `_noti13_row` quantity：`entry` 没显式 `count` 就发 **0**；显式给了就尊重（数据层已归零，双保险） |
| `dungeon.py:531-544` | `_noti13_row` extended：**`listType==1` 且 entry 未显式给 `extended` 时默认 `0xFFFFFFFF`**；其它 listType 仍发 0；显式 `extended` 优先；**`N13_AVATAR_EXTENDED=0` 回退成 0** |
| `dungeon.py:474-499` | `_noti13_row` docstring 补 type=1 60B 行结构（`u32 extra_len + extra` → `u32 extended` → `u8 N`） |
| `game.py:898-913` | **数据层** `RoleStore.avatar_rows`：装扮行 `row['count']=0`（`item_row()` 的 1 是主背包口径）；durability 不动 |

> 说明：`items.py` 不在允许修改的文件列表内，所以 `item_row()` 的 `count=1` 保持原样；归零在它的**上层**
> `game.RoleStore.avatar_rows`（装扮专用数据层）完成 —— 所有 type=1 下发路径（`game.py:3622/3722/6056`）都经过它。

### 8.3 自检（对 type1-rows.md §2 的 3 个非空样本逐字节重建）

样本（`dnf-noti2/livecap*.jsonl` 的明文 body；读包 `reads` 序列已由 type1-rows.md 核对）：

| # | 文件:行 | body | count |
|---|---|---|---|
| A | `dnf-noti2/livecap_realsrv_20261112.jsonl:16` | 123B | 2 |
| B | `dnf-noti2/livecap_realsrv2_20261112.jsonl:144` | 183B | 3 |
| C | `dnf-noti2/livecap_run1.jsonl:563` | 483B | 8 |

自检链路（端到端，走真实代码）：真服行 → 模拟 `items.py item_row()`（可装备 → `count=1`）→
**实际调用 `game.RoleStore.avatar_rows`**（数据层归零）→ `dungeon.noti13_items_body(1, rows, 40)` → 与真服 body 逐字节比较。

```
py_compile OK x3

[样本 A] body=123B count=2 行宽=[60]
  数据层 avatar_rows：entry count -> [0]（应为 0）
  重建 body=123B；头部 010200 vs 真服 010200
  60B 行逐字节：差异 2 处；按行偏移统计=[11]
     row0 +11 真服=02 我方=00 [允许(数据字段)]
     row1 +11 真服=02 我方=00 [允许(数据字段)]
  +55..58 extended 与真服相同: 2/2 行（真服值 0xffffffff）
  +6..9  quantity 与真服相同: 2/2 行
[样本 B] body=183B count=3：差异 3 处，全部 +11（真服 2/2/1）；extended 3/3；quantity 3/3
[样本 C] body=483B count=8：差异 7 处，全部 +11（真服 0/2/4/4/2/2/4/2，仅 dur=0 的 row0 无差异）；extended 8/8；quantity 8/8

[回退开关] N13_AVATAR_EXTENDED=0 -> rebuilt +55..58 = 00000000（旧值）
[显式值优先] entry extended=0x12345678 count=7 -> row[55:59]=78563412 row[6:10]=07000000
[其它 listType 不受影响] type=0/2/7/11 行（26B）extended 缺省仍 00000000

ALL TYPE1 CHECKS PASS
```

- **+55..58 extended：13/13 行与真服逐字节相同**（本次目标达成）；
- **+6..9 quantity：13/13 行与真服逐字节相同**（数据层归零生效）；
- 逐字节差异**只剩 12 处**（13 行里 dur=0 的那 1 行无差异），**全部在 +11 durability** —— 按 lead 指示保持 0，属明确不改的数据字段；
- 其余全部字节（前 21B 前缀、+21..+24 extra_len、+25..54 的 30B 全零块、+55..58 extended、+59 N 及头部 3B）**逐字节相等**。

### 8.4 仍差哪几个字节（逐项）

| type=1 60B 行内偏移 | 真服 | 我方 | 状态 |
|---|---|---|---|
| **+11..+12** durability | 13 行取值 `2,2,2,2,1,0,2,4,4,2,2,4,2`（12 行非 0） | 0（记录值，装扮记录恒 0） | **仍差（按 lead 指示不改）**；语义未定（type1-rows.md §9-3） |
| +6..+9 quantity | 0（13/13） | 0 | ✅ 本次已对齐 |
| +55..+58 extended | `ff ff ff ff`（13/13） | `ff ff ff ff` | ✅ 本次已对齐（`N13_AVATAR_EXTENDED=0` 回退 `00×4`） |
| +25..+54 extra 30B | `00×30`（13/13） | `00×30`（`AVATAR_ROW60=1` 补零） | ✅ 相等（语义未定，见 type1-rows.md §9-1） |
| +0..+5 / +10 / +13..+24 / +59、头部 3B | 见 type1-rows.md §2/§3 | 同 | ✅ 逐字节相等 |

未覆盖：type=1 行的 `slot/itemId` 数据来自 `items.db` 装扮容器，本轮只改 quantity 口径，未改数据源；
`extra 30B`/`N×u32` 语义未定（无正样本），未尝试填非零值。

---

## 9. 重选补发实验（`N2_SELECT_RESEND`，2026-11-15 补 / 服务端保持停止）

> 依据：`_tmp/reselect-revert.md` §0/§4 的反汇编结论 —— 客户端 `noti2 subtype0` 每帧都把 26 槽写进
> `CNUser+0x14`，但「套用到可绘制 actor」受 `[CNUser+0x2E8]!=0` 门控；而「自己」的 actor 只在
> `[CNUser+0x2E8]==0` 时创建（`0x444820`）。→ 验证假设：**重选后我们的 noti2 到得太早（actor 未建好），
> 数据只进 CUserInfo、没落到新 actor → 外观回退**。
> 本轮只改 `game.py`（crypto/dungeon 未动）；服务端仍由 lead 停着，**没有启动**。

### 9.1 开关

| 项 | 值 |
|---|---|
| 环境变量 | `N2_SELECT_RESEND` |
| 语法 | 逗号分隔毫秒列表，如 `N2_SELECT_RESEND=1200,3000`；`0` 也合法 |
| 默认 | **空 = 关闭**（不改任何现有行为） |
| 边界 | 非法项忽略；负数/非整数跳过；单项上限 **600000ms(10min)**；重复值去重 |
| 生效时机 | 进程启动时由环境变量带入；arm 时才读取，**改动只在服务端重启后生效** |
| 触发点 | ①每次 cmd4 选角（应答发出后）；②`enter-world-complete`（普通进城）；③`tutorial-enter-complete`（教程） |
| 作废点 | ①cmd4 选角（新选角先 bump）；②cmd7 回选角；③回城 `_return_to_town`；④断线（worker 检查 `self.closed`） |
| 日志 | arm：`N2_SELECT_RESEND armed anchor=select delays=1200,3000 role=24 gen=1`；发包：`own-character-noti2 resend +1200ms`；作废：`N2_SELECT_RESEND cancel gen=2 (cmd4-select)` |

### 9.2 实现（文件:行号）

| 行号 | 内容 |
|---|---|
| `game.py:3107-3190` | 新增实验块：`_n2_resend_delays()` L3122-3138（解析）、`_bump_n2_resend_gen()` L3140-3146（代际）、`_arm_n2_select_resend()` L3148-3164（起线程）、`_n2_resend_worker()` L3166-3190（延迟补发） |
| `game.py:6779` / `6853` | cmd4 选角：先 `_bump_n2_resend_gen('cmd4-select')`；选角应答发出后 `_arm_n2_select_resend('select')` |
| `game.py:2704` | 普通进城 `enter-world-complete` 之后 `_arm_n2_select_resend('enter-world')`（`_handle_report_position` 的 `town_roster_sent` 保证每世界只 arm 一次） |
| `game.py:6890` | 教程路径 `tutorial-enter-complete` 之后 `_arm_n2_select_resend('tutorial-enter-complete')` |
| `game.py:2502` | cmd7 回选角：`_bump_n2_resend_gen('cmd7-return-select')` |
| `game.py:6022` | 回城 `_return_to_town` 开头：`_bump_n2_resend_gen('return-town')` |

**补发内容**（`_n2_resend_worker`）：`equips = role_store.worn(role_id)` → `noti2_own_body(role, unique_id, equips)` →
`send_noti(2, body, 'own-character-noti2 resend +<ms>ms')`。与登录首条**同一构造函数**（全量、77B 尾部、zlib level 0），
不修改、不替换登录首条（它仍由原路径发；本实验只是「额外再发」）。worker 依次检查：`closed` → 代际 → 当前角色 id →
`role_store` 非空 → `dungeon_config.n2own`。

### 9.3 自检（全部 PASS，`python -B -` stdin）

```
py_compile OK x3
[1] 解析 N2_SELECT_RESEND：None/''/'   '->[]；'1200'->[1200]；'1200,3000'->[1200,3000]；' 1200 , 3000 '->[1200,3000]
    '0'->[0]；'abc'->[]；'abc,,-5,20x'->[]；'10,10,20'->[10,20]；'999999999'->[600000]   （全部与期望一致）
[2] 关闭（默认空）时 arm 不产生任何发包：sends=0, armed=False
[3] N2_SELECT_RESEND=10,20 → 两包，标签=['own-character-noti2 resend +10ms', 'own-character-noti2 resend +20ms']；
    两包均为 op2 / subtype0 / equips=17 / len=93+nameLen+14N（337B）
[4] 代际保护：arm 后立刻 bump（=又选角）→ sends=0；日志 'N2_SELECT_RESEND cancel gen=1 (cmd4-select)'
[5] 断线保护：arm 后 closed=True → sends=0
[6] 角色已换(role.id 99) / role_store=None → sends=0
[7] 源码静态：_arm 调用点 3 处（select/enter-world/tutorial）、_bump 调用点 3 处（op4/cmd7/return-town）、
    日志标签 'own-character-noti2 resend +%dms' 存在、原登录标签 'own-character-noti2 equips=%d' 未被改
ALL N2_SELECT_RESEND CHECKS PASS
```

### 9.4 怎么用（给 lead / 实验者）

```powershell
# 服务端启动前设置环境变量（当前服务端是停的）：
$env:N2_SELECT_RESEND = "1200,3000"
# 建议配合清干扰项（reselect-revert.md 的 E0）：
$env:LATE_EQUIP_REFRESH = "0"
# 并把 _probe\equip_replay.txt / worn_avatar.txt 临时改名（本 agent 不改，留给 lead 决定）
```
预期日志（重选一次后，test01/equips=10 → bytes=265）：
```
N2_SELECT_RESEND armed anchor=select delays=1200,3000 role=24 gen=<n>
own-character-noti2 resend +1200ms bytes=265 opcode=2
own-character-noti2 resend +3000ms bytes=265 opcode=2
... enter-world-complete 之后:
N2_SELECT_RESEND armed anchor=enter-world delays=1200,3000 role=24 gen=<n>
own-character-noti2 resend +1200ms / +3000ms
```
判据：若 +1.2s / +3.0s 的补发到达后外观恢复 → 支持「时序/actor 生命周期」假设；仍不恢复 → 时序不是主因
（转 reselect-revert.md 的 E1/E3/E4）。

### 9.5 风险

1. **每进一次世界最多多 `len(delays) × 2` 条全量 noti2**（select 锚 + enter-world 锚；教程路径为 select + tutorial 锚）。
   默认关闭；只用于实验。多发的都是与登录同构的普通 subtype0 包（真服一次登录批本身也会发多条 subtype0，客户端能处理）。
2. **延迟期间若客户端还在加载/切场景**，noti2 可能被丢弃 —— 这本身也是实验要观察的点。
3. **竞态**：代际检查与 `send_noti` 之间若正好切世界，最多多发一条；`send_noti` 对断线有保护（`SEND_SKIP`）。
4. `_n2_resend_gen` 只在 3 处显式 bump + 断线（`closed`）兜底；**以后新增换世界路径时需同步加 bump**。
5. 不落库、不改协议格式、不改登录首条 noti2；`crypto.py` / `dungeon.py` 本轮未动。
6. 未验证真机效果（服务端禁止启动、客户端禁止开）；本轮只做代码 + 单元级自检。
