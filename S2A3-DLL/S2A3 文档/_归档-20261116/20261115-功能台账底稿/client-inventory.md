# 真实 5.382 客户端 · 协议面 / 系统面盘点（只读）

> **基准**：国服 5.382 客户端（`01-客户端\DNF_unpacked.exe`，5.3.82.0）对真实服（国服线上 / S2A3 群服同一构建）的抓包 + 活进程 dump。
> **用途**：给功能台账一个"分母"——真实客户端一共多少协议入口、各自属于哪个系统、哪些是模拟服必须覆盖的。
> **约束**：全程只读。没有启动/停止任何客户端或服务端，没有改 `02-模拟服务端`、`tools\`、`_probe\`；唯一写入就是本文件。
> 本报告生成于 2026-11-15（Asia/Shanghai）。文末 §8 给出全部证据文件与复现命令。

## 0. 五条要点（先看这里）

1. **383 条 = class 0（noti，S→C）收包分发表**，编号 `0x000–0x17E`（0..382）**连续无洞**。它**不包含 class 1（cmd）**——cmd 是另一套 16 位编号空间（官方枚举 607 条），客户端走 VMP/switch + 场景模块分发，没有这张表（`03-解析文档/client-dispatch.md:39-52,63-80`）。
2. **名称覆盖 383/383**：全部能从官方 70S2A3 服务端枚举（`03-解析文档/opcodes.md` noti 列）取到名字。但 5.382 客户端自己的名字表（`0x1538CB8`）字符串被抹白（`opcodes.md:1-7`），所以这些名字是**"唯一外部可靠源 + 编号对齐推断"**，且已实测到版本漂移（§1.4）。
3. **用途直接实证 44 条**：真实服抓包里实际出现过（S2C class0）。**77 条客户端 handler 仍是 `ret` 桩**（注册了槽位但没装实现，收到即丢）——这是"客户端不需要/不处理"的硬证据。
4. **A/B/C = 27 / 279 / 77**：A = 跑通现有闭环（登录→城镇→副本→战斗→拾取→商店→任务→技能→邮件）必须实现的 class0 包；B = 可选/低频/社交/活动/未验证；C = 77 个 ret 桩（客户端无实现，无需服务端）。
5. **外观关键通道**：真实服只在 **noti2 subtype0 的装备段**里携带"穿戴态"（14B/行：slot 0–8 装扮、9 武器、10 称号）；op13 只报容器内容（真服只有 `type 0/1/2/7`），**`0x0B` 与 `listType=4` 在真实服不存在**；客户端 9 格装备面板是本地 UI 缓存，任何服务端包都不刷新它（§4.4–4.5）。

## 1. 383 条 handler 全表统计

### 1.1 这张表是什么、怎么取到的

- 收包分发链：socket → 解密/解压 → dispatcher `0x004140E0` → 门控 `0x00E87AF0(opcode)`（返回 1 才继续）→ **class 0（noti）** 调 `0x0043D660`，其内部 `if (opcode < 0x17F) handler = table[opcode]`；表在 **`0x153BD70`**，`.data` 里静态全是 `ret` 桩，启动后由 `0x43D520` 注册（`03-解析文档/client-dispatch.md:39-52,94-110`、`05-分析成果/noti2分发与自角色_实证_20261114.md:23-38`）。
- 本表数据 = **2026-11-14 活进程 dump**：`05-分析成果/opcode_handlers_runtime_20261114.txt:1-384`（383 行，`op 0..0x17E`），handler 地址与另一份 dump `02-模拟服务端/_probe/handler_tables_20261105/tables_live.json` 逐项一致。
- **class 判定是硬的，不是猜的**：只有 class=0 分支才调 `0x43D660`（`client-dispatch.md:24-27`）；帧头 `[0]=class`、`[1:3]=opcode`（`03-解析文档/protocol.md:42-47`），分发器读 `word [pkt+1]`（`noti2…md:30`）。因此**这 383 条全属 class 0**，class 1 一条都不在这张表里。
- 上界 `0x17F=383` 同时也是**客户端侧的硬限制**：class0 opcode ≥383 不进表、不派发（`client-dispatch.md:41-52`）。官方 noti 枚举 563 条里 383–562 这一段，本 build 客户端**收不到**（§7-6）。

### 1.2 关键统计（与上表数据块对应）

| 项 | 数 | 出处 |
|---|---|---|
| 表项 / 编号范围 | **383 / 0..382（0x000–0x17E）** | 本文件数据块 + `opcode_handlers_runtime_20261114.txt` |
| class 0 / class 1 分布 | **383 / 0**（本表）；class1 伴生面见 §2 | §1.1 |
| 有官方枚举名 | **383 / 383** | `opcodes.md` noti 列 |
| 客户端已装真 handler | **306** | `tables_live.json`（stub=false） |
| 仍是 `ret` 桩（未装） | **77** | 上表 `STUB_LIST`；`client-dispatch.md:125-134` 给过同一组的前半段 |
| 真实服抓包实际出现（S2C cls0） | **44** | `OBSERVED_S2C_CLS0`；来源见 §8 |
| 在官方 25 项门控黑名单 | **25** | `GATE_BLACKLIST`、`opcodes.md:16-53` |
| handler 落在 `.text` 之外 | **3**（op357/358/359 → `0xEB80A0/E0/110`，dump 标 `other`） | `opcode_handlers_runtime_20261114.txt:359-361` |

### 1.3 "已确认名称 / 用途"到底多少条

分三层，别混：

1. **名称层：383/383 都有名字**。来源是官方 70S2A3 服务端 `ENUM_NOTIPACKET_*` 符号顺序（`opcodes.md:1-7`）；5.382 客户端自带名字表被抹白，所以这是"外部枚举 + 编号对齐"，**不是直接读到客户端名字**。
2. **行为层：44/383 有直接实证**（真实服抓包里出现过，且其中约 20 条在 `_tmp/op2-decode.md`、`op13-decode.md`、`noti2分发…md` 里逐字节解出了布局）。见 §3、§4。
3. **客户端实现层：306 有 handler、77 是 `ret` 桩**。77 条"名字有、客户端不处理"——它们即使有官方名，**在 5.382 客户端上没有可观察用途**，本报告记为"未实现/未知"。
4. **剩余 262 条（383−44−77）**：只有官方枚举名，没有任何 5.382 上的行为证据 → 本报告统一标 **"仅名/未验证"**，分档时按"无法证伪必要性"处理（§5）。

> 所以一句话：**名称 383 可用；用途有实证 44；客户端无实现 77；其余 262 条用途=未知/未验证。** 本报告不编造这 262 条的名称以外的任何语义。

### 1.4 名称可靠性警示（版本漂移已实测）

官方枚举来自 **70S2A3**，基准客户端是 **5.382**，两者不是同一 build；编号大段延续，但**至少 4 处名字与 5.382 实测语义冲突**：

| op | 70S2A3 枚举名（`opcodes.md`） | ACT4 源码名 / 5.382 实测（`05-分析成果/live-capture-20261111/差异总表.md:71-97`） |
|---|---|---|
| 40 | `DROP_ITEM`（`opcodes.md:101`） | `GroundItemSpawned`（`差异总表.md:85`） |
| 120 | `PVP_REVIVE`（`opcodes.md:181`） | `ClientFeatureFlags`（`差异总表.md:87`）；登录批 17B，名字与场景不符 |
| 127 | `GUILD_MEMBER_INFO`（`opcodes.md:188`） | `AllDieMonster`（`差异总表.md:88`） |
| 136 | `CHANGE_HP`（`opcodes.md:197`） | `TutorialBootstrap（空体）`（`差异总表.md:89`）；真实服登录批确实是**空体** |

→ 低号段（0–53）有行为/双源交叉，名称可信度高；**高号段（尤其 ≥108、≥288）名称只能当"线索"**。附录表里统一用官方枚举名，不代表已验证。

### 1.5 门控黑名单（25 项）对盘点的意义

门控 `0xE87AF0` 在**选角/频道会话**里对 25 个 opcode 恒拒绝，全部是"世界态文档"：`USERINFO / ITEM_LIST / SKILLINFO / QUEST_LIST / DUNGEON_INFO / EXP / PLAY_RESULT / DROP_ITEM…`（`opcodes.md:16-53`；本项目用 Frida 独立复现，`client-dispatch.md:281-306`）。解释：这些包只在"世界会话"里被接收；我们是在选角会话上塞世界态文档（`03-解析文档/entrance-and-login.md:152-170`）。

- 对模拟服的含义：**这些包必须发**（A 档里有 14 个在名单内），但客户端能否收下取决于 **FORCE_GATE 补丁**（NOP `0x414419`，`client-dispatch.md:483-489`）或真实的世界会话状态。
- 本报告 §1.2 的"observed 44"是**真实服抓包**（真客户端+真服务器）里出现的，不受我们会话门控影响，可当需求依据。

### 1.6 原始统计与名单（机器生成；正文数字引自这里）

| item | value |
|---|---|
| entries | 383 |
| index range | 0..382 (0x000..0x17E) |
| class0 noti entries | 383 |
| class1 cmd entries | 0 |
| names from opcodes.md noti column | 383 / 383 |
| handlers installed (non-stub) | 306 |
| ret-stub slots | 77 |
| observed in real S2C cls0 captures | 44 |
| gate blacklist size | 25 |
| handlers outside .text (dump other) | 3 (op 357/358/359 -> 0xEB80A0/0xEB80E0/0xEB8110) |

STUB_LIST=25 62 63 67 108 109 110 111 112 113 114 115 116 117 118 119 123 129 133 135 166 167 171 172 173 174 175 179 184 192 198 199 202 203 204 205 207 212 218 230 234 235 237 238 240 241 243 245 253 256 264 272 274 281 298 299 303 306 307 313 314 315 325 332 333 334 335 336 337 338 339 346 352 375 380 381 382

OBSERVED_S2C_CLS0=1 2 3 5 9 13 14 19 21 22 23 24 26 27 28 29 30 31 34 35 37 38 39 41 53 97 99 120 127 136 185 187 188 191 197 208 209 219 257 270 282 287 291 292

GATE_BLACKLIST=2 3 4 9 13 14 15 19 21 27 28 29 31 32 33 34 35 37 38 40 65 76 83 85 127

NAME_CONFLICTS: 120 enum=PVP_REVIVE vs ACT4=ClientFeatureFlags ; 127 enum=GUILD_MEMBER_INFO vs ACT4=AllDieMonster ; 136 enum=CHANGE_HP vs ACT4=TutorialBootstrap ; 40 enum=DROP_ITEM vs ACT4=GroundItemSpawned

## 2. class=1（cmd）伴生面：不装进 383 分母，但必须单独盘

> 结论：383 这条分母**只覆盖"服务端→客户端的 noti 广播"**。真实客户端还在一套独立的 16 位 `cmd` 编号空间里收发，官方枚举 607 条（`opcodes.md:10-14`）。class1 的分发不在 `0x153BD70` 表里：客户端先走 `0x1E6E3CA`（VMP）+ 按场景模块分发（`client-dispatch.md:63-80`），**静态读不到**，只能用运行时抓包盘。

### 2.1 实测到的 class1 面（数据块见上）

| 方向 | 数量 | 来源与含义 |
|---|---|---|
| **S→C class1**（服务端→客户端，应答/ack 为主） | **44 种** | bicap/livecap 真实服抓包；如 `op4` 选角应答、`op19` 移动物品应答、`op21` 购买应答、`op46` 拾取应答、`op98/99` 邮件、`op144` 信件状态（`05-分析成果/live-capture-20261111/差异总表.md:93-94`、`_tmp/blocker-C-capture.md:36-91`） |
| **C→S class1**（客户端上行命令） | **66 种** | 模拟服 `logs/game.log` 里真实 5.382 客户端实际发过的 opcode 全集（20.8MB 日志统计；含 32 种服务端已处理、34 种记成 `UNKNOWN_OP` 后忽略） |
| 官方 cmd 枚举 | 607 条 | `opcodes.md` cmd 列；5.382 客户端实际用到的远少于此 |

要点：

1. **同号复用**：class1 的 S→C 应答与 C→S 请求用同一个编号（如 C→S `cmd4=SELECT_CHARACTER`，S→C `op4` 就是选角应答；`cmd46=GET_ITEM` 的应答也是 `op46`）。所以"哪些 cmd 必须回"可以从 C2S 实测集反推。
2. **同号仍可能漂移**：高号段（如 `op235/236/388`）的官方 cmd 名与客户端实际行为对不上（日志里 `op236` 出现 4742 次却叫 `POWER_WAR_PROCESS_INFO`），**高号 cmd 名同样不可信**，以实测为准。
3. 对模拟服的硬要求：**C2S 收到不会的命令不能崩、不能断线**（当前实现对 34 种未知 op 记日志后丢弃，`_tmp/blocker-C-capture.md:150`）。其中 `op153` 是最高频上行（39800 次），`op421/423` 是反外挂保活（见 §4.6），`op422` 是杀怪上报（必须当"击杀事件"处理，见 §4.6）。
4. **class1 的 S→C 应答同样有"必须实现"子集**（不在 383 里，但功能闭环缺了会卡 UI）：选角 `op4/op1/op2/op5/op6/op7/op8`、物品 `op19/op24/op46/op47/op50`、商店 `op21/op67`、任务 `op33/op34/op35/op40`、副本 `op16/op48/op49`、邮件 `op98/op99/op144` 等；当前模拟服已发送 38 种 class1（`mock server S2C cls1 send union`），可视为"已覆盖清单"。

### 2.2 原始名单（机器生成）

- S2C cls1 observed (44): 1 2 3 4 5 6 7 8 19 21 24 32 33 34 35 36 40 42 46 47 67 68 72 73 74 75 82 98 99 130 144 181 192 198 199 207 220 269 273 279 317 318 327 388
- C2S cls1 observed in mock server game.log (66): 1 2 3 4 5 6 7 8 15 16 18 19 20 21 24 30 32 36 37 38 40 41 43 45 46 47 48 66 67 72 73 74 75 82 98 99 105 130 132 133 142 144 153 181 207 210 220 221 235 236 269 273 292 296 297 307 317 318 321 327 378 394 420 421 422 423
- C2S logged UNKNOWN_OP (34): 1 6 8 41 43 47 67 82 105 130 132 133 142 144 207 210 220 221 235 236 269 273 292 296 307 317 318 321 327 378 394 420 421 423
- mock server S2C cls0 send union (44): 1 2 3 5 13 14 19 21 23 24 26 27 28 29 30 31 33 34 35 36 37 38 39 40 41 53 97 99 120 127 136 185 187 188 191 197 208 209 219 270 282 287 291 292
- mock server S2C cls1 send union (38): 0 1 2 3 4 5 6 7 8 16 19 21 24 33 34 35 36 40 42 45 46 47 48 49 50 67 72 73 74 75 98 99 118 130 144 220 235 388

## 3. 按系统归类（383 条全部分配）

> 归类方法：先按官方枚举名的语义关键词分桶，再用"真实抓包行为/解码报告"校正；**归类本身是推断**（没有逐条反汇编每个 handler），但每一个桶都有名称或行为作依据。383 条全部分完（"未归类"=0），因为 1.3 的 262 条"仅名"也能从名字看出所属系统。代码说明：

| code | 系统 | 条数 | 代表 opcode / 依据 |
|---|---|---|---|
| `LOGIN` | 登录/选角/会话 | **18** | 0 CHECK_CONNECTION、1 CHANNELINFO、2 USERINFO、3 USER_STATE、4 STAMINA、26 UDP_HOST、27 START_GAME、136（登录批实测，`_tmp/blocker-C-capture.md:40-91`） |
| `CHAR` | 角色与外观/宠物成长 | **28** | 22/36/37（位置/疲劳/经验，实测）、94/101–107/114/119（宠物）、122/263/291/292/348/356/378（角色属性） |
| `TOWN` | 城镇/区域/NPC/村庄事件 | **26** | 23 USER_AREA、24 AREA_USERS、25 FISHING、138 TELEPORT、194/195 NPC、202 VILLAGE_OBJECT_LIST、238–250 村庄怪物/受袭 |
| `DG` | 副本/房间/战斗/PvP/公会战 | **127** | 28/29/30/31/33/34/35/38/39/40（实测）、41–51 PvP、87–96 战场、128–137 突击、142–146 死亡塔、159–164 力量战、207–216 血战、278–282 PvP 路由、320–344 迷宫/公会战 |
| `ITEM` | 物品/背包/商店/仓库/邮件/交易/强化/装扮/宠物 | **79** | 13/14/97/99（实测）、15–18 交易、66–68 CERA、76 税金、78–85 私商店、156–158 附魔、169/183 拍卖、219/287/339/349（物品链） |
| `QUEST` | 任务/技能 | **8** | 19 SKILLINFO、20 CHANGE_BONUSSP、21 ACCEPTABLE_QUEST_LIST（均实测）、288 QUEST_TRIGGER_LIST、310 QUEST_DATA、355 CLEAR_QUEST_LIST |
| `SOCIAL` | 社交（好友/公会/队伍/聊天/群组） | **58** | 9 PARTY_INFO、52 FRIEND_INFO、54–56 好友、58–77 公会主体、127 GUILD_MEMBER_INFO（实测）、361–367 群组聊天、370–372 超链消息 |
| `UI` | UI/设置/表现 | **4** | 173 GAME_OPTION、181 GLOBAL_EFFECT_INFO、244 TAKE_SCREEN_SHOT、300 TIME_SYNC |
| `GM` | GM/安全/反外挂/公告/活动/服务器事件 | **35** | 65 跨频道消息、86 SERVER_BROADCAST、111 CODE_CHECKSUM、121 TIME_CHECK、123 强制断线、125/126 人证/GM、152 安全卡、187 SERVER_EVENT_PHASE（实测）、193 HACKSHIELD、257 ARS_ALERT 等 |

归类的三个不确定点（都已在 §7 记）：

- `DG` 最大（127）是因为 5.382 把 PvP、战场、死亡塔、力量战、血战、迷宫、公会战、突击全部塞进 noti 号段；这些在"现有功能"里一个都没用到 → 基本都落 B。
- 少数 `op` 的归属本身有歧义（如 120 名 PVP_REVIVE 却出现在登录批、187 是服务器事件却随登录发），已按"实际出现场景"优先归类，并在附录标出。
- 同类跨桶：宠物成长（100–107/114/119）归 `CHAR`，宠物容器/道具（105 等）也有 `ITEM` 属性——只选一个桶，不影响分档。

### 3.1 分桶原始数据（机器生成；opcode 列表按桶完整给出）

| code | count | opcodes |
|---|---|---|
| LOGIN | 18 | 0,1,2,3,4,5,6,7,8,11,26,27,120,124,136,154,199,340 |
| CHAR | 28 | 22,36,37,94,100,101,102,103,104,105,106,107,114,119,122,228,229,263,290,291,292,296,307,313,348,356,378,379 |
| TOWN | 26 | 23,24,25,138,184,194,195,202,232,238,239,240,241,242,243,246,247,248,249,250,276,277,293,295,297,309 |
| DG | 127 | 28,29,30,31,32,33,34,35,38,39,40,41,42,43,44,45,46,47,48,49,50,57,87,88,89,90,91,92,93,95,96,109,110,112,113,115,116,117,128,129,130,131,132,133,134,135,137,142,143,144,145,146,155,159,160,161,162,163,170,175,182,188,200,201,207,208,209,210,211,212,213,214,215,216,220,221,223,224,226,227,231,235,245,253,254,260,264,265,266,267,273,278,279,280,281,282,294,311,314,315,316,320,321,322,323,324,325,326,327,328,329,330,331,332,333,334,335,336,337,338,342,343,344,346,352,373,377 |
| ITEM | 79 | 13,14,15,16,17,18,51,53,66,67,68,76,78,79,80,81,82,83,84,85,97,98,99,156,157,158,169,171,172,174,177,178,179,180,183,186,189,190,191,196,198,203,204,206,217,219,225,251,252,256,258,259,261,262,274,284,285,287,289,298,301,312,339,341,347,349,350,351,353,354,357,358,359,360,368,369,374,375,376 |
| QUEST | 8 | 19,20,21,168,205,288,310,355 |
| SOCIAL | 58 | 9,10,12,52,54,55,56,58,59,60,61,62,63,64,65,70,71,72,73,74,75,77,118,127,140,141,147,148,149,150,151,153,185,197,218,230,237,268,269,270,271,286,304,305,308,317,361,362,363,364,365,366,367,370,371,372,381,382 |
| UI | 4 | 173,181,244,300 |
| GM | 35 | 69,86,108,111,121,123,125,126,139,152,164,165,166,167,176,187,192,193,222,233,234,236,255,257,272,275,283,299,302,303,306,318,319,345,380 |
| TOTAL | 383 | |

A-tier cat breakdown: LOGIN=8 ; CHAR=2 ; TOWN=2 ; DG=8 ; ITEM=5 ; QUEST=2 ; SOCIAL=0 ; UI=0 ; GM=0

## 4. 真实客户端的关键行为（带证据）

> 约定：`c0` = class 0 noti，`c1` = class 1 cmd。**同一个数字在 c0/c1 是两个不同的包**（例：`op37 c0 = EXP`，`op37 c1 = SET_USER_POSITION`；`op4 c0 = STAMINA`，`op4 c1 = SELECT_CHARACTER 的应答`）。项目历史上很多"opXX"歧义都来自没分 class。

### 4.1 登录批次顺序（真实服，`bicap4` 第 1 次会话）

```
连接/选角前：
  op1  c0 86B   CHANNELINFO（明文含 Channel 10 + 175.178.251.200）
  op1  c1 71B   登录应答
  op53 c0 24B   Cera/货币
  op2  c0 132B  subtype2 角色列表
  op187 c0 841B（826B body）
  op2  c1 27B / op5 c1 16B
  op2  c0 177B  subtype2 角色列表再同步
[客户端 C2S 选角请求] → 进世界批：
  op4  c1 110B  选角应答（新角色 95B body；老角色 173B，见 bicap4 L346）
  op13 c0 ×4   主背包(type0) / 装扮(type1) / 仓库(type2,cap=8) / 宠物(type7)
  op2  c0 ×N   subtype0 每个场上用户一包（自己+同屏他人，同格式）
  op2  c0      subtype1 队伍/自己完整信息
  op19 c0 70B  技能表
  op219/120/197×2/287×3/5/292/187/185/188/388(c1)/21/270/41/191/208/209/136/97/53
  op136 c0 15B（0B body）进世界完成
之后（客户端 cmd/定时器驱动，不是登录推送）：
  op3 c0 4B（用户状态）；op26/27/28/29/282/40/30 副本/教学批；
  首条 op24 在 op136 之后 ~7.2s（bicap4 L46→L58）；op37(EXP) 首次在进世界 ~53s
```

证据：`_tmp/blocker-C-capture.md:36-91`（逐行给 bicap4 行号/class/body 长）、`05-分析成果/live-capture-20261111/对照结论.md:8-20`、`05-分析成果/live-capture-20261111/完整对比.md:9-55`、`05-分析成果/live-capture-20261111/今日交接-20261111晚.md:313`。

**注意三点**（都是踩过的坑）：
1. `op4` 是 **c1 选角应答**（`bicap4` 第16行），不是 c0 STAMINA；c0 `op4` 在 838 帧真实抓包里 **0 次**。
2. 真实服登录批**没有 op23/op24/op3**；我们曾把它们塞进批里，又回放了一条 uid=6 的 ref-op24，导致城镇用户表整表被替换、自角色被顶掉（已用 `TUT_AREA=0` 修复）——`_tmp/blocker-C-capture.md:4-10,123-141`、`05-分析成果/noti2分发与自角色_实证_20261114.md:229-272`。
3. 我们现在的登录批序与真服差异只剩"多发 0x0b/op14/op36、少发 op197/op287 的第二/三包、少发同区他人 op2 实体"——`_tmp/blocker-C-capture.md:106-119`。

### 4.2 `noti2`（op2 c0）三个 subtype 的用途

| subtype | 帧数（真实抓包） | 语义 | 布局要点 |
|---|---|---|---|
| **0** | 209 | **单个用户实体**；自己和视野内他人**同一格式**（客户端用 `uid == 自己actorId` 区分自己，`0x461EB2`） | `u8 0 | u16 count=1 | u16 uid | u32 nameLen | name | 6×u8(job/grow/lv/pvp/pvpRes/state) | u8 equipCount | N×14B 装备行 | 77B 尾(含公会名变长)`；bodyLen=93+nameLen+14N+guildLen |
| **1** | 51 | **队伍/自己完整信息（属性块）** | `u8 1 | u16 count=1 | u16 uid | u32 exp | u32 statLen(87) | 87B 属性 | …`；真服也存在"只发 1 字节 `01`"的空 subtype1 |
| **2** | 30 | **选角角色列表** | `u8 2 | u16 count | count×(u16 uid + u32 nameLen + name + 6×u8 + u8 equipCount + 装备行 + 23B 尾)` |

证据：`_tmp/op2-decode.md:11-31,61-68,74-93`（209 帧自洽）。**纠正**：subtype0 不是"只有自己"，subtype1 才是队伍完整信息（早期文档说反了）。

### 4.3 `op13`（ITEM_LIST）四种 listType

真实服 102 帧 op13 只出现 **4 种**，每个登录批固定按 `0x00 → 0x01 → 0x02 → 0x07` 各发一次：

| listType | 头 | 行宽/条数 | 语义 |
|---|---|---|---|
| `0x00` | `u8 0 + u16 count`（3B，**无 capacity**） | 26B/行；样本 count=6/8/10/20 | 主背包 |
| `0x01` | `u8 1 + u16 count`（3B） | **真实服 60B/行**（=30+extra_len 30）；样本 count=0/2/3/8 | 装扮容器（"拥有"列表，不是穿戴态） |
| `0x02` | `u8 2 + u16 capacity + u16 count`（5B） | capacity 恒 **8**，样本 count=0 | 账号金库/仓库 |
| `0x07` | `u8 7 + u16 count`（3B） | 样本 count=0 | 宠物 |

证据：`_tmp/op13-decode.md:12-28,155-202`（102 帧逐帧清单 + 类型自洽）、`_tmp/type1-rows.md:14-50`（type=1 60B 行逐字段）。

### 4.4 穿戴/装扮走哪条通道（外观）

**真实服的"穿戴态"只在 `noti2 subtype0` 的装备段里**：

```
u8 equipCount | N × 14B：u8 slot | u32 itemId | u8 flags | u32 clearAvatarItemId | u32 enchantId
slot 0–8 = 8 个装扮部位 + 1 个皮肤；9 = 武器；10 = 称号；11+ 真实抓包 0 行
```
- 真实服 209 帧 subtype0 的 slot 只出现 **0..10**；0–8 的部位是**固定顺序**：`0帽 1发 2脸 3衣 4裤 5鞋 6胸 7腰 8肤`，与 `.equ` 的 `[equipment type]` 一一对应（`_tmp/op2-decode.md:108-142`、`05-分析成果/20261115-装扮模型与协议对齐/avatar-slots.md:12-17,84-115`）。
- `op13 listType=1` 是**装扮容器的"拥有"列表**（60B 行），不是"身上穿了什么"；op13 type=1 行的 `slot` 只是容器格子号，**没有部位含义**（`_tmp/type1-rows.md:334-345`）。
- 实测负结果：只改 `0x0B/type4/type1` 三个容器都不改模型（`05-分析成果/装备栏格子_实证定案_20261114.md:127-147`）；而 `noti2` 装备段裁到 slot≤10 后武器/模型正确显示（`05-分析成果/noti2分发与自角色_实证_20261114.md:399-419`）。
- **应用时机是客户端状态机**：登录/重选时发来的装备段，"只在实体首次创建那一刻套用"；重选后回退是客户端行为，不是字节格式问题（同文档 §13.2、`_tmp/reselect-revert.md`）。这条仍**未解**。
- 9 格装备面板是客户端本地 UI 缓存：`noti2 subtype0` 把三份 8B×23 装备表都填对了，但面板格子只在客户端"自己穿/脱"时刷新，服务端发包不碰（`装备栏格子_实证定案_20261114.md:8,45-63`）。

### 4.5 `0x0B` 与 `listType=4` 不存在（真实服）

- 真实服 **102 帧 op13 里 `listType=0x0B` 出现 0 次、`listType=4` 出现 0 次**；固定四连发就是 0/1/2/7（`_tmp/op13-decode.md:10-16,30-41,220-251`）。
- `0x0B` 是我们自造的 workaround：客户端 `GetContainer` 把它映射到**账号金库页**（`装备栏格子_实证定案_20261114.md:69`），发了会把装备/金币镜像进金库；当前配置已关（`07-当前配置/模拟服-启动配置与状态.md:11-17`）。
- `listType=4` 是"角色自己的装扮数组"，真实服登录批也不发；我们代码里的路径是死分支（`_tmp/op13-decode.md:206-216`、`_tmp/blocker-B-data.md:197-220`）。
- 另：`op14 listType=3` 实测**两次都把 5.382 客户端打崩**，`GetContainer` 只接受 `0/1/2/4/7/0xB/0xF`，传 3 返回 0 后解引用崩（`装备栏格子_实证定案_20261114.md:96-121`）。

### 4.6 `op422` 明文信封 + `op421/423` 反外挂族（class1，C→S）

- `op422` 有 **383 条真实样本**（`02-模拟服务端/runs/game/*-op422-seq*.bin`）。结论：**17 字节明文头 + 逐包混淆载荷**。
  - 头：`[0:4] u32 n=body_len-4 | [4] 0x00 | [5:7] u16 n | [7:9] u16 0x0010（魔数） | [9:13] u32 逐包随机（199 种取值，H≈7.4） | [13:16] 00 00 00 | [16] u8 1..19 均匀分布`。
  - 载荷：每个字节位置熵 ~7.4（=随机基线），无 ECB 重复、无 zlib、无明文 seq → **不是 14 图密码器**（14 个都是块密码，而 op422 body 长度同时出现 63 与 64，相邻差 1，结构上不可能）。
  - 语义：42x 属 **GM/反外挂族**：`op421` 明文里带 `[ANT] 1, 1001, …`；**每杀一只怪恰好来一次 op422**（r6 日志 4 次击杀=4 包，9 分钟无击杀=0 包）→ 击杀上报被反作弊信封包住。
  - 对模拟服：**无法解 payload，但必须把"op422 到达"当作击杀事件处理**（当前实现按最后 op37 坐标/存活怪启发式匹配，`_tmp/op422-判决报告.md` §五）。
  - 证据：`03-解析文档/op422-判决报告.md:9-27,37-61,99-103`、`03-解析文档/protocol.md:125-129`。
- `op421/423`：客户端上行保活/上报（每 20–30s 一对），真实服抓包 0 次下行；**服务端不需回应，只需收下不崩**（`_tmp/blocker-C-capture.md:153-161`）。
- 顺带：这 3 个 op 都 **≥383**，不进 class0 分发表，由独立模块处理——与 §1.1 上界一致。

### 4.7 `op37` 只在有位移时发

- C→S `class1 op37 = SET_USER_POSITION`。实测：真实客户端**只在坐标变化时才发**（约 250ms 节流，移动时 12 条/分钟）；角色卡住时**一条都不多发**（`05-分析成果/noti2分发与自角色_实证_20261114.md:268-272`）。
- 判据要写成"**op37 的坐标是否变化**"，而不是"有没有 op37"（此前误判过一次）。
- 别和 S→C `c0 op37 = EXP` 混淆：真实服登录批里**没有 EXP**，首条 op37(EXP) 在进世界 ~53s 后，之后约每 5s 一条（`对照结论.md:19-20`）。我们早期进世界 2.5s 就发 EXP，导致重选崩溃（`对照结论.md:35-43`）。

### 4.8 `op24/23/3` 的时序与语义（城镇可见性关键）

- `op24 c0 = AREA_USERS`：`u8 town | u8 area | u16 count | count×(u16 uid,u16 x,u16 y,u8 dir,u8 state)`；真实服 58 条样本 count 恒 1–2，**state 字节恒 `0x03`**；**登录批里没有 op24**，首条在 `op136` 后 ~7.2s（bicap4）/28.5s（livecap_realsrv），随移动 5–10s 一条（`_tmp/blocker-C-capture.md:123-141`）。
- 它是 **(town,area) 当前用户表快照**：同一条包会**整表替换**该区域用户表；回放一条"别人 uid"的 op24 会把表里的自己顶掉 → 自角色不绘制/不吃移动。这是本项目"城镇没有自己"的根因，`TUT_AREA=0` 去掉回放后恢复（`noti2分发…md:229-272`）。
- `op23 c0 = USER_AREA`、`op3 c0 = USER_STATE`（4B：`01 <u16 uid> <u8 state>`，真实服服务端→客户端）。登录批不含，城镇内随状态/移动发；我们曾在登录批提前塞 + 补 op3，均**不足以**让自角色出现（负结果，`noti2分发…md:174-225`）。

### 4.9 其它已定案的客户端行为

- **noti0 心跳**：`CHECK_CONNECTION`，客户端回 `cmd0`（`opcodes.md:669-677`）。
- **noti1 必须是 G7 编码**（`client-dispatch.md:29-37`）；445/450 字节首包、g7 变换见 `03-解析文档/protocol.md:160-168`。
- **客户端自带完整性校验**：noti1 handler 尾部校验 `0x1326722`，不符弹框退出（`client-dispatch.md:325-336`）——改混淆表会导致客户端自杀，这是只读分析红线的来源。
- **客户端诊断句** `Different from server's cmd and noti packet count` **不是协议判据**，只是内部列表为空的提示，可点确认继续（`client-dispatch.md:310-322`）。

## 5. "必须覆盖"判定：A / B / C 三档

### 5.1 判定规则（可审计）

- **A = 跑通现有功能闭环所必需**：判定依据三选一（至少一条）：① 有实测/负结果/修复记录证明缺了会卡死或功能不可用（登录、选角、进城、进图、战斗结算、拾取、商店、任务、技能、邮件）；② 当前模拟服每条核心路径都在发、且是真实服同批次同位置出现的包；③ 官方 25 项门控黑名单里的"世界态文档"中属于玩法闭环的那部分。
- **C = 客户端自用/无需服务端**：硬判据 = 运行时 handler 表 **77 个 `ret` 桩**（客户端注册了槽位但没有实现，收到直接 return；由 `tables_live.json` stub 标志 + `client-dispatch.md:125-134` 交叉确认）。这 77 条**发了也没人处理**，服务端不必实现/发送。
- **B = 其余全部**（279 条）：社交/公会/拍卖/PvP/战场/死亡塔/血战/活动/高阶系统 + 低频/未验证必要性 + 无法归类的条目。规则：**"无法归类"和"无法证伪必要性"都进 B，不硬塞 A**。
- A 与 C 不重叠（A 的 27 条没有一条是桩）；B+C+A = 383。

### 5.2 A 档 = 27 条（按功能）

| 功能 | class0 opcode（A） | 证据 |
|---|---|---|
| 登录/选角/进世界 | `1`(CHANNELINFO)、`2`(USERINFO)、`3`(USER_STATE)、`5`(DUNGEON_PERMISSION)、`120`(登录批 17B)、`136`(进世界完成空体) | bicap4 L2–L48（`_tmp/blocker-C-capture.md:40-91`）；`op136` 空体是 5.382 特征（`差异总表.md:62`） |
| 城镇 | `23`、`24` | op23/24 布局与 state=0x03、整表替换语义（§4.8） |
| 副本/房间/战斗 | `26`(UDP_HOST)、`27`(START_GAME)、`28`(DUNGEON_INFO)、`29`(START_MAP)、`30`(FINISH_LOADING)、`31`(ENABLE_CLEAR)、`35`(CLEAR_REWARD)、`36`(FATIGUE)、`37`(EXP)、`38`(DIE_MONSTER)、`39`(GET_ITEM)、`40`(DROP_ITEM) | 真实服教程/副本批 L51–L57、`完整对比.md:16-31,66-70`；op19/29/37/38/40 均有修复记录 |
| 拾取 | `39`、`40` | `完整对比.md:31,79-80`；mock `game.py` noti39/40 与 selftest |
| 物品/背包/商店/仓库/邮件 | `13`(ITEM_LIST)、`14`(UPDATE_ITEM_LIST)、`53`(CERA)、`97`(MAIL_LIST)、`99`(MAIL_ALARM) | `完整对比.md:16,36,47`；op13 类型实测§4.3；`差异总表.md:54` op14=面板刷新 |
| 任务 | `21`(ACCEPTABLE_QUEST_LIST) | `完整对比.md:18`；mock `_quest_send_acceptable` |
| 技能 | `19`(SKILLINFO) | `完整对比.md:17,66`；op19 51→70B 布局追踪已解决 |

- A 的 27 条中 **25 条在真实服抓包里出现过**（44 条 observed 的子集；例外是 `36 FATIGUE`、`40 DROP_ITEM`，见下一条）；其中 **14 条在官方门控黑名单内**（2/3/13/14/19/21/27/28/29/31/35/37/38/40）→ 必须配 FORCE_GATE 才能被 5.382 客户端接收（§1.5）。
- 例外说明：`36`(FATIGUE) 与 `40`(DROP_ITEM) 在现有真实抓包里**没有 c0 样本**（没抓到疲劳值/掉落物生成场景；只抓到 `39` 拾取）。`40` 保留在 A 是因为现有模拟服掉落链在发它、且"拾取+掉落"是同一功能；`36` 保留在 A 是因为副本准入/疲劳是现有流程的一部分（真实服教程批未出现，属"按功能需要纳入"）。两条都属**口径敏感项**（§7-8）。
- **A 不含 `op4`(STAMINA)、`op34`(PLAY_RESULT)、`op33`(FAIL_CLEAR)**：真实抓包里 `op4/c0` 0 次；`op33/34` 只在 c1 出现/仅回放使用，必要性未证 → B（§7-8）。
- **class1 伴生 A（不在 383 分母，但同样必须实现）**：选角 `c1 op4`、`op1/2/5/6/7/8`；物品 `op19/24/46/47/50`；商店 `op21/67`；任务 `op33/34/35/40`；副本 `op16/48/49`；邮件 `op98/99/144`；另有反外挂 ack `op118` 与 42x 处理（§2、§4.6）。当前 mock 已发 38 种 class1（上表 `mock1`），可当基线。

### 5.3 B 档 = 279 条（可选/低频/未验证）

B 的构成（数字见 §3 的分桶 + 附录"档"列）：

| 子类 | 条数（约） | 代表 | 为什么不进 A |
|---|---|---|---|
| 社交/公会/队伍/聊天/群组 | 58 | 9/52/54–77/127/185/361–367 | 现有闭环不用；127 虽在登录批出现 1 次，但无功能证据 |
| PvP/战场/死亡塔/力量战/血战/迷宫/公会战/突击 | ~110 | 41–51、87–96、128–137、142–146、159–164、207–216、278–282、320–344 | 5.382 的玩法堆，现有台账未覆盖；名称/用途大多未验证 |
| 活动/服务器事件/公告/GM/安全 | ~35 | 69/86/108/121/123/125/126/139/152/187/193/257 | 无玩法闭环；187 随登录发但用途未证 |
| 未验证必要性的登录批附带 | ~16 | 34/41/185/187/188/191/197/208/209/219/257/270/282/287/291/292 | 真实服登录批发过，但去掉不影响闭环（仅回放用）；op208/209/287/292 用途未定 |
| 其余中低号系统 | ~60 | 20/122/156–158/169/183/194/195/202/225/251/252/276/277/288/298/310/313/339/341/347/349–360/368–382 | 社交/收藏/生活技能/私商店/奖励等，非闭环 |

> B 的判定含义：**不是"永远不做"**，而是"不在现有功能闭环的必要集里，优先级低/未验证"。将来做社交、公会、PvP、拍卖时按 §3 的桶整体补。

### 5.4 C 档 = 77 条（客户端无实现，无需服务端）

77 个 `ret` 桩（附录"桩=S"列，§1.2 的 `STUB_LIST`）。含：`25 FISHING`、`62/63 GUILD_CHAT/CHAR_NAMES`、`67 CARD_SELECT`、**`108–119` 连续 12 个**（EVENT_INFO/GUILD_WAR/CODE_CHECKSUM/PVP_TURN/CREATURE_MESSAGE/BOSS_DIE_CHECK/SEAL_DOOR/MEGAPHONE…）、`123 强制断线`、`129/133/135`、`166/167 AA_TIME/MANGLE_HEADER`、`171–175`、`179`、`184`、`192/198/199`、`202–205`、`207/212/218`、`230/234/235/237/238/240/241/243/245`、`253/256/264/272/274/281`、`298/299/303/306/307`、`313–315`、`325`、**`332–339` 连续 8 个（迷宫）**、`346/352/375`、`380–382`。

- 注意 `108 EVENT_INFO` 名字很"核心"，但客户端就是没装 handler——**不能按名字猜它重要**。
- C 的"无需服务端"只对**收包**成立；这些功能中有些仍可能有 C→S 命令（如 25 钓鱼、62 公会聊天），那部分属 class1 面（§2），不在本表判定内。

### 5.5 档位统计

| 档 | 条数 | 占 383 |
|---|---|---|
| **A 必须实现** | **27** | 7.0% |
| **B 可选/低频/未验证** | **279** | 72.8% |
| **C 客户端无实现** | **77** | 20.1% |

> 若把 B 里"真实服登录批出现过、当前 mock 已在回放"的 ~19 条提为 A'，A' ≈ 46 条；本报告不给这个口径，保持"必要集"严格可证。反过来，若把 A 里 `120/136` 等"随批发但未做消融"的剔除，A = 25 条；再把 `36/40`（无真实 c0 样本）剔除则 23 条——结论对口径敏感的地方已在 §7 列明。

### 5.6 原始档位数据（机器生成）

| tier | count |
|---|---|
| A | 27 |
| B | 279 |
| C | 77 |

A=1 2 3 5 13 14 19 21 23 24 26 27 28 29 30 31 35 36 37 38 39 40 53 97 99 120 136

A in gate blacklist (14): 2 3 13 14 19 21 27 28 29 31 35 37 38 40

A observed in real capture: 25 / 27

B observed in real capture (19): 9 22 34 41 127 185 187 188 191 197 208 209 219 257 270 282 287 291 292

C=25 62 63 67 108 109 110 111 112 113 114 115 116 117 118 119 123 129 133 135 166 167 171 172 173 174 175 179 184 192 198 199 202 203 204 205 207 212 218 230 234 235 237 238 240 241 243 245 253 256 264 272 274 281 298 299 303 306 307 313 314 315 325 332 333 334 335 336 337 338 339 346 352 375 380 381 382

A-tier ops not sent by current mock: none

mock S2C cls0 ops outside 383 table: none

S2C cls0 ops outside 383 table (observed real): none

> 读表：`桩=S` = 客户端 handler 仍为 `ret` 桩（→ C 档，收到即丢）；`实测=O` = 真实服抓包实际出现过；`类` 见 §3 代码；`档` 见 §5。`noti枚举名` 是 70S2A3 官方枚举名（§1.4 已列明其可靠性边界），**不等于已验证的 5.382 语义**；handler 地址来自 2026-11-14 活进程 dump。

## 6. 附录：383 条全表（机器生成）

序号 | hex | noti枚举名 | handler | 桩 | 实测 | 类 | 档
---|---|---|---|---|---|---|---
0 | 0x000 | CHECK_CONNECTION | 0x0043D6E0 | - | - | LOGIN | B
1 | 0x001 | CHANNELINFO | 0x0044B9B0 | - | O | LOGIN | A
2 | 0x002 | USERINFO | 0x00460FF0 | - | O | LOGIN | A
3 | 0x003 | USER_STATE | 0x004448B0 | - | O | LOGIN | A
4 | 0x004 | STAMINA | 0x00444A00 | - | - | LOGIN | B
5 | 0x005 | DUNGEON_PERMISSION | 0x00463CA0 | - | O | LOGIN | A
6 | 0x006 | USER_LEAVE | 0x0045A420 | - | - | LOGIN | B
7 | 0x007 | REQUEST_PEER | 0x0045A540 | - | - | LOGIN | B
8 | 0x008 | RESPONSE_PEER | 0x0045EAF0 | - | - | LOGIN | B
9 | 0x009 | PARTY_INFO | 0x0044C2E0 | - | O | SOCIAL | B
10 | 0x00A | WALKOUT | 0x0044D8A0 | - | - | SOCIAL | B
11 | 0x00B | USER_UDP_IP_PORT | 0x00444AA0 | - | - | LOGIN | B
12 | 0x00C | MESSAGE | 0x0044DC40 | - | - | SOCIAL | B
13 | 0x00D | ITEM_LIST | 0x00444D30 | - | O | ITEM | A
14 | 0x00E | UPDATE_ITEM_LIST | 0x0045F050 | - | O | ITEM | A
15 | 0x00F | CHANGE_ITEMTRADE_ITEM | 0x00442A50 | - | - | ITEM | B
16 | 0x010 | CANCEL_ITEMTRADE | 0x0044E070 | - | - | ITEM | B
17 | 0x011 | STATE_ITEMTRADE | 0x00442DB0 | - | - | ITEM | B
18 | 0x012 | FINISH_ITEMTRADE | 0x0044E490 | - | - | ITEM | B
19 | 0x013 | SKILLINFO | 0x0045F860 | - | O | QUEST | A
20 | 0x014 | CHANGE_BONUSSP | 0x0044E810 | - | - | QUEST | B
21 | 0x015 | ACCEPTABLE_QUEST_LIST | 0x004647E0 | - | O | QUEST | A
22 | 0x016 | USER_POSITION | 0x00445010 | - | O | CHAR | B
23 | 0x017 | USER_AREA | 0x004451C0 | - | O | TOWN | A
24 | 0x018 | AREA_USERS | 0x00447EB0 | - | O | TOWN | A
25 | 0x019 | FISHING | 0x0043D740 | S | - | TOWN | C
26 | 0x01A | UDP_HOST | 0x0044EA20 | - | O | LOGIN | A
27 | 0x01B | START_GAME | 0x0045A7C0 | - | O | LOGIN | A
28 | 0x01C | DUNGEON_INFO | 0x0044EBB0 | - | O | DG | A
29 | 0x01D | START_MAP | 0x0045B1E0 | - | O | DG | A
30 | 0x01E | FINISH_LOADING | 0x00449900 | - | O | DG | A
31 | 0x01F | ENABLE_CLEAR_DUNGEON | 0x0044F670 | - | O | DG | A
32 | 0x020 | DIE_STATE | 0x0045BB40 | - | - | DG | B
33 | 0x021 | FAIL_CLEAR_DUNGEON | 0x004454F0 | - | - | DG | B
34 | 0x022 | PLAY_RESULT | 0x00445610 | - | O | DG | B
35 | 0x023 | CLEAR_DUNGEON_REWARD | 0x00445790 | - | O | DG | A
36 | 0x024 | FATIGUE | 0x00448550 | - | - | CHAR | A
37 | 0x025 | EXP | 0x0044F8D0 | - | O | CHAR | A
38 | 0x026 | DIE_MONSTER | 0x004503A0 | - | O | DG | A
39 | 0x027 | GET_ITEM | 0x00463EA0 | - | O | DG | A
40 | 0x028 | DROP_ITEM | 0x00464A30 | - | - | DG | A
41 | 0x029 | PVP_ROOM_INFO | 0x004510F0 | - | O | DG | B
42 | 0x02A | PVP_ROOM_STATE | 0x00449D80 | - | - | DG | B
43 | 0x02B | PVP_SEAT_STATE | 0x00449FA0 | - | - | DG | B
44 | 0x02C | PVP_READY_STATE | 0x0043D750 | - | - | DG | B
45 | 0x02D | START_PVP | 0x00448890 | - | - | DG | B
46 | 0x02E | DIE_PVP_CHARACTER | 0x0044A2C0 | - | - | DG | B
47 | 0x02F | END_PVP | 0x00445F20 | - | - | DG | B
48 | 0x030 | PVP_RECORD | 0x00446560 | - | - | DG | B
49 | 0x031 | REQ_PVP_RANK | 0x004467E0 | - | - | DG | B
50 | 0x032 | KEY_COUNT | 0x0043D7B0 | - | - | DG | B
51 | 0x033 | MONEY_FULL | 0x00451440 | - | - | ITEM | B
52 | 0x034 | FRIEND_INFO | 0x0043D810 | - | - | SOCIAL | B
53 | 0x035 | CERA | 0x00446CE0 | - | O | ITEM | A
54 | 0x036 | BUDDY_IN | 0x0043D830 | - | - | SOCIAL | B
55 | 0x037 | BUDDY_OUT | 0x0043D8B0 | - | - | SOCIAL | B
56 | 0x038 | BUDDY_CONN_LIST | 0x0043D930 | - | - | SOCIAL | B
57 | 0x039 | PVPEXP_OF_WEEK | 0x0043DA80 | - | - | DG | B
58 | 0x03A | GUILD_ENTER | 0x00451630 | - | - | SOCIAL | B
59 | 0x03B | GUILD_SECEDE | 0x004517E0 | - | - | SOCIAL | B
60 | 0x03C | GUILD_MARK_CHANGE | 0x0043DAD0 | - | - | SOCIAL | B
61 | 0x03D | GUILD_DISMISS | 0x00451910 | - | - | SOCIAL | B
62 | 0x03E | GUILD_CHAT_MSG | 0x0043DB00 | S | - | SOCIAL | C
63 | 0x03F | GUILD_CHAR_NAMES | 0x0043DB10 | S | - | SOCIAL | C
64 | 0x040 | GUILD_MEMBER_LOGIN_OUT | 0x00451A50 | - | - | SOCIAL | B
65 | 0x041 | MESSAGE_OTHER_CHANNEL | 0x00451BF0 | - | - | SOCIAL | B
66 | 0x042 | CERA_SPECIALITEM | 0x00451F50 | - | - | ITEM | B
67 | 0x043 | CARD_SELECT_COMPLETE_STATE | 0x0043DB20 | S | - | ITEM | C
68 | 0x044 | CERA_GROUP_HISTORY | 0x00452280 | - | - | ITEM | B
69 | 0x045 | SERVEREVENT | 0x0043DB30 | - | - | GM | B
70 | 0x046 | GUILD_INFO | 0x00452370 | - | - | SOCIAL | B
71 | 0x047 | GUILD_CREATE | 0x004529C0 | - | - | SOCIAL | B
72 | 0x048 | MEMBER_MEMBER_LOGIN_OUT | 0x0043DBC0 | - | - | SOCIAL | B
73 | 0x049 | REQUEST_MEMBER_ENTER_TO_RESPONSER | 0x0043DC80 | - | - | SOCIAL | B
74 | 0x04A | MEMBER_ENTER_OK | 0x00452B20 | - | - | SOCIAL | B
75 | 0x04B | DELETE_MEMBER_ID | 0x0043DCF0 | - | - | SOCIAL | B
76 | 0x04C | PAY_TAX_TO_UPPER | 0x00452C30 | - | - | ITEM | B
77 | 0x04D | MEMBER_SECEDE | 0x00452F80 | - | - | SOCIAL | B
78 | 0x04E | CREATE_PRIVATE_STORE | 0x0043DD00 | - | - | ITEM | B
79 | 0x04F | REMOVE_PRIVATE_STORE | 0x0043DE30 | - | - | ITEM | B
80 | 0x050 | FROCE_REMOVE_PRIVATE_STORE | 0x0043DED0 | - | - | ITEM | B
81 | 0x051 | COMPLETE_DISPLAY | 0x0043DEE0 | - | - | ITEM | B
82 | 0x052 | BUY_PRIVATE_STORE_ITEM | 0x00442E20 | - | - | ITEM | B
83 | 0x053 | PRIVATE_STORE_ITEM | 0x0043DFB0 | - | - | ITEM | B
84 | 0x054 | PRIVATE_STORE_LIST | 0x0044A6F0 | - | - | ITEM | B
85 | 0x055 | PRIVATE_STORE_INFO | 0x0043DFF0 | - | - | ITEM | B
86 | 0x056 | SERVER_BROADCAST | 0x00453050 | - | - | GM | B
87 | 0x057 | WARROOM_INFO | 0x00442F30 | - | - | DG | B
88 | 0x058 | WARROOM_STATE | 0x0043E240 | - | - | DG | B
89 | 0x059 | WARROOM_SEAT_STATE | 0x004432D0 | - | - | DG | B
90 | 0x05A | START_WARROOM | 0x0043E370 | - | - | DG | B
91 | 0x05B | WARROOM_MONSTER_SPAWN | 0x0043E390 | - | - | DG | B
92 | 0x05C | CLEAR_WARAREA_REWARD | 0x0043E570 | - | - | DG | B
93 | 0x05D | WARROOM_GET_ITEM | 0x00453960 | - | - | DG | B
94 | 0x05E | ADD_KP | 0x0043E6D0 | - | - | CHAR | B
95 | 0x05F | WARROOM_DIE_STATE | 0x00453D40 | - | - | DG | B
96 | 0x060 | CLEAR_WARAREA_FP | 0x0043E7C0 | - | - | DG | B
97 | 0x061 | MAILBOX_MAIL_LIST | 0x0043E8E0 | - | O | ITEM | A
98 | 0x062 | MAILBOX_REMOVE_MAIL | 0x0043ED20 | - | - | ITEM | B
99 | 0x063 | MAILBOX_ALARM | 0x004544D0 | - | O | ITEM | A
100 | 0x064 | DIED_CREATURE | 0x00448C40 | - | - | CHAR | B
101 | 0x065 | RENAME_CREATURE | 0x00443450 | - | - | CHAR | B
102 | 0x066 | GAIN_EXP_CREATURE | 0x00446EE0 | - | - | CHAR | B
103 | 0x067 | CREATURE_STATE | 0x0043EDC0 | - | - | CHAR | B
104 | 0x068 | RESPONSE_CREATURE | 0x00447040 | - | - | CHAR | B
105 | 0x069 | CREATURE_ITEM_LIST | 0x0043EE50 | - | - | CHAR | B
106 | 0x06A | EVOLUTE_CREATURE | 0x004470D0 | - | - | CHAR | B
107 | 0x06B | REVIVAL_CREATURE | 0x0043EF90 | - | - | CHAR | B
108 | 0x06C | EVENT_INFO | 0x0043C3F0 | S | - | GM | C
109 | 0x06D | GUILD_WAR_END | 0x0043C400 | S | - | DG | C
110 | 0x06E | GUILD_WAR_RESULT | 0x0043C410 | S | - | DG | C
111 | 0x06F | CODE_CHECKSUM_RANGE | 0x0043C420 | S | - | GM | C
112 | 0x070 | PVP_TURN_PLAYER | 0x0043C430 | S | - | DG | C
113 | 0x071 | PVP_REQUEST_FIGHT | 0x0043C440 | S | - | DG | C
114 | 0x072 | CREATURE_MESSAGE | 0x0043C450 | S | - | CHAR | C
115 | 0x073 | BOSS_DIE_CHECK | 0x0043C460 | S | - | DG | C
116 | 0x074 | SEAL_DOOR_ITEMS | 0x0043C470 | S | - | DG | C
117 | 0x075 | GUILD_WAR_START | 0x0043C480 | S | - | DG | C
118 | 0x076 | MEGAPHONE_MSG | 0x0043C490 | S | - | SOCIAL | C
119 | 0x077 | CREATURE_SCRIPT_MESSAGE | 0x0043C4A0 | S | - | CHAR | C
120 | 0x078 | PVP_REVIVE | 0x0045FF40 | - | O | LOGIN | A
121 | 0x079 | TIME_CHECK | 0x00443580 | - | - | GM | B
122 | 0x07A | SP_RETURN_INFO | 0x004545A0 | - | - | CHAR | B
123 | 0x07B | CHECK_FORCED_DISCONNECT | 0x0043F0C0 | S | - | GM | C
124 | 0x07C | ENTER_GAMEWORLD_COMPLETE | 0x0043F0D0 | - | - | LOGIN | B
125 | 0x07D | REQ_HUMAN_CERTIFY | 0x0043F230 | - | - | GM | B
126 | 0x07E | GM_REQUEST_MID | 0x0045A000 | - | - | GM | B
127 | 0x07F | GUILD_MEMBER_INFO | 0x004471D0 | - | O | SOCIAL | B
128 | 0x080 | MOVE_ASSAULT_PLACE | 0x0045C360 | - | - | DG | B
129 | 0x081 | COMPLETE_LOAD_ASSAULT | 0x0043F2D0 | S | - | DG | C
130 | 0x082 | START_ASSAULT | 0x00454670 | - | - | DG | B
131 | 0x083 | DIE_ASSAULT_PLAYER | 0x00454BE0 | - | - | DG | B
132 | 0x084 | END_ASSAULT | 0x004435E0 | - | - | DG | B
133 | 0x085 | REVIVAL_ASSAULT_PLAYER | 0x0043F2E0 | S | - | DG | C
134 | 0x086 | VIEW_ASSAULT_ICON | 0x00454F10 | - | - | DG | B
135 | 0x087 | LEAVE_ASSAULT_PLACE | 0x0043C5A0 | S | - | DG | C
136 | 0x088 | CHANGE_HP | 0x004646C0 | - | O | LOGIN | A
137 | 0x089 | CLOSE_ASSAULT | 0x00443990 | - | - | DG | B
138 | 0x08A | TELEPORT | 0x00455110 | - | - | TOWN | B
139 | 0x08B | GIVE_ALARM | 0x0043F2F0 | - | - | GM | B
140 | 0x08C | CHANGE_GUILD_MEMBER_GRADE | 0x00460600 | - | - | SOCIAL | B
141 | 0x08D | GUILD_MESSAGE_TO_GUILD_MEMBER | 0x0043F370 | - | - | SOCIAL | B
142 | 0x08E | DEATH_TOWER_INFO | 0x004473F0 | - | - | DG | B
143 | 0x08F | START_DEATH_TOWER_MAP | 0x0043F3C0 | - | - | DG | B
144 | 0x090 | DEATH_TOWER_STATE_RANKING | 0x0043F410 | - | - | DG | B
145 | 0x091 | DEATH_TOWER_STATE_REWARD | 0x00447500 | - | - | DG | B
146 | 0x092 | DEATH_TOWER_STATE_EPLP | 0x0043F430 | - | - | DG | B
147 | 0x093 | CALL_GUILD_INVITE_TO_INVITED | 0x0043F5F0 | - | - | SOCIAL | B
148 | 0x094 | REPLY_GUILD_INVITE_TO_CALLER | 0x0043F650 | - | - | SOCIAL | B
149 | 0x095 | GUILD_MASTER_DELEGATE | 0x0043F6C0 | - | - | SOCIAL | B
150 | 0x096 | HAS_BEEN_GUILD_MASTER | 0x0043F8A0 | - | - | SOCIAL | B
151 | 0x097 | GUILD_SECEDE_TO_USER | 0x0043F950 | - | - | SOCIAL | B
152 | 0x098 | SECURITY_CARD_AUTH_REQ | 0x00455250 | - | - | GM | B
153 | 0x099 | PARTY_MEMBER_REALTIME_INFO | 0x00455410 | - | - | SOCIAL | B
154 | 0x09A | NEW_FD | 0x00455530 | - | - | LOGIN | B
155 | 0x09B | TOTAL_POWER_WAR_POINT | 0x0045C4E0 | - | - | DG | B
156 | 0x09C | TRY_ENCHANT | 0x00456350 | - | - | ITEM | B
157 | 0x09D | PUT_ITEM_FOR_ENCHANT | 0x0043FA20 | - | - | ITEM | B
158 | 0x09E | CANCEL_ENCHANT | 0x0043FBE0 | - | - | ITEM | B
159 | 0x09F | POWER_WAR_START | 0x00443B00 | - | - | DG | B
160 | 0x0A0 | POWER_WAR_END | 0x00443BB0 | - | - | DG | B
161 | 0x0A1 | POWER_WAR_START_TIME | 0x00443C90 | - | - | DG | B
162 | 0x0A2 | POWER_WAR_END_TIME | 0x0043FFC0 | - | - | DG | B
163 | 0x0A3 | POWER_WAR_PROLONG | 0x004567E0 | - | - | DG | B
164 | 0x0A4 | SET_CHARAC_UNLIMIT_CHALLENGE | 0x00447570 | - | - | GM | B
165 | 0x0A5 | AA_STARTINFO | 0x0043FFE0 | - | - | GM | B
166 | 0x0A6 | AA_TIME | 0x004400B0 | S | - | GM | C
167 | 0x0A7 | MANGLE_HEADER | 0x0043C7A0 | S | - | GM | C
168 | 0x0A8 | HAS_NO_GO_WITH_APC_QUEST_IN_PARTY | 0x00456920 | - | - | QUEST | B
169 | 0x0A9 | AUCTION_ALARM | 0x00440110 | - | - | ITEM | B
170 | 0x0AA | DUNGEON_EVENT_STORY_PAUSE | 0x004401E0 | - | - | DG | B
171 | 0x0AB | MOUSE_REGIST_DISCARD | 0x0043C7E0 | S | - | ITEM | C
172 | 0x0AC | LOAD_COOLTIME_ITEM_INFO | 0x0043C7F0 | S | - | ITEM | C
173 | 0x0AD | GAME_OPTION | 0x0043C800 | S | - | UI | C
174 | 0x0AE | LOAD_EFFECT_ITEM_INFO | 0x0043C810 | S | - | ITEM | C
175 | 0x0AF | MATCH_STATE | 0x0043C820 | S | - | DG | C
176 | 0x0B0 | SECURE_INPUT_MSG_TRADING | 0x00440200 | - | - | GM | B
177 | 0x0B1 | SHOP_COIN_EVENT | 0x00443D00 | - | - | ITEM | B
178 | 0x0B2 | USE_RANDOMBOX_ITEM | 0x00443E30 | - | - | ITEM | B
179 | 0x0B3 | SET_DURABILITY | 0x00440270 | S | - | ITEM | C
180 | 0x0B4 | ONE_DAY_LETHE_INIT | 0x0044A860 | - | - | ITEM | B
181 | 0x0B5 | GLOBAL_EFFECT_INFO | 0x00440280 | - | - | UI | B
182 | 0x0B6 | POWER_WAR_REWARD_CHARACTER_RANKING | 0x00440310 | - | - | DG | B
183 | 0x0B7 | AUCTION_NOTIFY_AUCTION_SERVICE | 0x00440340 | - | - | ITEM | B
184 | 0x0B8 | MINIINFO_DUNGEON_TO_VILLAGE | 0x004403E0 | S | - | TOWN | C
185 | 0x0B9 | MINIINFO_GUILD_INFO | 0x004403F0 | - | O | SOCIAL | B
186 | 0x0BA | PCROOM_PLAYER_LOGIN_LOGOUT | 0x00440480 | - | - | ITEM | B
187 | 0x0BB | SERVER_EVENT_PHASE | 0x00448E30 | - | O | GM | B
188 | 0x0BC | POWER_WAR_WINNER_SIDE | 0x0044A970 | - | O | DG | B
189 | 0x0BD | CREATE_GUILD_AGIT | 0x004404E0 | - | - | ITEM | B
190 | 0x0BE | DELETE_GUILD_AGIT | 0x00440530 | - | - | ITEM | B
191 | 0x0BF | GUILD_AGIT_INFO | 0x00440570 | - | O | ITEM | B
192 | 0x0C0 | SERVER_MESSAGE_INFO | 0x004405B0 | S | - | GM | C
193 | 0x0C1 | HACKSHIELD_CLIENT_REQUEST | 0x004477A0 | - | - | GM | B
194 | 0x0C2 | NPC_FAVOR | 0x00443EE0 | - | - | TOWN | B
195 | 0x0C3 | NPC_MOOD | 0x00456B70 | - | - | TOWN | B
196 | 0x0C4 | RETURNEE_COUNT | 0x0044AA30 | - | - | ITEM | B
197 | 0x0C5 | GUILD_MEMBER_MEMO | 0x00456D80 | - | O | SOCIAL | B
198 | 0x0C6 | MILEAGE | 0x004405C0 | S | - | ITEM | C
199 | 0x0C7 | DISCONNECT_REASON | 0x004405D0 | S | - | LOGIN | C
200 | 0x0C8 | POWER_WAR_POINT_AFTER_ASSAULT | 0x004405E0 | - | - | DG | B
201 | 0x0C9 | POWER_WAR_PROCESS_INFO | 0x00440670 | - | - | DG | B
202 | 0x0CA | VILLAGE_OBJECT_LIST | 0x0043C9D0 | S | - | TOWN | C
203 | 0x0CB | REQUEST_DISJOINT_ITEM | 0x0043C9E0 | S | - | ITEM | C
204 | 0x0CC | NEXON_CASH_EVENT | 0x0043C9F0 | S | - | ITEM | C
205 | 0x0CD | EXPERT_JOB_INFO | 0x0043CA00 | S | - | QUEST | C
206 | 0x0CE | CREATE_DISJOINT_STORE | 0x004406D0 | - | - | ITEM | B
207 | 0x0CF | HELLPARTY_VALUE | 0x004407A0 | S | - | DG | C
208 | 0x0D0 | BLOOD_DUNGEON_STATE_RANKING | 0x004407B0 | - | O | DG | B
209 | 0x0D1 | BLOOD_DUNGEON_STATE_REWARD | 0x00440830 | - | O | DG | B
210 | 0x0D2 | BLOOD_MONSTER_SPAWN | 0x00456EF0 | - | - | DG | B
211 | 0x0D3 | START_BLOOD_MAP | 0x00443F80 | - | - | DG | B
212 | 0x0D4 | BLOOD_INFO | 0x00440890 | S | - | DG | C
213 | 0x0D5 | BLOOD_CRAZY_MONSTER_SPAWN | 0x004408A0 | - | - | DG | B
214 | 0x0D6 | BLOOD_ROUND_MAX_TIME | 0x004408E0 | - | - | DG | B
215 | 0x0D7 | BLOOD_ROUND_INTERVAL_TIME | 0x00440920 | - | - | DG | B
216 | 0x0D8 | POWER_UP | 0x004409B0 | - | - | DG | B
217 | 0x0D9 | CLOSE_DISJOINT_STORE | 0x00447820 | - | - | ITEM | B
218 | 0x0DA | CHANGE_GUILD_NAME_TO_GUILD_MEMBERS | 0x00440C30 | S | - | SOCIAL | C
219 | 0x0DB | USE_SHARED_EFFECT_ITEM | 0x0045D1C0 | - | O | ITEM | B
220 | 0x0DC | POWER_WAR_POWER_UP_TIME | 0x00440C40 | - | - | DG | B
221 | 0x0DD | POWER_WAR_POWER_UP_INFO | 0x00447990 | - | - | DG | B
222 | 0x0DE | PUNISH_END_TIME | 0x00440DC0 | - | - | GM | B
223 | 0x0DF | POWER_WAR_RESULT | 0x00440EA0 | - | - | DG | B
224 | 0x0E0 | POWER_WAR_STRAIGHT_VICTORIES | 0x00440FE0 | - | - | DG | B
225 | 0x0E1 | ITEM_LIMIT_EDITION_INFO | 0x0045D3F0 | - | - | ITEM | B
226 | 0x0E2 | POWER_WAR_BAN_ABUSER | 0x00456FA0 | - | - | DG | B
227 | 0x0E3 | POWER_WAR_HP | 0x004411D0 | - | - | DG | B
228 | 0x0E4 | REVIVAL_CHARAC_TIMEOUT | 0x00441240 | - | - | CHAR | B
229 | 0x0E5 | CHARAC_DAILY_CONNECTION | 0x004412F0 | - | - | CHAR | B
230 | 0x0E6 | ASK_LEAVE_PARTY | 0x0043CB90 | S | - | SOCIAL | C
231 | 0x0E7 | POWER_WAR_USER_JOIN_INFO | 0x00447A40 | - | - | DG | B
232 | 0x0E8 | LOCK_IN_SERIA_ROOM_MESSAGE | 0x004574C0 | - | - | TOWN | B
233 | 0x0E9 | REQUEST_EXIT | 0x00449180 | - | - | GM | B
234 | 0x0EA | CONDITION_EVENT_CLEAR_INFO | 0x0043CBD0 | S | - | GM | C
235 | 0x0EB | BLOOD_DUNGEON_CLEAR_COUNT | 0x0043CBE0 | S | - | DG | C
236 | 0x0EC | BLACKLIST_PROBLEM_CHILD_TIME | 0x00447AF0 | - | - | GM | B
237 | 0x0ED | GUILD_CARGO | 0x0043CC00 | S | - | SOCIAL | C
238 | 0x0EE | VILLAGE_MONSTER_LIST | 0x0043CC10 | S | - | TOWN | C
239 | 0x0EF | VILLAGE_MONSTER_POSITION | 0x004575F0 | - | - | TOWN | B
240 | 0x0F0 | UPDATE_VILLAGE_MONSTER_LIST | 0x00441350 | S | - | TOWN | C
241 | 0x0F1 | START_VILLAGE_ATTACKED | 0x00441360 | S | - | TOWN | C
242 | 0x0F2 | END_VILLAGE_ATTACKED | 0x00441370 | - | - | TOWN | B
243 | 0x0F3 | FIGHT_VILLAGE_MONSTER | 0x00441390 | S | - | TOWN | C
244 | 0x0F4 | TAKE_SCREEN_SHOT | 0x004413A0 | - | - | UI | B
245 | 0x0F5 | MOVE_MAP | 0x0043CC80 | S | - | DG | C
246 | 0x0F6 | CREATE_VILLAGE_MONSTER | 0x00457940 | - | - | TOWN | B
247 | 0x0F7 | UPDATE_VILLAGE_ATTACKED | 0x004413D0 | - | - | TOWN | B
248 | 0x0F8 | STARTED_VILLAGE_ATTACKED | 0x00441470 | - | - | TOWN | B
249 | 0x0F9 | FINISH_VILLAGE_MONSTER_FIGHTING | 0x00441510 | - | - | TOWN | B
250 | 0x0FA | VILLAGE_ATTACKED_REWARD | 0x00458430 | - | - | TOWN | B
251 | 0x0FB | ITEM_LOCK_LIST | 0x00458680 | - | - | ITEM | B
252 | 0x0FC | ITEM_UNLOCK | 0x004440B0 | - | - | ITEM | B
253 | 0x0FD | ELEVATOR_CLEAR_TIME_CHECK | 0x0043CD00 | S | - | DG | C
254 | 0x0FE | EXERCISE_MODE_CLEAR | 0x00441A00 | - | - | DG | B
255 | 0x0FF | SAFE_PUNISH_MESSAGE | 0x004579D0 | - | - | GM | B
256 | 0x100 | ADD_EFFECT_ITEM_INFO | 0x0043CD30 | S | - | ITEM | C
257 | 0x101 | ARS_ALERT | 0x00441560 | - | O | GM | B
258 | 0x102 | MAX_LEVEL_LETHE_REWARD | 0x00441620 | - | - | ITEM | B
259 | 0x103 | ITEM_EFFECT | 0x004416C0 | - | - | ITEM | B
260 | 0x104 | EPLP_RECHALLENGE | 0x00441730 | - | - | DG | B
261 | 0x105 | ONTIME_EVENT_REWARD_START | 0x00441800 | - | - | ITEM | B
262 | 0x106 | ONTIME_EVENT_REWARD_END | 0x00441820 | - | - | ITEM | B
263 | 0x107 | ZERO_EXP | 0x00444010 | - | - | CHAR | B
264 | 0x108 | POWER_WAR_VICTORY_BONUS | 0x00441840 | S | - | DG | C
265 | 0x109 | HOLD_VICTORY | 0x0044AEF0 | - | - | DG | B
266 | 0x10A | VICTORY_INFO | 0x00441850 | - | - | DG | B
267 | 0x10B | PROPER_DUNGEON_CLEAR_COUNT | 0x004418E0 | - | - | DG | B
268 | 0x10C | REQUEST_ADD_PVP_BUDDY | 0x00457B00 | - | - | SOCIAL | B
269 | 0x10D | PVP_BUDDY_IN | 0x00441980 | - | - | SOCIAL | B
270 | 0x10E | PVP_BUDDY_OUT | 0x004492B0 | - | O | SOCIAL | B
271 | 0x10F | PVP_BUDDY_CONN_LIST | 0x004493B0 | - | - | SOCIAL | B
272 | 0x110 | NCC | 0x0043CE30 | S | - | GM | C
273 | 0x111 | BREAK_AWAY_REWARD | 0x00441A40 | - | - | DG | B
274 | 0x112 | RENEWAL_LETHE_REWARD | 0x00441B00 | S | - | ITEM | C
275 | 0x113 | TRADE_PUNISH_END_TIME | 0x00458330 | - | - | GM | B
276 | 0x114 | SECRET_SHOP_NPC | 0x00460B40 | - | - | TOWN | B
277 | 0x115 | SECRET_SHOP_ITEM_LIST | 0x0045A010 | - | - | TOWN | B
278 | 0x116 | COMPLETE_LOAD_PVP | 0x00441C80 | - | - | DG | B
279 | 0x117 | CONNECT_P2P_PVP | 0x00441D00 | - | - | DG | B
280 | 0x118 | ONLIE_PRELIMINARY_TEAM | 0x00441D70 | - | - | DG | B
281 | 0x119 | SELECT_ROUTING | 0x0043CEC0 | S | - | DG | C
282 | 0x11A | ROUTING_RESULT | 0x00441EA0 | - | O | DG | B
283 | 0x11B | TEMPORARY_PASSPAD_ALARM | 0x00460970 | - | - | GM | B
284 | 0x11C | USE_SAMSUNG_RANDOMBOX_ITEM | 0x00441FE0 | - | - | ITEM | B
285 | 0x11D | USE_GOBLIN_RANDOMBOX_ITEM | 0x00442190 | - | - | ITEM | B
286 | 0x11E | BREAK_GUILD | 0x00457C50 | - | - | SOCIAL | B
287 | 0x11F | LIMIT_ITEM_USAGE | 0x00444040 | - | O | ITEM | B
288 | 0x120 | QUEST_TRIGGER_LIST | 0x00458F60 | - | - | QUEST | B
289 | 0x121 | REDEEM_LIST | 0x004591C0 | - | - | ITEM | B
290 | 0x122 | CHARAC_LINK_MESSAGE | 0x0045A390 | - | - | CHAR | B
291 | 0x123 | CHARAC_LINK_BONUS | 0x004592D0 | - | O | CHAR | B
292 | 0x124 | DISCONNECT_LOW_LEVEL_LINK_CHARAC | 0x00444390 | - | O | CHAR | B
293 | 0x125 | SPAWN_RIDABLE_OBJECT | 0x0044AFB0 | - | - | TOWN | B
294 | 0x126 | ULTIMATE_DIFFICULTY_UI | 0x00447C50 | - | - | DG | B
295 | 0x127 | DUNGEON_INOUT_MESSAGE | 0x00441B10 | - | - | TOWN | B
296 | 0x128 | MEMBER_BONUS_FATIGUE_LIMIT | 0x00441B30 | - | - | CHAR | B
297 | 0x129 | EVENT_RIDABLE_INFO | 0x00457FC0 | - | - | TOWN | B
298 | 0x12A | PREMIUM_GOLD_CARD | 0x0043CFD0 | S | - | ITEM | C
299 | 0x12B | PERIODIC_MESSAGE | 0x0043CFE0 | S | - | GM | C
300 | 0x12C | TIME_SYNC | 0x00441BA0 | - | - | UI | B
301 | 0x12D | RETURN_USER | 0x0045DEC0 | - | - | ITEM | B
302 | 0x12E | REQUEST_VIDEO_OBSERVER | 0x00441C20 | - | - | GM | B
303 | 0x12F | STOP_VIDEO_OBSERVER | 0x0043D020 | S | - | GM | C
304 | 0x130 | TODAY_GUILD_MEMBER | 0x00441E60 | - | - | SOCIAL | B
305 | 0x131 | JOIN_GUILD_INFO | 0x00441E70 | - | - | SOCIAL | B
306 | 0x132 | REQUEST_VIDEO_OBSERVER_ERROR | 0x00441E80 | S | - | GM | C
307 | 0x133 | RESPONSE_VIDEO_OBSERVER | 0x00441E90 | S | - | CHAR | C
308 | 0x134 | ACHIEVE_GUILD_ATTENDANCE | 0x00441EF0 | - | - | SOCIAL | B
309 | 0x135 | COMPLETE_CONDITION_PASS_GATE | 0x00441F50 | - | - | TOWN | B
310 | 0x136 | BREAK_AWAY_QUEST_DATA | 0x00447D70 | - | - | QUEST | B
311 | 0x137 | ANSWER_REMATCH | 0x00441F80 | - | - | DG | B
312 | 0x138 | SPECIFIC_EVENT_NOTIFICATION | 0x0044B0A0 | - | - | ITEM | B
313 | 0x139 | CASH_INVENTORY | 0x00441FC0 | S | - | CHAR | C
314 | 0x13A | END_PVP_RESULT | 0x00441FD0 | S | - | DG | C
315 | 0x13B | REGISTER_MATCH | 0x0043D0E0 | S | - | DG | C
316 | 0x13C | REMATCH_REMAIN_COUNT | 0x00442060 | - | - | DG | B
317 | 0x13D | TEAM_LEADER | 0x00458BA0 | - | - | SOCIAL | B
318 | 0x13E | DEBUG_FILE_PRINT | 0x00458E10 | - | - | GM | B
319 | 0x13F | PUNISH_CANCEL | 0x00444220 | - | - | GM | B
320 | 0x140 | PVP_MISSION_LIST | 0x0044B320 | - | - | DG | B
321 | 0x141 | PVP_MISSION_CLEAR | 0x00442070 | - | - | DG | B
322 | 0x142 | PVP_MISSION_NEW | 0x00458EC0 | - | - | DG | B
323 | 0x143 | ROOM_INFO_LABYRINTH | 0x004420D0 | - | - | DG | B
324 | 0x144 | ROOM_STATE_LABYRINTH | 0x004421C0 | - | - | DG | B
325 | 0x145 | SEAT_STATE_LABYRINTH | 0x0043D180 | S | - | DG | C
326 | 0x146 | DIE_CHARACTER_LABYRINTH | 0x004421F0 | - | - | DG | B
327 | 0x147 | BATTLE_MODE_LABYRINTH | 0x0045A1B0 | - | - | DG | B
328 | 0x148 | LABYRINTH_SEAT_STATE | 0x00442210 | - | - | DG | B
329 | 0x149 | LABYRINTH_ROOM_STATE | 0x00459100 | - | - | DG | B
330 | 0x14A | START_LABYRINTH | 0x00442300 | - | - | DG | B
331 | 0x14B | REPLY_LABYRINTH_MONSTER_UID | 0x00442320 | - | - | DG | B
332 | 0x14C | FINISH_LOADING_LABYRINTH | 0x0043D1F0 | S | - | DG | C
333 | 0x14D | INCREASE_LABYRINTH_FP | 0x00442340 | S | - | DG | C
334 | 0x14E | DIE_LABYRINTH_CHARACTER | 0x00442350 | S | - | DG | C
335 | 0x14F | REVIVAL_LABYRINTH_CHARACTER | 0x0043D220 | S | - | DG | C
336 | 0x150 | END_LABYRINTH | 0x0043D230 | S | - | DG | C
337 | 0x151 | WARROOM_WP_PER_MONSTER | 0x0043D240 | S | - | DG | C
338 | 0x152 | PVP_BONUS_COUNT | 0x0043D250 | S | - | DG | C
339 | 0x153 | EXPAND_EQUIPSLOT_INFO | 0x0043D260 | S | - | ITEM | C
340 | 0x154 | FAIR_PVP_CHANNEL_FIRST_LOGIN | 0x00444500 | - | - | LOGIN | B
341 | 0x155 | RESET_ONE_A_DAY_ITEM_SHOP | 0x00444590 | - | - | ITEM | B
342 | 0x156 | WARROOM_PENALTY_WP | 0x00459460 | - | - | DG | B
343 | 0x157 | PVP_MISSION_FAIL | 0x004446C0 | - | - | DG | B
344 | 0x158 | PVP_MISSION_DISAPPEAR | 0x004595A0 | - | - | DG | B
345 | 0x159 | SECU_SERVICE_STATE | 0x00444780 | - | - | GM | B
346 | 0x15A | USER_APC_INFO_TOD | 0x0043D2D0 | S | - | DG | C
347 | 0x15B | TOD_CLEAR_REWARD | 0x00459770 | - | - | ITEM | B
348 | 0x15C | CHARAC_QP_POINT | 0x00442360 | - | - | CHAR | B
349 | 0x15D | QUEST_SHOP_BUYING_STATUS_LIST | 0x00459950 | - | - | ITEM | B
350 | 0x15E | TOTAL_ITEM_MAKING_SKILL_POINT | 0x004489D0 | - | - | ITEM | B
351 | 0x15F | GAIN_ITEM_MAKING_SKILL_POINT | 0x0043E4F0 | - | - | ITEM | B
352 | 0x160 | CHANGE_HOST_WARROOM | 0x0043D330 | S | - | DG | C
353 | 0x161 | GIVE_ITEM | 0x00455AA0 | - | - | ITEM | B
354 | 0x162 | IDOL_BRING_UP | 0x0045CB50 | - | - | ITEM | B
355 | 0x163 | CLEAR_QUEST_LIST | 0x0043FC70 | - | - | QUEST | B
356 | 0x164 | CHARAC_INVISIBLE_FALGS | 0x0043FF30 | - | - | CHAR | B
357 | 0x165 | TITLE_BOOK_LIST | 0x00EB80A0 | - | - | ITEM | B
358 | 0x166 | ACHIEVEMENT_LIST | 0x00EB80E0 | - | - | ITEM | B
359 | 0x167 | ACHIEVEMENT_COMPLETE | 0x00EB8110 | - | - | ITEM | B
360 | 0x168 | EVENT_SERVER_AUTO_QUEST_CLEAR_REWARD_DATA | 0x004423C0 | - | - | ITEM | B
361 | 0x169 | CREATE_GROUP | 0x004447C0 | - | - | SOCIAL | B
362 | 0x16A | INVITE_MEMBER | 0x00442410 | - | - | SOCIAL | B
363 | 0x16B | INVITE_MEMBER_LIST | 0x004447F0 | - | - | SOCIAL | B
364 | 0x16C | GROUP_MEMBER_LIST | 0x00442440 | - | - | SOCIAL | B
365 | 0x16D | LEAVE_USER_FROM_GROUP | 0x00459A40 | - | - | SOCIAL | B
366 | 0x16E | MESSAGE_GROUP_CHAT | 0x00459AE0 | - | - | SOCIAL | B
367 | 0x16F | GROUP_CHAT_USER_STATE | 0x00459B80 | - | - | SOCIAL | B
368 | 0x170 | EVENT_ALL_USER_GIFT | 0x00459C20 | - | - | ITEM | B
369 | 0x171 | CHECK_PICK_UP_RANDOM_OPTION_ITEM | 0x0044B3C0 | - | - | ITEM | B
370 | 0x172 | MESSAGE_HYPER_LINK | 0x00459D70 | - | - | SOCIAL | B
371 | 0x173 | MESSAGE_OTHER_CHANNEL_HYPER_LINK | 0x00459E70 | - | - | SOCIAL | B
372 | 0x174 | MEGAPHONE_MSG_HYPER_LINK | 0x00449400 | - | - | SOCIAL | B
373 | 0x175 | PVP_SERVER_INFO | 0x0045E1B0 | - | - | DG | B
374 | 0x176 | EVENT_INIT_INFO | 0x00447E20 | - | - | ITEM | B
375 | 0x177 | EVENT_HISTORY_INFO | 0x004424A0 | S | - | ITEM | C
376 | 0x178 | START_GIVE_ITEM_GROWTH_POWER_SYSTEM | 0x004424B0 | - | - | ITEM | B
377 | 0x179 | PARTY_TELEPORT_STATUS | 0x004424F0 | - | - | DG | B
378 | 0x17A | AURA_TYPE_COOLTIME | 0x004425E0 | - | - | CHAR | B
379 | 0x17B | SHOW_EFFECT | 0x00460CE0 | - | - | CHAR | B
380 | 0x17C | SECURITY_REWARD | 0x0043D4F0 | S | - | GM | C
381 | 0x17D | SOLOPLAY_REJECT_MSG | 0x0043D500 | S | - | SOCIAL | C
382 | 0x17E | MADE_QUICK_PARTY | 0x0043D510 | S | - | SOCIAL | C

## 7. 未知 / 不确定（明确标注，别当结论用）

1. **名称与语义漂移（最大不确定源）**：官方枚举是 70S2A3，客户端是 5.382。已证 4 处冲突（§1.4）；高号段（≳108、≳288）的名称**只能当线索**。附录里所有名字都来自枚举，不代表 5.382 上已验证。
2. **262 条"仅名/未验证"**：383 − 44（有抓包实证）− 77（ret 桩）＝ 262。这 262 条的**用途**是未知的；分类、A/B/C 判定都只基于名字语义 + 是否进闭环，不是逐条反汇编。
3. **77 条 ret 桩的"原功能"未知**：客户端没实现，无法从客户端侧确认它们本来是什么；只能记"名字 + 未注册"。
4. **op120 实际用途未验证**：登录批固定 17B（首字节 `01`），官方枚举名 `PVP_REVIVE`、ACT4 名 `ClientFeatureFlags`，两者都解释不了"为什么登录批里有它"；本报告按"登录批附带"纳入 A（口径敏感，见 §5.5）。
5. **class1 的分发机制未实证**：只知 `0x1E6E3CA`（VMP）+ 场景模块（vtbl+8 全是 `return 1` 空壳，`client-dispatch.md:82-90`）。哪些 S→C class1 在哪个场景被接受，未做逐包实验。34 种 C→S "UNKNOWN_OP" 是历史日志口径（跨多个代码版本），实际"当前必答"的集合可能更小。
6. **官方 noti 383–562 段在本 build 收不到**（分发上界 0x17F）；但**门控**仍会先看到它们。是否有个别包从别的路径（场景模块/独立模块）处理，未逐一验证。
7. **25 项黑名单的会话依赖是推断**：本项目在选角/频道会话实测全拒，世界会话是否放行未测（`entrance-and-login.md:152-170` 是"最自洽解释"，不是实证）。
8. **A 档口径敏感项**：
   - `36 FATIGUE`、`40 DROP_ITEM` 无真实 c0 抓包样本（没抓到疲劳值/掉落生成场景）；按现有流程纳入 A；
   - `120/136` 随登录批发但没做单独消融，剔除这两条 A 可缩到 25 条；再把 `36/40` 也剔除则 23 条；
   - `33 FAIL_CLEAR`、`34 PLAY_RESULT` 只在 c1 出现/仅回放使用 → 放 B。
9. **判定为 A 不等于"当前 mock 有 bug"**：A 是"必须覆盖"清单；当前 mock 已发 44 种 c0（含 A 全部 27 条），A→已覆盖。差异点在 §4.1 的"多发/少发/顺序"，不是"A 缺包"。
10. **抓包覆盖不到的场景**：商店购买 UI、任务交付 UI、真实邮件收取、组队/公会/PvP/拍卖/活动等，全部没有真实服对照 → B 档大部分属"未覆盖"而非"确认不需要"。
11. **44 条 observed 的强度不均**：op2/13/19/24/37/38 等有多帧且逐字节解码；op41/191/257/282/291 等只出现 1–3 次，用途仅"出现过"级别。
12. **归类是推断**：§3 的 10 个桶按名字语义 + 场景校正，跨系统条目（宠物/装备/任务奖励等）只归一个桶；不影响 A/B/C 的"是否闭环"判定，但统计口径有 ±几条的弹性。

## 8. 证据索引与复现（全部只读）

### 8.1 一手数据

| 材料 | 用途 | 位置 |
|---|---|---|
| 383 opcode→handler 全表 | §1 | `05-分析成果/opcode_handlers_runtime_20261114.txt`（2026-11-14 活进程 dump） |
| handler 桩标志 | §1、§5 C 档 | `02-模拟服务端/_probe/handler_tables_20261105/tables_live.json`（`noti` 表 383 项，`stub` 布尔） |
| 包名总表（noti 563 + cmd 607） | §1、§2 | `03-解析文档/opcodes.md` |
| 真实服抓包（真客户端↔真服） | §1 observed 44、§2、§4 | `tools/bicap*.jsonl`（505/109/102/107 帧，in/out 双向）、`dnf-noti2/livecap*.jsonl`（rx 明文，多会话）、`05-分析成果/live-capture-20261111/*.jsonl` |
| 模拟服 C2S 实测 | §2 | `02-模拟服务端/logs/game.log`（20.8MB，含 `FRAME/PLAIN opcode=` 与 `UNKNOWN_OP`） |
| 模拟服已发 S2C 集合 | §5 A 覆盖核对 | `02-模拟服务端/dnf/game.py`（`send_noti(...)` 28 + `build_game_packet(0,...)` + `reference_packets.py`/`ref_tutorial.py` 回放表） |

### 8.2 关键结论出处（报告）

| 主题 | 文件:行 |
|---|---|
| 分发链/表/383 上界/77 桩 | `03-解析文档/client-dispatch.md:39-52,94-134,442-489` |
| 门控 25 项黑名单 + 逐包实测 | `03-解析文档/opcodes.md:16-53`、`client-dispatch.md:281-306` |
| 登录批真实顺序（逐行 class/长度） | `_tmp/blocker-C-capture.md:36-91`、`05-分析成果/live-capture-20261111/对照结论.md:8-20` |
| 逐 opcode 真服 vs 模拟服差异 | `05-分析成果/live-capture-20261111/完整对比.md:9-86`、`差异总表.md:7-106` |
| noti2 subtype 布局 | `_tmp/op2-decode.md:11-31,61-93,108-142` |
| op13 四种 listType / 0x0B / type4 不存在 | `_tmp/op13-decode.md:10-41,155-251`、`_tmp/type1-rows.md:334-345` |
| 外观通道 / 装备 9 格 UI 缓存 / 容器号 | `05-分析成果/装备栏格子_实证定案_20261114.md:8,45-121`、`05-分析成果/20261115-装扮模型与协议对齐/avatar-slots.md:12-17,84-115` |
| 自角色不可见根因（ref-op24）与 op37 位移 | `05-分析成果/noti2分发与自角色_实证_20261114.md:229-272,268-272,399-419` |
| op422 明文信封/42x 反外挂族 | `03-解析文档/op422-判决报告.md:9-27,37-61,99-103`、`03-解析文档/protocol.md:125-129`、`_tmp/blocker-C-capture.md:153-161` |
| 当前服务端配置与开关 | `07-当前配置/模拟服-启动配置与状态.md:7-87` |

### 8.3 复现要点（不写文件、不起进程）

```powershell
# 1) 重算 §1/§5 的数字（只读）：解析 opcodes.md + tables_live.json + opcode_handlers_runtime_20261114.txt
# 2) 重算 observed 44（只读）：扫 tools\bicap*.jsonl / dnf-noti2\livecap*.jsonl / 05-分析成果\live-capture-20261111\*.jsonl
#    取每帧 cls/op（livecap 无 d 字段=rx；bicap in=rx），过滤 op>1000 的分段残片
# 3) 重算 C2S 66（只读）：扫 02-模拟服务端\logs\game.log 的 FRAME/PLAIN 行
# 4) 真服帧体解码：bicap 体先 g7 逆变换（wire = rol2(plain^0xB5)），首字节 0x78 时先 zlib；
#    livecap 的 data/full 已是明文 body（见 _tmp/blocker-C-capture.md:180-187 的命令）
```

> 本次分析**没有**写任何辅助脚本文件（脚本均以 `python -c` 临时执行）；唯一产物就是本文件。任何"推断/未验证"均已在文中显式标注，未编造名称或语义。
