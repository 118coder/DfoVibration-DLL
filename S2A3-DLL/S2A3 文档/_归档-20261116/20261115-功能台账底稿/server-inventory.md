# 模拟服务端功能盘点（只读核对清单）

> **盘点时间**：2026-11-15 21:0x（Asia/Shanghai）
> **只读声明**：全程未启停服务端、未开客户端、未写 items.db / characters.json / mails.json。唯一写入是本文件。
> **代码基线**（SHA256 前 16 位）：
> `02-模拟服务端/server.py` = `8b8e5efe578e54b4`（21,953 B）；
> `dnf/game.py` = `e98636e80f550b7c`（404,657 B / 7,456 行）；
> `dnf/dungeon.py` = `5108d1440e7625ee`（108,839 B / 2,220 行）；
> `dnf/items.py` = `8b72346b1dc58851`；`dungeon_mode.txt` = `a734e805b84d4bbc`。
> **运行实例**：PID **18036**，命令行 = `python server.py --client 5382 --entrance-port 7001 --game-port 7002 --game-ip 127.0.0.1 --role test01 --key-file _probe\real_keytable.bin --client-dir ...\01-客户端`（items.db 正被它占用，读取 hash 被系统拒绝 → 证明确实在跑）。
> **日志**：`02-模拟服务端/logs/game.log` 20,798,733 B / 165,784 行（2026-11-15 21:09 仍在增长）；`logs/entrance.log` 470,738 B / 7,888 行。
> **证据约定**：`文件:行号` 相对项目根；日志证据写成 `logs/game.log` 中的标签名（可用 `Select-String` 直接对账）。
> **状态**：✅=实现且日志/自检有跑通证据；🟡=部分实现或有已知缺陷/未验证；⬜=未实现。

---

## 0. 结论速览

| # | 问题 | 答案 |
|---|---|---|
| 1 | 上行已处理 opcode | **46 个**（`handle_opcode` 的 46 个 if/elif 分支去重）；另有客户端补丁任务载体 100/101/102 会被翻译回 33/35/36 → 按“可处理 opcode”算 **49 个** |
| 2 | 下行 opcode | **69 个** = 53 个服务端自建 body 的业务包 + 16 个仅在真实服抓包回放模式用的 opcode；`logs/game.log` 实测出现 **66 个**（当前配置下 16/49/50/118/295 未发） |
| 3 | `os.environ` 开关 | **66 个**（dnf/ + server.py + selftest.py + GM 工具）；若把 `_probe/` 探针也算上共 68 个 |
| 4 | 模式文件 | 5 个：`dungeon_mode.txt`（42 个生效键）、`init_mode.txt`、`roster_mode.txt`、`channelinfo_mode.txt`、`sweep_mode.txt` |
| 5 | 最缺的三块（详见 §5） | ① 反外挂/周期上报 op421/423 完全未解（在线会话每 25 s 仍在刷 UNKNOWN_OP）；② 社交与多人玩法（组队/PVP/聊天/交易/仓库 UI）几乎全空；③ 战斗裁决与怪物数值完全依赖客户端（服务端只做“代杀+补发”），且技能学习/强化等成长向 CMD 全部未实现 |

---

## 1. 统计摘要

| 项 | 数量 | 口径 / 证据 |
|---|---|---|
| 上行已处理 opcode（去重） | **46** | 自动扫描 `dnf/game.py` 的 `handle_opcode`（6,320–7,047 行）内 `if/elif op == N`，去重计数；明细见 §2.1 |
| 上行额外载体 opcode | 3（100/101/102；99 与邮箱共用） | `dnf/game.py:1861-1883` `QUEST_CARRIERS` + `translate_quest_carrier` |
| 上行“只记录不处理” | 28 个 opcode（日志实测） | `logs/game.log` 的 `UNKNOWN_OP` 直方图，见 §2.3 |
| 上行命名但未实现 | 20 个 CMD | `dnf/game.py:1890-1911` `UNIMPLEMENTED_CMD` |
| 下行自建业务 opcode（去重） | **53** | 扫描 `send_noti(N` + `build_game_packet(kind, N` + `_send_dungeon_body(N`；明细见 §3.1 |
| 下行回放专用 opcode | **16** | `dnf/reference_packets.py:7-28`（15 个）+ `dnf/ref_tutorial.py`（130）；明细见 §3.2 |
| 下行 opcode 合计（去重） | **69** | 53 + 16 |
| `logs/game.log` 实测下行 opcode | 66 | `SENT ... opcode=` 直方图；相对 69 缺 16/49/50/118/295（当前配置/客户端未触发），另多 9/12（`sweep_mode` 门控探针通道） |
| `os.environ` 开关（去重） | **66**（全目录含 `_probe/` 为 68） | 自动扫描；明细见 §4.8.3 |
| `dungeon_mode.txt` 生效键 | 42 | 当前文件 1–152 行；解析器在 `dnf/dungeon.py:1935-2140` |
| 入口服（7001）opcode | 上行 5 个 / 下行 5 个 | `dnf/entrance.py:1-15, 128-170`；`logs/entrance.log` 666 次完整握手 |
| GM HTTP 端点 | 6 个 | `server.py:194-328` |
| 自检断言 | 235 条 `check(...)` | `selftest.py`（文档记 232/237 passed；**本次未运行**，避免起监听端口） |
| 日志规模 | 20.8 MB / 165,784 行 | `logs/game.log` |

---

## 2. 上行指令（客户端 → 服务端）

### 2.1 `handle_opcode` 已处理 opcode 全表（46 个）

> 所有分支都在 `dnf/game.py:6320` 的 `handle_opcode` 内；“日志标签”是收到该包后会打印的关键字，用于对账。

| opcode | 处理函数 / 分支（file:line） | 干什么 | 日志标签（对账用） | 状态 |
|---|---|---|---|---|
| 1 | `game.py:6334` → `login_packet` `game.py:511` | 首包 LOGIN：回 cmd1 登录应答（G7 56B / AES 64B / 旧 29B），置 `login_replied` | `login`、`CHANNELINFO_AGAIN` | ✅ |
| 2 | `game.py:6438`（**注意 6994 行同条件分支不可达**） | 选角界面 45B 列表细节请求 → 原样回 12B 真实服应答 | `CMD2 len=`、`cmd2-reply-ref` | ✅ |
| 3 | `game.py:6610` → `_handle_exit_game` `game.py:2469` | 结束游戏：应答后按 `exit_selfclose` 决定等客户端关连接（30s 兜底） | `EXIT_GAME`、`exit-game-ok`、`CLIENT_CLOSED_AFTER_EXIT` | ✅ |
| 4 | `game.py:6790` → 选角逻辑 | 选角：补角色列表、套角色、回 cmd4（182B/100B 真服体）+ 全套进世界包 | `SELECT_CHARACTER index=`、`select-character` | ✅ |
| 5 | `game.py:7011` → `_handle_create_character` `game.py:2145` | 建角（GBK 名字/职业/重名 18/槽满 4）+ 欢迎邮件 + noti2 列表 | `CREATE_CHARACTER`、`WELCOME_MAIL` | ✅ |
| 6 | `game.py:6614` → `_handle_delete_character` `game.py:3687` | 删角：回 cmd6（成功 `00 00` / 失败 `00 16`）+ 重推列表 | `DELETE_CHARACTER` | ✅ |
| 7 | `game.py:6616` → `_handle_return_to_select` `game.py:2501` | 小退回选角：回 cmd7、会话复位、重推角色列表；可选断开/补 init | `RETURN_TO_SELECT`、`REINIT_AFTER_CMD7`、`FORCE_DISCONNECT` | 🟡 二次进世界卡加载未解 |
| 8 | `game.py:7013` → `_send_roster` `game.py:7056` | 请求角色列表：按 `roster_mode.txt` 形态下发（a5g7 = cmd8 ack→noti53→noti2→noti187） | `ROSTER_COMMITTED`、`character-list roles=` | ✅ |
| 15 | `game.py:6383` | START_GAME：非教程回 noti23/3/2/26/27；教程分支回 noti26/27/99/53/2/2 | `START_GAME`、`udp-host-noti26`、`start-game-noti27` | ✅ |
| 16 | `game.py:6602` → `_handle_select_dungeon` `game.py:3906` | 选副本：cmd16 应答 + 按 `order` 发 noti3/28/29 等 | `SELECT_DUNGEON index=`、`dungeon-info-noti28` | 🟡 当前 `order=3,28,29` 不含 16 → cmd16 应答不下发 |
| 19 | `game.py:6630` → `_handle_move_item_space` `game.py:3357` | 背包移动/穿/脱：校验+落库+noti2 增量+cmd19 应答（脱下用 src/dst 互换） | `MOVE_ITEMSPACE 容器…槽…`、`move-itemspace-reply` | ✅ |
| 21 | `game.py:6632` → `_handle_buy_item` `game.py:3554` | 商店购买：货架校验→扣金币→入包→cmd21 应答 | `BUY_ITEM`、`buy-item-reply` | ✅ |
| 24 | `game.py:6635` → `_handle_sell_item` `game.py:3860` | 商店出售：`[value]` 基价 × 卖率 200‰ → cmd24 应答 | `SELL_ITEM`、`sell-item-reply` | ✅ |
| 33 | `game.py:6618` → `_handle_accept_quest` `game.py:5383` | 接任务：校验（重复/槽满/不可接）→ 写运行槽 → cmd33 | `ACCEPT_QUEST`、`accept-quest-ok` | 🟡 客户端本身不发，靠载体重映射/GM 代接 |
| 34 | `game.py:6620` → `_handle_giveup_quest` `game.py:5411` | 放弃任务 → cmd34 + 刷新可接列表 | `GIVEUP_QUEST`、`giveup-quest-ok` | 🟡 同上 |
| 35 | `game.py:6622` → `_handle_set_quest_trigger` `game.py:5431` | 任务进度变更（整体加减/通道位）→ cmd35 | `SET_QUEST_TRIGGER`、`set-quest-trigger-ok` | 🟡 同上；服务端也会代发 |
| 36 | `game.py:6624` → `_handle_finish_quest` `game.py:5554` | 交任务：兼容 16 字节真实布局 → cmd36 + 奖励落盘 | `FINISH_QUEST`、`finish-quest-ok` | 🟡 同上 |
| 37 | `game.py:6626` → `_handle_report_position` `game.py:2619` | 位置上报：首次回 noti23→24→3→136→120 + 落点落盘（2s 节流）；后续只做 `[meet npc]` 判定 | `POSITION`、`town-area-noti23`、`enter-world-complete` | ✅ |
| 38 | `game.py:6628` → `_handle_set_user_area` `game.py:2581` | 换城镇区域：回 noti23 + noti24（副本里忽略） | `SET_USER_AREA`、`area-change-noti23` | ✅ |
| 40 | `game.py:6641` | 载入完成：教程分支回 cmd40 + noti30 + NPC 实体；普通分支走 `_handle_finish_loading` | `finish-loading-cmd-ok`、`tutorial-finish-loading-noti30` | ✅ |
| 42 | `game.py:6664` → `_handle_die_monster` `game.py:4273` | 杀怪（明文 seq）：noti38 + 经验/任务/掉落/清房 | `die-monster-noti38`、`kill-exp-noti37` | 🟡 未验证（本日志无 op42 上行；5.382 实际走 op422） |
| 45 | `game.py:6680` → `_handle_giveup_game` `game.py:6022` | 放弃副本：cmd45 应答 + 回城 | `GIVEUP_GAME`、`giveup-game-ok` | ✅ |
| 46 | `game.py:6674` → `_handle_get_item` `game.py:4908` | 拾取（客户端几乎不发，全日志仅 1 次）：noti39 + 落库 | `GET_ITEM`、`get-item-noti39` | 🟡 客户端基本不用 |
| 47 | `game.py:6672` → `_handle_use_stackable` `game.py:5843` | 使用消耗品：按“物品号出现在包里”定位→扣 1→cmd47→重推主背包 | `USE_STACKABLE`、`use-stackable-reply` | ✅ |
| 48 | `game.py:6676` → `_handle_move_map` `game.py:4942` | 换房间：相邻校验、清房兜底、noti29；失败才回 cmd48 | `MOVE_MAP`、`move-map-noti29` | ✅ |
| 49 | `game.py:6682` → `_handle_play_result` `game.py:6011` | 结算界面请求：cmd49 + noti35 | `PLAY_RESULT` | 🟡 未验证（本日志无 op49 上行，结算走 noti31 后 1s 兜底） |
| 50 | `game.py:6678` → `_handle_drop_item` `game.py:5732` | 丢弃物品：noti40 + cmd50 | `drop-item-noti40`、`drop-item-ok` | 🟡 未验证（本日志无 op50 上行） |
| 66 | `game.py:6692` | START_GAME 前置同步包（纯头）：只记日志 | `SYNC_OP66` | ✅ 仅记录 |
| 67 | `game.py:6638` → `_handle_buy_cerashop` `game.py:3753` | 点券商城购买：IPG 扫描→发货（背包/装扮/宠物）→扣点券→cmd67 | `CERASHOP_BUY`、`cerashop-buy-reply` | ✅ |
| 72 | `game.py:6684` → `_handle_score_scroll` `game.py:5903` | 打开翻牌页：cmd72 `01` | `SCORE_SCROLL`、`score-scroll-ok` | ✅ |
| 73 | `game.py:6686` → `_handle_card_right_state` `game.py:5909` | 翻牌权：4 槽全 `0xFFFF` + 启动 4 秒代翻 | `CARD_RIGHT_STATE`、`card-right-state-ok` | ✅ |
| 74 | `game.py:6688` → `_handle_select_card` `game.py:5926` | 选牌：回四槽桌面（免费/金卡两套） | `SELECT_CARD`、`select-card-info` | ✅ |
| 75 | `game.py:6690` → `_handle_eplp_command` `game.py:5982` | 结算按钮：echo + 回城（停留按钮只记状态） | `EPLP_COMMAND`、`eplp-command-echo` | ✅ |
| 98 | `game.py:6586` → `_mail_extract` `game.py:2952` | 领取邮件：先推背包/角标，再回 cmd98（`u8 1 + u32 邮件号`） | `MAIL_EXTRACT`、`mail-extract-reply` | ✅ |
| 99 | `game.py:6457` | 打开邮箱：按 `mail_auto_extract` 代领→推 noti97→回 cmd99→再推列表 | `mailbox-open-reply`、`mailbox-open-refresh-noti97` | ✅（同时是任务载体 op99） |
| 118 | `game.py:6452` | ANTI_BOT clientCheck：回 cmd118 `01` | `ANTI_BOT_CHECK`、`anti-bot-check-ok` | 🟡 未验证（本日志无 op118 上行） |
| 142 | `game.py:6368` | 选图界面“返回城镇”：仅城镇+area=2 时回城，其余忽略 | `CANCEL_MAP op142`、`op142 ignored` | ✅ |
| 144 | `game.py:6502` | 邮件状态变更：回 cmd144（u8 1 + u32 + u16 stat），stat≠2 时删邮件 | `letter-stat-reply`、`MAIL_REMOVE_BY_144` | ✅ |
| 153 | `game.py:6739` → `_handle_op153` `game.py:5695` | 教程位上报：只记录、**绝不回包**；位 31 教学通关→回城 | `OP153` | ✅（日志 19,900 次） |
| 181 | `game.py:6695` | 会话恢复通告：读 flag 定位恢复模式→补角色列表/可选踢断 | `RECOVERY_OP181`、`RECOVERY_KICK` | 🟡 恢复模式卡 Loading 未解（kick 实验已证伪，默认 off） |
| 220 | `game.py:6523` | 免费复活币：每日一次（`runs/game/free_coin.json`）→ cmd220 + noti14 | `FREE_COIN_CLAIM`、`free-coin-noti14` | ✅ |
| 235 | `game.py:7003` | 登录握手第三包：回 cmd235 最小成功 | `CMD235`、`cmd235-ack` | ✅ |
| 236 | `game.py:6742` | 地图载入阶段（`>H` 大端 2/0x1b/0x1c）：stage2 补包 / noti30 / 教程 noti33 | `MAP_STAGE op236 stage=` | ✅ |
| 297 | `game.py:6594` | 本客户端真正的 FINISH_LOADING（`n30` 含 297 时）→ 走完成载入 | `finish-loading-noti30` | ✅ |
| 397 | `game.py:6588` | 客户端 0x18D 包：无 handler，只记录、不回 | `OP397` | 🟡 未验证（本日志无 op397 上行） |
| 422 | `game.py:6666` → `_handle_die_monster_unparsed` `game.py:4292` | 杀怪（信封+逐包混淆，载荷不可解）：优先 oracle `killhint` 坐标精确击杀，否则按 `die422` 策略选怪 | `DIE422` | 🟡 载荷不可解，靠提示/启发式 |

**分支细节（值得注意）**

| 发现 | 证据 | 影响 |
|---|---|---|
| `elif op == 2` 出现两次，第二次（`game.py:6994-7002`）永远不可达 | `game.py:6438` 与 `game.py:6994` | 死代码，不影响功能；对账时别被第二处误导 |
| op16 应答受 `dungeon_mode.txt` 的 `order=` 控制 | `game.py:4011-4013`、`dungeon_mode.txt:3` | 当前 `order=3,28,29` → 日志里没有 `opcode=16` 的下行，属预期 |
| `_ref_all`（REF_ALL=1）时 op15/16/40/236 直接 return | `game.py:6384/6603/6743` 等 | 全量回放模式只由 `_replay_tutorial_reference` 发包 |

### 2.2 任务载体重映射（客户端 VMP 绕过）

| 载体 opcode | 翻译成 | 干什么 | 证据 | 日志标签 | 状态 |
|---|---|---|---|---|---|
| 99 | 34 | 放弃任务（真实 op99 空体邮箱包不冲突，额外校验 `u16 questId + u16 0`） | `game.py:1861-1883`、`game.py:6328-6333` | `QUEST_REMAP op99->op34` | ✅ |
| 100 | 33 | 接取任务 | 同上 | `QUEST_REMAP op100->op33` | ✅ |
| 101 | 35 | 任务触发（两个发送点共用） | 同上 | `QUEST_REMAP op101->op35` | ✅ |
| 102 | 36 | 交任务 | 同上 | `QUEST_REMAP op102->op36` | ✅ |

> 背景：客户端 `EndSend` 的 VMP 体会按 header opcode 丢弃 0x21–0x24 上行，四个任务 CMD 原样发不出去；缓解办法是客户端侧补丁 `_probe/quest_remap.py`（见 `game.py:1854-1858`）。自检覆盖：`selftest.py:565` `test_quest_carrier`。

### 2.3 收到但不处理（只打日志）

**A. `UNKNOWN_OP`（日志实测、无 handler）共 28 个：**

| opcode（出现次数） | 说明 |
|---|---|
| 421（4567）、423（3383） | 高频周期包（当前在线会话每约 25 s 一条），疑为 Sanicova 反外挂/状态上报；载荷“明文信封+逐包混淆”，只记录（`03-解析文档/服务端数据接入清单.md:79`）。**当前会话仍在刷** |
| 82（598）、130（344）、132（14）、133（61）、207（106）、269（105）、321（106）、327（105） | 客户端周期/心跳类，未解 |
| 307（374） | 恢复/重连流程相关，未实现（`recovery_mode` 只识别 op181） |
| 210（7）、221（2）、273（8）、292（1）、296（2）、317（1）、318（9）、378（1）、394（8）、420（119）、43（3）、41（217）、105（1）、18（2）、20（1）、30（1）、32（5） | 低频；其中 18/20/30/32 已被 `UNIMPLEMENTED_CMD` 命名（见 B） |
| 1/6/8 的条件性 UNKNOWN | 1：未 `login_replied` 前的重复登录包；6：未登录时删角；8：`roster_replied` 已置位后的重复请求（`game.py:7013` 条件） |

**B. `UNIMPLEMENTED_CMD`（`game.py:1890-1911` 的 20 个命名 CMD）**

| CMD | 名称 | 日志实测次数 |
|---|---|---|
| 9 / 10 / 11 / 12 / 13 / 14 | RECOVER_STAMINA / REQUEST_PEER / RESPONSE_PEER / SET_PARTY_INFO / LEAVE_PARTY / WALKOUT_PARTY_MEMBER | 0（全日志未出现） |
| 17 | SEND_MESSAGE（聊天） | 0 |
| 18 | DELETE_ITEM | 2 |
| 20 | SORT_ITEM | 1 |
| 22 / 23 | RENT_AVATAR / EXTEND_AVATAR | 0 |
| 25 / 26 / 27 / 28 / 29 | REPAIR_EQUIPMENT / SET_ITEMTRADE_STATE / COMPOUND_ITEM / DISJOINT_ITEM / USE_LOTTERY_ITEM | 0 |
| 30 | CHANGE_SKILLSLOT | 1 |
| 31 | BUY_SKILL（注释说实测出现，本日志 0 次） | 0 |
| 32 | INCREASE_STATUS | 5 |
| 39 | FISHING | 0 |

> 日志标签：`NOT_IMPLEMENTED session=… cmd=N NAME seq=… plain=…`（`game.py:7040-7044`）。

---

## 3. 下行通知 / 应答（服务端 → 客户端）

### 3.1 业务下行 opcode 全量清单（53 个）

> `kind`：noti = `send_noti`（class 0 通知）；cmd = `build_game_packet(1, …)`（class 1 应答）。opcode 数字与 noti/cmd 是两张表，同一数字可能在两张表里含义不同（本表用“用途”区分）。

| op | kind | 用途 | 构造/发送点（file:line） | 日志标签 |
|---|---|---|---|---|
| 1 | noti | CHANNELINFO 建连首包（450B 零体 / 71B 真服体 / 405B 2013 / 435B realchan 等，由 `channelinfo_mode` 选） | `game.py:228-471`、`7163`；补充 noti1 在 `6355` | `SENT … init`、`login-notice-noti1`、`CHANNELINFO_AGAIN` |
| 1 | cmd | LOGIN 应答（G7 56B 真服 / AES 64B / 29B 旧体） | `game.py:474-526`、`6336` | `login` |
| 2 | noti | 角色列表（选角）/ 自己实体 subtype0 / 队友 subtype1 / 换装增量 / 教程 NPC 实体 | `game.py:2204`、`2542`、`6943`、`6979`、`6702`、`3354`；`dungeon.py:730/795/819/932` | `character-list`、`own-character-noti2`、`party-roster-noti2`、`equip-changed-noti2` |
| 3 | noti | 用户状态（0=城镇 / 1=副本） | `game.py:2710`、`3980`、`6051`；`dungeon.py:402` | `town-login-noti3`、`dungeon-state-noti3`、`return-town-noti3` |
| 3 | cmd | 退出游戏应答 | `game.py:2489`、`2498` | `exit-game-ok` |
| 4 | cmd | 选角应答（182B/100B 真服体，patch 时间戳/uid/教程位/任务位图） | `game.py:6862`；`1739/1719` | `select-character` |
| 5 | noti | 副本身份/权限表（ref 批次） | `game.py:3998`；`dungeon.py:344` | `dungeon-permission-noti5`、`ref-op5` |
| 5 | cmd | 建角应答（成功 `01` / 失败 `00+code`） | `game.py:2160/2170/2176/2179` | `create-character-ok`、`create-character-fail-N` |
| 6 | cmd | 删角应答 | `game.py:3706/3713` | `delete-character-ok`、`delete-character-fail` |
| 7 | cmd | 返回选角应答 | `game.py:2511` | `return-to-select-ok` |
| 8 | cmd | 角色列表 cmd 通道 / cmd8 ack（实验模式 + a5g7 登录链） | `game.py:7067`、`7090`、`7105` | `roster-cmd8-ack`、`character-list-cmd8` |
| 13 | noti | 物品列表（listType：0 主背包 / 1 装扮 / 2 金库 / 4 / 7 宠物 / 0x0b 身上） | `game.py:3728/3733/3738`、`6206`、`6302`；`dungeon.py:436-588` | `item-list-noti13 type=` |
| 14 | noti | 货币行 / noti13 镜像（装备·装扮·宠物总栏） | `game.py:6242`、`6550` | `item-list-noti14`、`free-coin-noti14` |
| 16 | cmd | 选副本应答（当前配置不下发） | `game.py:3915/3926/6608/3975` | `select-dungeon-ok` / `select-dungeon-reply` |
| 19 | noti | 技能信息 noti19（两页；gen 按 PVF / ref 51B） | `game.py:2410`；`dungeon.py:602` | `skill-info-noti19` |
| 21 | noti | 可接任务列表 noti21 | `game.py:5143`；`game.py:1769` `quest_list_body` | `quest-list-noti21` |
| 23 | noti | 区域通知（城镇落点 / 副本 area=255） | `game.py:2612/2696/3995/4057/6047`；`dungeon.py:353` | `town-area-noti23`、`area-change-noti23`、`dungeon-area-noti23` |
| 24 | noti | 城镇/区域同屏用户表 | `game.py:2616/2700/4000/4062/6049`；`dungeon.py:369` | `town-users-noti24`、`area-change-noti24` |
| 26 | noti | UDP host（副本端点） | `game.py:6393/6435` | `udp-host-noti26` |
| 27 | noti | 副本选择 / START_GAME 通知 | `game.py:4003/4073/6397/6436`；`dungeon.py:1002` | `start-game-noti27` |
| 28 | noti | 副本信息（迷宫/难度/完整性） | `game.py:3984/4068`；`dungeon.py:286` | `dungeon-info-noti28` |
| 29 | noti | 地图/房间开始（房间种子 + 怪物行） | `game.py:4071/4994/5004`；`dungeon.py:301` | `start-map-noti29` |
| 30 | noti | 载入完成 / START_FIGHT | `game.py:2467/4096/4107/4218/5088/6656`；`dungeon.py:1034` | `finish-loading-noti30`、`timeout-noti30` |
| 31 | noti | 副本通关 | `game.py:5758`；`dungeon.py:1039` | `clear-dungeon-noti31` |
| 33 | noti | 教程完成提示（仅教程 0x1c 后） | `game.py:6767` | `tutorial-complete-noti33` |
| 33 | cmd | 接任务应答 | `game.py:5165/5408`；`1811` `quest_accepted_body` | `accept-quest-ok` / `quest-accept-*` |
| 34 | cmd | 放弃任务应答 | `game.py:5427` | `giveup-quest-ok` |
| 35 | noti | 结算奖励 CLEAR_REWARD（经验/金币/牌） | `game.py:5789`；`dungeon.py:1244` | `clear-reward-noti35` |
| 35 | cmd | 任务触发进度应答 | `game.py:5300/5342/5379/5473/5547/7405` | `quest-*-trigger`、`gm-quest-ready` |
| 36 | noti | 疲劳值 | `game.py:4005/6059/6989`；`dungeon.py:1015` | `fatigue-noti36` |
| 36 | cmd | 交任务应答（exp/消耗/奖励表） | `game.py:5629`；`1826` `quest_finished_body` | `finish-quest-ok` |
| 37 | noti | 经验 / 等级 / HUD 经验条 | `game.py:2854/4007/4255`；`dungeon.py:1027` | `exp-sync-noti37`、`kill-exp-noti37`、`quest-exp-noti37` |
| 38 | noti | 怪物死亡（含 boss 清场多条） | `game.py:4283/4346/4395/4433/4451/4798`；`dungeon.py:1043` | `die-monster-noti38` |
| 39 | noti | 拾取结果（物品/金币） | `game.py:4926/4763`；`dungeon.py:1220` | `get-item-noti39`、`auto-pickup-noti39` |
| 40 | noti | 丢弃物品落点 | `game.py:5745`；`dungeon.py:1283` | `drop-item-noti40` |
| 45 | cmd | 放弃副本应答 | `game.py:6030` | `giveup-game-ok` |
| 46 | cmd | 拾取失败应答 | `game.py:4923` | `get-item-fail` |
| 47 | cmd | 使用消耗品应答（成功/失败） | `game.py:5864/5885/5893/5900` | `use-stackable-reply` |
| 48 | cmd | 换房间失败（成功不回） | `game.py:4968` | `move-map-fail` |
| 49 | cmd | 结算界面应答 | `game.py:6019` | `play-result-ok` |
| 50 | cmd | 丢弃物品应答 | `game.py:5743/5746` | `drop-item-ok`、`drop-item-fail` |
| 53 | noti | 点券余额 | `game.py:3749` | `login-noti53`、`cerashop-cera-update` |
| 67 | cmd | 点券商城购买应答（type/ipg/礼包/赠品对） | `game.py:3781/3813/3856` | `cerashop-buy-reply` |
| 72 | cmd | 翻牌页打开应答 | `game.py:5907` | `score-scroll-ok` |
| 73 | cmd | 翻牌权（4 槽，`0xFFFF`=无人翻） | `game.py:5917` | `card-right-state-ok` |
| 74 | cmd | 选牌结果（四槽桌面） | `game.py:5960` | `select-card-info` |
| 75 | cmd | 结算按钮应答 | `game.py:5993` | `eplp-command-echo` |
| 97 | noti | 邮件列表（替换 mode=0 / 追加 mode=1） | `game.py:2946/6481/6497/7321`；`mail_data.py:511` | `mailbox-list-noti97` |
| 98 | cmd | 领取邮件应答（u8 1 + u32 邮件号） | `game.py:2977`；`game.py:1794` `mail_extract_reply_body` | `mail-extract-reply` |
| 99 | noti | 邮件角标（未领取数） | `game.py:2949/3030/6403/7326`；`mail_data.py:548` | `mail-alarm-noti99` |
| 99 | cmd | 打开邮箱应答（u8 1 + u16 notLoaded） | `game.py:6486` | `mailbox-open-reply` |
| 118 | cmd | 反外挂应答 | `game.py:6456` | `anti-bot-check-ok` |
| 120 | noti | 活动信息 | `game.py:2726/6074/6906/6910` | `event-info-noti120` |
| 136 | noti | 进世界完成（空体） | `game.py:2715/6060/6901` | `enter-world-complete`、`return-town-enter-complete` |
| 144 | cmd | 邮件状态变更应答 | `game.py:3041/6511` | `letter-stat-reply` |
| 187 | noti | 选角场景大包（826B 真服体） | `game.py:7117`；`dnf/ref187.py` | `noti187-ref` |
| 220 | cmd | 免费复活币领取应答 | `game.py:6562/6583` | `free-coin-claim-reply` |
| 235 | cmd | cmd235 应答 | `game.py:7009` | `cmd235-ack` |
| 282 | noti | 副本包（真服 4B 回放） | `game.py:3993` | `dungeon-noti282(ref)` |
| 295 | cmd | 登录 ack（0x127，仅 `s4a12push` 角色列表模式） | `game.py:6362` | `login-ack-127` |

### 3.2 仅在抓包回放模式使用的 opcode（16 个）

> 触发开关：`REF_BATCH=1`（默认，`game.py:2792`）走 `_send_reference_batch`（`game.py:2783-2810`，body 原样取自 `dnf/reference_packets.py`，`skip={21,97,120,136}`）；`REF_ALL=1` 走 `_replay_tutorial_reference`（`game.py:2812-2841`，106 包取自 `dnf/ref_tutorial.py`）。

| op | 来源 | 用途（按真服包序） | 证据 |
|---|---|---|---|
| 41 | REF_LOGIN_SEQUENCE | 登录批次小包 | `dnf/reference_packets.py:18` |
| 42 | REF_LOGIN_SEQUENCE | cmd42/真服登录批次 | `dnf/reference_packets.py:26` |
| 127 | REF_LOGIN_SEQUENCE | 登录批次小包 | `dnf/reference_packets.py:22` |
| 130 | ref_tutorial | 教程流程回放 | `dnf/ref_tutorial.py`（`ref-all#103 op130` 日志） |
| 185 | REF_LOGIN_SEQUENCE | 登录批次小包 | `dnf/reference_packets.py:14` |
| 188 | REF_LOGIN_SEQUENCE | 登录批次小包 | `dnf/reference_packets.py:15` |
| 191 | REF_LOGIN_SEQUENCE | 登录批次小包 | `dnf/reference_packets.py:18` |
| 197 | REF_LOGIN_SEQUENCE | 登录批次小包 | `dnf/reference_packets.py:9` |
| 208 | REF_LOGIN_SEQUENCE | 属性/总栏大块列表 | `dnf/reference_packets.py:19` |
| 209 | REF_LOGIN_SEQUENCE | 属性/总栏大块列表 | `dnf/reference_packets.py:20` |
| 219 | REF_LOGIN_SEQUENCE | 登录批次小包 | `dnf/reference_packets.py:8` |
| 270 | REF_LOGIN_SEQUENCE | 登录批次小包 | `dnf/reference_packets.py:16` |
| 287 | REF_LOGIN_SEQUENCE | 登录批次小包 | `dnf/reference_packets.py:10` |
| 291 | REF_LOGIN_SEQUENCE | 登录批次尾包 | `dnf/reference_packets.py:27` |
| 292 | REF_LOGIN_SEQUENCE | 技能快捷/槽位大块 | `dnf/reference_packets.py:12` |
| 388 | REF_LOGIN_SEQUENCE | 时间/服务器信息（cmd） | `dnf/reference_packets.py:25` |

> 另有调试通道可发任意 op：`_probe/op19cmd.txt` 写 `send:<op>:<hex>` / `sendcmd:<op>:<hex>`（`game.py:4694-4710`），`sweep_mode.txt=on` 时用 `GATE_SWEEP_OPS` 批量探门控（`game.py:1956-1963, 7132-7153`，当前 `off`）。

---

## 4. 系统台账

### 4.1 连接 / 登录 / 选角

| 项 | 状态 | 证据 | 备注 |
|---|---|---|---|
| 7001 入口服握手 5 条命令（0x0B→0x0C、0x05→0x06、0x09→0x0A、0x11→0x12、0x01→0x03 + 裸 16B AES 块） | ✅ | `dnf/entrance.py:1-15, 120-170`；`logs/entrance.log` 666 次完整握手 | 日志标签 `FRAME opcode=` / `SENT opcode=` |
| 766 字节会话密钥（前 14B 时间戳；`a12key.txt` 存在时固定 `0x30..0x4F`） | ✅ | `entrance.py:67-85`；`a12key.txt` 内容 `x`；`session_key.bin` 32B | 密钥写盘供 game 服复用 |
| 频道脚本下发 zlib(AES(channel_info.etc)) | ✅ | `entrance.py:94-98`；`data/channel_info.etc` 29,137 B | 客户端据此画频道 |
| 频道列表行（`#ch.10` + IP + 7002 端口） | ✅ | `entrance.py:100-111`；自检 `selftest.py:341-347` | |
| 7002 首包 CHANNELINFO（465B 零体 / 71B ref / 405B 2013 / 435B realchan / jitter 等） | ✅ | `game.py:179-471`；`channelinfo_mode.txt=ref` | `CHANNELINFO_MODE` 可覆盖 |
| LOGIN 应答（cmd1） | ✅ | `game.py:474-526, 6334-6336`；`LOGIN_REF=1`/`LOGIN_CIPHER=g7` | 真服 56B + 中继 IP/端口 |
| 角色列表 noti2（多种形态：bf/aes/plain/raw/a5g7/s4a12/opsweep…） | ✅ | `game.py:945-1568, 7056-7130`；`roster_mode.txt=a5g7` | 日志 `character-list roles=` |
| op8 取列表 → cmd8 ack + noti53 + noti2 + noti187 四件套 | ✅ | `game.py:7013-7035, 7104-7117` | 日志 `roster-cmd8-ack`、`noti187-ref` |
| op235 登录握手第三包应答 | ✅ | `game.py:7003-7010` | 日志 `cmd235-ack` |
| op2 列表细节 12 字节真实应答 | ✅ | `game.py:6438-6448` | 日志 `cmd2-reply-ref` |
| op181 会话恢复标志识别 + 补列表/可选踢断 | 🟡 | `game.py:6695-6738`；`dungeon_mode.txt:116` `recovery_kick=off` | 恢复模式仍卡 Loading（`_tmp/reselect-revert.md`） |
| 建角 cmd5（GBK 名字、职业、重名 18 / 槽满 4、欢迎邮件） | ✅ | `game.py:2145-2205`；日志 `CREATE_CHARACTER` 55 次 / `WELCOME_MAIL` 5 次 | |
| 删角 cmd6 | ✅ | `game.py:3687-3714`；日志 `delete-character-ok` | 不做“当天创建不可删”限制 |
| 选角 cmd4（真服 182B/100B 体、任务位图 `sets_maxcat`、教程位） | ✅ | `game.py:6790-6862`；`game.py:1719/1739/1569`；日志 `select-character` 829 次 | |
| cmd7 小退回选角 | 🟡 | `game.py:2501-2572`；`dungeon_mode.txt:102/110` 两个开关都 off | 同连接二次进世界卡加载（已知未解） |
| cmd3 结束游戏（exit_selfclose=on：只应答不断开） | ✅ | `game.py:2469-2499`；`dungeon_mode.txt:117`；日志 `exit-game-ok` 107 次 | 等客户端 EOF，30s 兜底 |
| 在线会话表（role_id→session，GM 投递用） | ✅ | `game.py:7299-7333` | |
| 多客户端同时在线 / 频道切换 | ⬜ | 无对应实现（频道固定 `ch10`，`--channel` 参数） | 未验证 |
| 登录包消融/回放实验（REF_ALL 全量 106 包） | 🟡 | `game.py:2812-2841, 6879-6888`；`REF_ALL` env | 仅调试模式 |

### 4.2 角色数据与外观

| 项 | 状态 | 证据 | 备注 |
|---|---|---|---|
| 角色存档 `characters.json`（RoleStore：建/删/查、任务、教程位、落点、等级经验金币、背包快照） | ✅ | `game.py:630-943`；`characters.json` 11,271 B | 当前 20+ 个测试角色 |
| noti2 subtype0「自己」实体（93+nameLen+14N+77B 公式） | ✅ | `dungeon.py:932-1000`；日志 `own-character-noti2` 255 次 | 缺它会崩 0xF56CAB（注释） |
| noti2 subtype1 队伍/属性块（83B，头两 u32 = HP/MP） | ✅ | `dungeon.py:730-793`；日志 `party-roster-noti2` 781 次 | |
| noti2 紧凑实体（113B 真服格式） | 🟡 | `dungeon.py:795-818`；`n2own_compact` 当前 **off**（`dungeon_mode.txt:152`） | 真服登录就是这个格式，当前未发 |
| noti2 addition 变体 | 🟡 | `dungeon.py:819-913`；`_probe/equip_mode.txt=full` | 实验通道 |
| noti2 换装增量（每次 1~3 槽，`N2_EQUIP_DELTA=1`） | ✅ | `game.py:3259-3355`；日志 `equip-changed-noti2` 696+ 次 | |
| noti13 type=0x0b 身上装备列表（u16 包序号 + u32 全局） | ✅ | `dungeon.py:555-588`；日志 `item-list-noti13 type=0x0b` 604 次 | 当前 `WORN13=0`（配置文件关） |
| noti13 type=1 装扮栏（60B 行、`extended=0xFFFFFFFF`） | ✅ | `dungeon.py:474-554`；`AVATAR_ROW60=1`、`N13_AVATAR_EXTENDED=1` | 日志 `item-list-noti13 type=1` 802 次 |
| 装扮“双份模型”（拥有 avatar + 穿戴 equipslot 克隆） | 🟡 | `items.py:981-1040, 1041-1153`；`AVATAR_WEAR_COPY=1` | 模型 C 未验证（`07-当前配置/模拟服-启动配置与状态.md:83-86`） |
| 战斗属性块（`character/*.chr` → 83B，速度 ×10，1 级精确/升级线性） | ✅ | `dungeon.py:673-728, 1026-1087`；自检 `chr swordman hp 180` 等 | 见 `03-解析文档/服务端数据接入清单.md:13` |
| 技能信息 noti19（gen 按 PVF / ref 51B / none） | ✅ | `game.py:2366-2411`；`skill_data.py:124-140`；日志 `skill-info-noti19` 797 次 | 默认 gen |
| 疲劳值 noti36（固定 187/188/1） | 🟡 | `game.py:6989`；`03-解析文档/服务端数据接入清单.md:76` | 无疲劳消耗逻辑 |
| 称号 / 宠物 / 时装容器行 | 🟡 | `items.py:689-756, 933-965`；`game.py:3828-3831` | 只下发容器行，宠物 AI/技能无实现 |
| 角色死亡 / 虚弱 / 复活流程 | ⬜ | 无对应 handler（仅 op220 免费复活币） | |
| 重选后穿戴回退 | 🟡 | `_tmp/reselect-revert.md`；`N2_SELECT_RESEND` 空 | 未验证 |
| 改名 / 性别 / 职业变更 / 转职 | 🟡 | 只有 GM 工具直接改（`gm_tool.py:324-355`） | 无协议实现 |
| 成就 / 冒险团 / 图鉴 | ⬜ | 无实现 | |

### 4.3 城镇 / 区域 / 移动

| 项 | 状态 | 证据 | 备注 |
|---|---|---|---|
| op37 位置上报 → noti23→24→3→136→120 落点三件套 | ✅ | `game.py:2619-2781`；日志 `town-area-noti23` 683 次 | 2s 节流落盘 |
| op38 换城镇/区域 → noti23 + noti24 | ✅ | `game.py:2581-2617`；日志 `SET_USER_AREA` 212 次 / `area-change-noti23` | 副本里忽略 |
| 落点持久化 / 重开回原地（`POS_RESTORE`） | ✅ | `game.py:749-764, 2663-2689` | 只同区域生效 |
| op142 选图界面返回城镇 | ✅ | `game.py:6368-6382`；日志 `CANCEL_MAP op142` | 3s 去抖 |
| op48 换房间 + 相邻校验 + 清房重试 | ✅ | `game.py:4942-5006`；`dungeon.py:1661-1711`；日志 `MOVE_MAP` 135 次 | 成功不回 cmd48（对齐 ACT12） |
| noti24 城镇同屏用户表（`NOTI24_STATE=3`） | ✅ | `dungeon.py:369-392` | 单机只有自己 |
| 城镇 NPC 坐标解析（`.twn`/`.map`）→ `[meet npc]` 判定 | ✅ | `town_data.py:16-107`；`game.py:5482-5552` | `meet_radius=130` |
| 回城序列 `_return_to_town`（noti23/24/3/2/36/136/0x0b/120） | ✅ | `game.py:6033-6093`；日志 `RETURN_TOWN` 72 次 | |
| 城镇间传送 / 频道切换 | ⬜ | 无实现 | 只能换 town/area id |
| 移动同步 / 多人同屏 | ⬜ | noti24 只填自己 | 未验证 |

### 4.4 副本 / 房间 / 战斗

| 项 | 状态 | 证据 | 备注 |
|---|---|---|---|
| op15 START_GAME（普通/教程两条链） | ✅ | `game.py:6383-6437`；日志 `START_GAME` 134 次 | |
| op16 选副本 + cmd16/noti28/noti29 顺序可配 | 🟡 | `game.py:3906-4035`；`dungeon_mode.txt:3` `order=3,28,29` | cmd16 应答当前不发 |
| noti28 副本信息（迷宫索引/难度/完整性校验） | ✅ | `dungeon.py:286-300`；日志 148 次 | |
| noti29 房间开始（种子 + 怪物行 14B/只） | ✅ | `dungeon.py:301-343`；日志 92+ 次 | |
| op236 载入阶段（`>H` 大端 2/0x1b/0x1c）→ stage2 补包 / noti30 | ✅ | `game.py:6742-6789, 4037-4073`；日志 `MAP_STAGE op236` 3087 次 | `stage2=off` 当前不补 |
| op40 / op297 FINISH_LOADING → noti30（n30=delay 1500ms） | ✅ | `game.py:6641-6663, 4075-4117, 6779-6788`；`dungeon_mode.txt:10/14` | 看门狗 `watchdog=0` |
| noti30 兜底（载入超时强制） | 🟡 | `game.py:4183-4218`；日志 `timeout-noti30` | 当前 watchdog=0 关闭 |
| op42 杀怪（明文 seq） | 🟡 | `game.py:4273-4291`；本日志无 op42 上行（5.382 实走 op422） | 未验证 |
| op422 杀怪（信封可读、载荷不可解） | 🟡 | `game.py:4292-4441`；`dungeon.py:1099-1125`；`03-解析文档/op422-判决报告.md` | 靠 oracle `killhint` 坐标精确击杀（日志 `hint=(x,y) -> seq=… 精确击杀` 522 次） |
| 杀怪 oracle（`killhint.txt` + `.beat` 心跳） | ✅ | `game.py:4520-4596`；`killhint.txt` 8 条样本；`killhint.txt.beat` | 缺 dinput8 代理时退回启发式 |
| GM 精确击杀（`killcmd.txt`，支持 seq/spawn/@x,y/回城） | ✅ | `game.py:4460-4516, 4598-4625`；日志 `GM_KILL` 666 次 | 文件写完即删 |
| 空闲自动清房（`idlesweep`） | 🟡 | `game.py:4849-4906`；`dungeon_mode.txt:17` `off` | 关掉是为了暴露 op422 误杀问题 |
| 强制清房/换房被挡时补杀 | ✅ | `game.py:4808-4843`；日志 `ROOM_FORCE_CLEAR` 6 次 | |
| noti38 死亡 / noti31 通关 / noti35 结算 / noti39 拾取 / noti40 丢弃 | ✅ | `dungeon.py:1043/1039/1244/1220/1283`；日志对应标签 | |
| 掉落表（`.mob [item]/[independent drop]` + `.dun` 额外掉落 + drop_scale） | ✅ | `dungeon.py:1333-1396`；`dungeon_data.py:77-160, 434-486` | |
| 自动拾取兜底（客户端不发 op46，死后 3s 服务端代拾） | ✅ | `game.py:4739-4783`；日志 `auto-pickup-noti39` | |
| 拾取落库 / 金币入账 | ✅ | `game.py:4754-4783, 4908-4940`；日志 `ITEM_PERSIST` / `MONEY_PERSIST` | |
| 经验与升级（exptable.tbl，跨底线升级 + 升级刷新任务） | ✅ | `game.py:4220-4264`；`dungeon_data.py:925-1025`；日志 `LEVEL_UP` 4 次 | |
| 副本等级门槛（`.dun [minimum required level]`） | ✅ | `game.py:3906`；`dungeon.py:1449-1515`；自检 `gate blocks Lv1 -> dungeon 11` | `dungeon_gate=on` |
| 副本经验倍率（`.dun [experience increasing point]`） | ✅ | `dungeon_data.py:558`（`parse_dungeon` 解析倍率）、`dungeon.py:1195-1219`（`monster_exp` 应用） | 自检 `exp rate dungeon11 = 0.7` |
| 翻牌（4 槽 + 4 秒代翻 + 免费/金卡布局） | ✅ | `game.py:5903-5980`；日志 `AUTO_FLIP` 5 次 / `select-card-info` 16 次 | |
| 结算界面 EPLP（3 种按钮 + 60s 超时回城） | ✅ | `game.py:5982-6009, 5799-5809`；日志 `EPLP_COMMAND` 29 次 | |
| 放弃副本 cmd45 | ✅ | `game.py:6022-6031`；日志 `giveup-game-ok` 39 次 | |
| 新手教程副本（10000，五间房 op29 回放 + 怪物 seq 对齐 + 自动回城） | 🟡 | `game.py:3953-4030, 4967-5091, 4149-4181`；`dungeon_mode.txt:55` `tutorial=on` + `tutorial_wait=0` | 客户端从不发 op153 位 31，靠服务端代回城；体验未验证 |
| 教程完整回放（REF_ALL=1，106 包） | 🟡 | `game.py:2812-2841, 6879-6888`；`TUT_REPLAY=1` | 调试用 |
| 疲劳消耗 | ⬜ | `03-解析文档/服务端数据接入清单.md:76` | 固定值 |
| 怪物 HP/攻防/伤害裁决 | ⬜（明确不接） | `03-解析文档/服务端数据接入清单.md:55-66` | 客户端权威，无 C→S 伤害包 |
| 组队副本 / 多人房间 / BOSS 共享 | ⬜ | 无实现（单人） | |
| 死亡之塔 / 血狱 / 异界 / 深渊等特殊玩法 | ⬜ | 无数据/无实现 | |
| 副本内复活 / 虚弱 / 药水服务端结算 | ⬜ | 药水只扣物品（`game.py:5843`） | HP 由客户端本地算 |

### 4.5 物品 / 背包 / 商店 / 金币 / 仓库 / 邮件

| 项 | 状态 | 证据 | 备注 |
|---|---|---|---|
| items.db SQLite（`inventory`、`charac_inven_expand` 两表；61B 记录 + zlib BLOB） | ✅ | `items.py:1-77, 428-575`；`items-db.md` | 当前被 PID 18036 占用 |
| 容器模型：主背包 249 / 仓库 152 / 宠物 242 / 装备 23 / 装扮 40 + 页签分区 | ✅ | `items.py:27-47, 428-475` | |
| op19 移动/穿戴/脱下（交换语义、堆叠合并、装扮拷贝、回包 flag-first、脱下 src/dst 互换） | ✅ | `game.py:3357-3545`；`items.py:1041-1153`；日志 `MOVE_ITEMSPACE` 1305 次 | 被注释的是客户端 handler 反汇编依据 |
| noti13 type=0 主背包（slot 0 金币/1 点券/2 胜点 + 物品行） | ✅ | `game.py:6131-6244`；`dungeon.py:462-553`；日志 818 次 | |
| noti14 镜像（装备/装扮/宠物总栏数据源） | ✅ | `game.py:6237-6244`；日志 528 次 | `NOTI14_MIRROR=1` |
| 商店购买 cmd21（`itemshop.lst` 货架校验、金币/背包满错误码、金币扣减） | ✅ | `game.py:3554-3611`；`shop_data.py:39-187`；日志 `BUY_ITEM` 80 次 | |
| 商店出售 cmd24（`[value]` 优先、卖率 `pricetable.tbl` 200‰、装备按耐久） | ✅ | `game.py:3860-3904`；`items.py:360-377`；日志 `SELL_ITEM` 52 次 | |
| 点券商城 cmd67（`etc/newcashshop.etc` IPG→发货/礼包内容/赠品/扣点券） | ✅ | `game.py:3753-3858`；`cashshop.py:22-141`；日志 `CERASHOP_BUY` 120 次 | |
| 点券余额 noti53 | ✅ | `game.py:3740-3751`；日志 `login-noti53`、`cerashop-cera-update` | |
| 金币（角色行 money：买/卖/任务/结算/拾取都 `_persist_progress`） | ✅ | `game.py:4225-4231, 3599-3601, 3897-3899, 5635-5637, 5793` | 无上限/负数校验 |
| 邮件存储 `mails.json`（MailStore：增/查/取、下次 id、账号箱） | ✅ | `mail_data.py:334-474`；`mails.json` 92 封历史 | |
| noti97 列表（mode=0 替换/mode=1 追加）+ noti99 角标 + 记录编码 | ✅ | `mail_data.py:475-550`；`game.py:2925-2950`；日志 `mailbox-list-noti97` 818 次 | |
| cmd99 打开邮箱（先代领→推 noti97→回 cmd99→再推列表） | ✅ | `game.py:6457-6501`；日志 `mailbox-open-reply` 68 次 | |
| cmd98 领取附件（物品/金币落库，先推背包再应答） | ✅ | `game.py:2952-3059`；日志 `MAIL_EXTRACT` 167 次 / `mail-extract-reply` ok=1 | |
| cmd144 邮件状态变更（回显 stat，stat≠2 删邮件） | ✅ | `game.py:6502-6522, 3035-3042`；日志 `letter-stat-reply` 144+ 次 | |
| 邮件附件净化（职业不符/物品不存在/增幅越界 → 拒绝或清洗，防客户端崩） | ✅ | `mail_data.py:211-332`；`server.py:289-308`；自检 `test_mail_guard` | |
| 服务端代领 `mail_auto_extract`（绕开会锁鼠标的“点领取”路径） | 🟡 | `game.py:3061-3106`；`dungeon_mode.txt:144` 当前 **off** | 点领取仍可能锁鼠标（`game.py:3061-3072` 注释） |
| 在线实时推邮件（GM 投放 → noti97 追加 + noti99） | ✅ | `game.py:7309-7333`；日志 `MAIL_DELIVER` 66 次 | |
| 离线邮件（下次进世界随 noti97 替换包收到） | ✅ | `game.py:7316-7318`；日志 `MAIL_DELIVER … offline` | |
| 仓库（容器 2）转移 | 🟡 | 数据层支持：`items.py:437/880/1109`；但登录不下发 type=2（`game.py:6176-6199` `CARGO_LIST=0`） | 半成品，无端到端验证 |
| 账号金库 UI 幻影格（客户端把 0x0b 镜像进金库） | 🟡 | `game.py:6245-6268`；`worn_skip_avatar_select=off`（当前） | 已知客户端怪癖，服务端只能过滤 |
| 物品删除 / 整理 / 修理 / 合成 / 分解 / 交易 / 租赁 / 钓鱼 | ⬜ | `game.py:1890-1911` UNIMPLEMENTED_CMD | 只打 NOT_IMPLEMENTED |
| 强化 / 增幅 / 附魔 / 打孔 / 洗练 | ⬜ | 只读展示 `upgrade/amp/enchant` 字段（`items.py:162-224`） | 无操作入口 |
| 装备耐久消耗 | ⬜ | 只存字段（`items.py:11, 245`） | |
| 金币上限 / 背包容量购买 / 仓库扩容 | ⬜ | 无实现 | |

### 4.6 任务 / 技能

| 项 | 状态 | 证据 | 备注 |
|---|---|---|---|
| 任务脚本解析（PVF quest：类型/等级/职业/前置/奖励/目标） | ✅ | `quest_data.py:220-540`；`quest_data.py:617-895` QuestCatalog | 缓存到 `runs/pvf` |
| noti21 可接任务列表（等级/职业/成长/完成集/前置/互斥） | ✅ | `game.py:5125-5144`；`quest_data.py:753-786`；日志 `quest-list-noti21` 1471 次 | |
| 服务端代接任务（史诗主线 1 个 + 普通最多 8 个，进世界/回城自动接） | ✅ | `game.py:5170-5238`；日志 `quest-accept-epic` / `QUEST auto-accept` | 客户端 UI 接取被 VMP 门控 |
| cmd33/34/35/36 处理 + 载体重映射（99/100/101/102） | 🟡 | `game.py:5383-5597, 1861-1883`；日志 `QUEST_REMAP` | 客户端不发时靠补丁/GM |
| 击杀推进任务（type2/6，通道位减 1） | ✅ | `game.py:5304-5344`；日志 `quest-kill-trigger` | |
| 通关推进任务（type1/3）+ 收集（type0）+ 拜访 NPC（meet npc） | ✅ | `game.py:5269-5302, 5354-5381, 5482-5552`；日志 `quest-clear-trigger`、`quest-item-trigger`、`quest-meet-trigger` | |
| 交任务（cmd36 应答 + 经验/金币/物品落盘 + 完成位图） | ✅ | `game.py:5554-5693`；日志 `finish-quest-ok` | |
| GM 面板接取 / 置可完成 | ✅ | `game.py:7352-7430`；`server.py:199-256`；日志 `GM_QUEST_*` | |
| 技能初始表 noti19（PVF `.chr [skill]` + `.skl`） | ✅ | `skill_data.py:60-160`；`game.py:2366-2411` | `SKILL_MODE=gen` |
| 技能学习 / SP 加点 / 技能栏保存 | ⬜ | `game.py:1905-1911`（BUY_SKILL/CHANGE_SKILLSLOT） | 日志出现 `cmd=30` 1 次、`cmd=32` 5 次 |
| 转职 / 觉醒 / 二次觉醒 | ⬜ | 无实现 | |
| 任务放弃（客户端侧不可达） | ⬜ | 注释 `game.py:5445-5448`、`dungeon_mode.txt:87-89` | 客户端本地禁止，cmd34 永不上行 |

### 4.7 GM 与运维

| 项 | 状态 | 证据 | 备注 |
|---|---|---|---|
| GM HTTP 口 7003（只绑 127.0.0.1，无鉴权） | ✅ | `server.py:172-332, 449-457`；`server.py:3-19` 文档 | 当前 PID 18036 在听 |
| `GET /gm/panel` 任务接取网页面板 | ✅ | `server.py:56-169, 196-198` | 暗色 HTML |
| `GET /gm/mails?role=` 查邮箱 | ✅ | `server.py:212-223` | |
| `POST /gm/mail` 寄邮件（角色名/role_id、item/gold/count/upgrade/amp、附件净化、在线实时推） | ✅ | `server.py:257-328`；日志 `MAIL_DELIVER` | 附件非法返回 400 + 原因 |
| `GET /gm/quests?role=` 可接列表 + 进行中（trigger/ready） | ✅ | `server.py:199-211`；`game.py:7352-7380` | |
| `POST /gm/quest` 代接 / `POST /gm/quest/ready` 置可完成（补发 cmd35） | ✅ | `server.py:235-256`；`game.py:7382-7430` | |
| gm_tool.py 命令行（list/show/gold/level/exp/fatigue/sex/job/goldmax/allclear/resetsp/add/del/move/strip/clear/quests/find/backup/coin/sp/sendmail） | ✅ | `gm_tool.py:209-711`；`GM_API_PORT=7003` `gm_tool.py:34` | 直接改 items.db/characters.json |
| gm_gui.py Tk 图形化（角色页/物品页/查找页/任务/邮件） | ✅ | `gm_gui.py:45-780` | 写库前二次确认 |
| gm_float.py 悬浮任务面板（HTTP 客户端 + 热键） | ✅ | `gm_float.py:27-231` | 依赖 7003 |
| 文件钩子 `killcmd.txt`（击杀/回城） | ✅ | `game.py:4598-4625, 4460-4516`；日志 `GM_KILL watching` | 0.2s 轮询，写完即删 |
| 文件钩子 `killhint.txt` + `killhint.txt.beat`（op422 oracle 提示/心跳） | ✅ | `game.py:4520-4596`；`killhint.txt` 8 条；`.beat` 13B | 缺 oracle 时退回启发式 |
| 文件钩子 `op19cmd.txt`（`real/gen/hex:/patch:/send:/sendcmd:/noti21/noti21ref` 调试发包） | ✅ | `game.py:4627-4737`；日志 `OP19_WATCH` 626 次 | 通用调试通道 |
| 运行时探针文件 `_probe/equip_mode.txt`、`_probe/unequip_mode.txt`、`_probe/equip_replay.txt`、`_probe/uid_force.txt` | ✅ | `game.py:3306-3315, 3457-3466, 6963-6970, 2026-2035` | 现：`full` / `4` / 空 |
| 每连接原始包落盘 `runs/game/<时间>-<长度>-op<opcode>-seq<seq>.bin` | ✅ | `game.py:7220-7223`；`runs/game/` 数万文件 | 抓包对账用 |
| 启动脚本 `run-server.ps1` / `一键启动服务端.bat` / `DNF70Launcher.exe` / `launcher/Launcher.cs` | ✅ | 各文件；`launcher.ini` | bat 会先杀 7001/7002 占用进程 |
| 端口冲突预检（避免 SO_REUSEADDR 抢绑） | ✅ | `server.py:377-394`；`netutil.py:38-46` | |
| 服务端自检 selftest.py（235 条 check：入口/登录/CHANNELINFO/副本/邮件/任务载体/商店/属性/op422/退出/重连） | ✅ | `selftest.py:64-1765`；函数见 `selftest.py:311/378/400/450/565/623/786/899/1068/1216/1278/1377/1425/1482/1545/1601/1616/1649/1666` | **本次未运行**（会起监听端口）；文档记 232/237 passed |
| 日志体系（`logs/game.log`、`entrance.log`、~90 个 `console_*.log` 实验日志） | ✅ | `logs/` 目录 | |
| 优雅关闭 / 热重载 / 配置热更新 | 🟡 | 部分文件每请求重读（`mode_file`、`_probe/*.txt`、`killcmd`） | 代码改动必须重启 |
| GM 口鉴权 / 远程访问控制 | 🟡 | `server.py:176-177` 注释“只绑 127.0.0.1，不要暴露到局域网（无鉴权）” | 有风险但符合单机定位 |
| 数据备份链（items.db.bak-* / characters.json.bak-*） | ✅ | `02-模拟服务端/` 下 20+ 备份文件；`07-当前配置/模拟服-启动配置与状态.md:43-53` | 回滚方法有文档 |

### 4.8 模式开关与环境变量

#### 4.8.1 五个 mode 文件

| 文件 | 当前值 | 含义 | 读取点 |
|---|---|---|---|
| `dungeon_mode.txt` | 42 个键（见 4.8.2） | 副本/邮件/外观/任务/回城等全部行为开关 | `server.py:417` → `dungeon.py:1726-2140` |
| `init_mode.txt` | `zero` | 450B 全零 CHANNELINFO body（G7 编码）；另有探针形态 `put:/ramp1/ramp/fill/notice:/fix/struct/one/jitter:` 与追加 noti1 的 `znotice:<cmd>:<noti>` | `game.py:309-471`、`1934-1953` |
| `roster_mode.txt` | `a5g7` | 角色列表下发形态：`a5g7`=真服顺序（cmd8 ack→noti53→noti2→noti187）；历史/实验值 `bf/aes/plain/raw/a5/a5cmd/a5id1/a12/s4a12/cmd2/cmd8/pre8/opsweep/tail*` 等；支持 `+毫秒` 后缀延迟 | `game.py:2107-2115`、`945-1568`、`7056-7130` |
| `channelinfo_mode.txt` | `ref` | 建连首包形态：`ref`=71B 真服体；`5382`=465B 零体；`2013`=405B；`realchan`=435B；`none`=不发 | `game.py:179-202`、`228-471` |
| `sweep_mode.txt` | `off` | `on` = 发 `GATE_SWEEP_OPS`（72 个安全桩 opcode）探门控映射 | `game.py:1956-1963`、`7132-7153` |

> 另有 `a12key.txt`（内容 `x`，存在即启用入口服固定密钥 `0x30..0x4F`，`entrance.py:69-71`）、`client-dir.txt`（客户端目录指针，`server.py:41-53`）、`session_key.bin`（32B 会话密钥）、`launcher.ini`（启动器配置）。

#### 4.8.2 `dungeon_mode.txt` 生效键（当前文件，共 42 项）

| 键 | 当前值 | 含义 | 行号 |
|---|---|---|---|
| （首行） | `on` | 总开关 | 1 |
| force | off | 强制副本号 | 2 |
| order | 3,28,29 | op16 后包序（不含 16 → 不回 cmd16） | 3 |
| gap | 0 | 包间隔 ms | 4 |
| n28 | 0 | noti28 完整性校验 | 5 |
| spawn | 1 | 是否刷怪 | 6 |
| n30 | delay | noti30 触发时机（1c/297/both/delay） | 10 |
| n30delay | 1500 | delay 模式毫秒 | 14 |
| idlesweep | off | 空闲自动清房 | 17 |
| die422 | nearest | op422 目标策略（nearest/first/last/top/batch） | 29 |
| stats | real | 属性块来源（real/fixed） | 36 |
| dungeon_gate | on | 进图等级门槛 | 40 |
| stage2 | off | op236 stage2 补发包 | 43 |
| watchdog | 0 | 载入看门狗秒数 | 44 |
| tutorial | on | 新手教程副本流程 | 55 |
| tutorial_wait | 0 | 教程后自动回城秒数（0=关） | 57 |
| town_village | 1 | 落点城镇（1=赛丽亚旅馆） | 58 |
| town_area | 1 | 落点区域 | 61 |
| n19 | on | noti19 技能表 | 64 |
| meet_radius | 130 | `[meet npc]` 判定半径 px | 67 |
| inv | on | 登录发背包物品 | 74 |
| n13_worn | on | 登录补 noti13 0x0b | 85 |
| quest_auto_normal | off | 自动接普通任务 | 90 |
| equip_refresh | on | 穿戴后重发 noti2 装备段 | 97 |
| select_reconnect | off | cmd7 后断开重连 | 102 |
| select_reinit | off | cmd7 后同连接补 init | 110 |
| recovery_kick | off | op181 恢复模式踢断 | 116 |
| exit_selfclose | on | op3 只应答等客户端关连接 | 117 |
| mail | on | 进世界发邮箱 | 121 |
| sets_maxcat | 4 | cmd4 任务位图档号上限（只保留 category<4） | 129 |
| n13_delay | 0 | 带物品 noti13 延迟秒 | 136 |
| n29count | -1 | 强制 noti29 怪物数（-1=PVF） | 137 |
| tut33 | off | 教程 0x1c 后补 noti33 | 138 |
| tut_return | on | 教学通关发回城包 | 139 |
| mail_refresh | on | 领取后刷背包列表 | 141 |
| mail_extract_list | off | 领取后补 noti97 整表 | 142 |
| mail_auto_extract | off | 开箱即服务端代领 | 144 |
| mail_extract_order | ref | 领取顺序（ref=先背包再应答） | 145 |
| mail_extract_stat | off | 领取后补 cmd144 | 147 |
| avatar_refresh | on | 换装补 0x0b 刷模型 | 149 |
| worn_skip_avatar_select | off | 0x0b 过滤多款式装扮 | 150 |
| n2own_compact | off | 登录补真服 113B 紧凑实体 | 152 |

> 解析器还支持别名与更多键（`DungeonConfig` 默认值表 `dungeon.py:1729-1852`，56 个可解析键/别名）：`area/send_area、bootstrap、startgame、reply16、guide、n13、noti13、world_pack、n13_delay、select_reinit、n27/n27len、map/map_override、drop_scale、oracle_gate、tutorial_wait` 等；`07-当前配置\dungeon_mode.txt` 与 `02-模拟服务端\dungeon_mode.txt` **不是同一份**（SHA 分别 `ccd7d653…` / `a734e805…`），服务端实际读的是 `02-模拟服务端\dungeon_mode.txt`（`server.py:417`）。

#### 4.8.3 `os.environ` 开关清单（66 个）

> 默认值取自代码里的 `os.environ.get(..., 默认)`；“—”= 未给默认（只在显式设置时生效）。位置列为主要读取点。

| # | 变量 | 默认 | 作用 | 位置 |
|---|---|---|---|---|
| 1 | `AVATAR_LIST_EVERY` | 0 | 每次选角都重发 noti13 type=1（否则去重） | game.py:6159 |
| 2 | `AVATAR_REFRESH` | — | 覆盖 `avatar_refresh` 配置 | game.py:3522 |
| 3 | `AVATAR_ROW60` | 1 | noti13 type=1 行补到 60B | dungeon.py:526 |
| 4 | `AVATAR_ROW60_LEN` | 30 | 补零长度 | dungeon.py:527 |
| 5 | `AVATAR_TEST` | 0 | >0 才发 type=1，值=最多行数 | game.py:6158 |
| 6 | `AVATAR_WEAR_COPY` | 1 | 装扮穿脱=拷贝语义（0=容器 1 内换槽） | items.py:86 |
| 7 | `AVATAR_WEAR_IN_AVATAR` | 1 | 单份模型回落开关 | items.py:97 |
| 8 | `AVATAR_WORN_LIST` | 0 | 补发 noti13 type=4 装扮穿戴列表 | game.py:6312 |
| 9 | `AVATAR_WORN_TYPE` | 0 | 把 0~8 槽装扮改到 listType=n 单独发 | game.py:6271 |
| 10 | `BAG_REFRESH` | — | 穿脱后补发主背包 | game.py:3505 |
| 11 | `BAG_REFRESH_AFTER_MOVE` | 0 | 换装后补发背包 | game.py:3430 |
| 12 | `CARGO_CAPACITY` | 0 | 金库容量（type=2 头） | game.py:6197 |
| 13 | `CARGO_LIST` | 0 | 是否发 noti13 type=2 金库列表 | game.py:6183 |
| 14 | `CHANNELINFO_AGAIN` | — | 登录后再补一条 noti1 | game.py:6343 |
| 15 | `CHANNELINFO_IP` | — | 71B CHANNELINFO 里的中继 IP | game.py:6345, 7162 |
| 16 | `CHANNELINFO_MODE` | — | 覆盖首包形态（ref/5382/2013/…） | game.py:190 |
| 17 | `CHANNELINFO_REF71` | — | 用 71B 真服首包 | game.py:7158 |
| 18 | `DNF_FAKE_USER` | — | noti24 里附加一个假玩家 | dungeon.py:386 |
| 19 | `DNF_N29_MIN` | — | noti29 最小体（怪物数=0）实验 | dungeon.py:326 |
| 20 | `EQUIP_REPLAY` | — | 1=登录后回放穿戴动作刷装备栏 | game.py:2329 |
| 21 | `EVENT_INFO_OFF` | 0 | 1=不发 noti120 | game.py:2725 |
| 22 | `EXP_SYNC_DELAY` | 60 | 进世界后补 noti37 的延时秒 | game.py:2738 |
| 23 | `LATE_EQUIP_REFRESH` | 1 | 登录后 0.7s 再补一次 noti2 | game.py:6960 |
| 24 | `LOGIN_CIPHER` | — | 登录应答加密方式（g7/aes） | game.py:516 |
| 25 | `LOGIN_REF` | — | 1=真服 56B 登录体 | game.py:486 |
| 26 | `N13_AVATAR_EXTENDED` | 1 | type=1 行 extended=0xFFFFFFFF（0 回退 0） | dungeon.py:538 |
| 27 | `N2_EQUIP_DELTA` | 1 | 换装发增量（0=全量） | game.py:1693 |
| 28 | `N2_EQUIP_MAXSLOT` | 10 | noti2 装备段最大槽 | game.py:877 |
| 29 | `N2_EQUIP_MIN_SLOT` | 0 | noti2 装备段最小槽（9=模型 B） | game.py:1686 |
| 30 | `N2_SELECT_RESEND` | 空 | 选角/进世界后按毫秒列表补发 noti2，如 `1200,3000` | game.py:3138 |
| 31 | `NOTI13_WORN_EMPTY` | — | 1=0x0b 发空表 | dungeon.py:576 |
| 32 | `NOTI13_WORN_TYPE` | 11 | 0x0b 改 listType（11=0x0B） | dungeon.py:579 |
| 33 | `NOTI14_MIRROR` | 1 | 用 op14 镜像物品列表 | game.py:6237 |
| 34 | `NOTI24_STATE` | 3 | noti24 行 state 字节 | dungeon.py:382 |
| 35 | `NOTI2_EXP` | 空 | 实验：`none/armor/slot:N` 裁装备段 | dungeon.py:974 |
| 36 | `NOTI2_LAYOUT` | count | noti2 头部 count 字段（nocount 回退） | dungeon.py:960 |
| 37 | `NOTI2_REPLAY_FILE` | 空 | 直接回放抓包 noti2 body | game.py:2239 |
| 38 | `NOTI2_TAIL_MODE` | ref | noti2 尾部模板（legacy 回退） | dungeon.py:921 |
| 39 | `NOTI2_TOWN_RESEND` | — | 1=进世界 3s 后补发自己实体 | game.py:2883 |
| 40 | `NOTI2_ZLIB` | 1 | op2 body 做 zlib(level0)(g7) | game.py:2249 |
| 41 | `REF_ALL` | 0 | 1=教程全量回放 106 包 | game.py:6879 |
| 42 | `REF_ALL_GAP` | 0.012 | 回放包间隔秒 | game.py:2826 |
| 43 | `REF_BATCH` | 1 | 登录批次补发真服抓包 opcode | game.py:2792 |
| 44 | `REF_INIT_PAD` | 0 | 71B init 补零到指定长度（结论：不要填） | game.py:271 |
| 45 | `REF_INIT_ZERO` | — | 把 init 指定偏移 u32 清零（探针） | game.py:258 |
| 46 | `RELAY_IP` | — | 登录应答里的中继 IP | game.py:514 |
| 47 | `RELAY_PORT` | 7200 | 登录应答里的中继端口 | game.py:513 |
| 48 | `ROSTER_ACK8` | 1 | a5g7 模式先回 cmd8 ack | game.py:7104 |
| 49 | `ROSTER_EQUIPS` | 1 | 选角列表带装备段（0=关） | game.py:586 |
| 50 | `ROSTER_OP187` | 1 | 列表后补 noti187 | game.py:7115 |
| 51 | `ROSTER_UID_INDEX` | 0 | 1=用列表下标当 uniqueId | game.py:6819 |
| 52 | `SELECT_REPLY_MODE` | ref | 选角应答体（ref/force/其它=generated） | game.py:6850 |
| 53 | `SKILL_MODE` | gen | noti19 生成方式（gen/ref/none） | game.py:2383 |
| 54 | `TOWN_NOTI3` | 1 | 进城补 noti3 用户状态 | game.py:2708 |
| 55 | `TUTORIAL_AREA_NOTI23` | 0 | 1=教程副本补 area=255 noti23 | game.py:2653 |
| 56 | `TUT_HP` | 1 | 教程补 noti2 subtype1（HP/MP 头） | game.py:6418 |
| 57 | `TUT_NO_MONSTERS` | 0 | 教程房间怪物数=0（验死因） | game.py:170 |
| 58 | `TUT_NPC` | 1 | 教程 noti2 引导 NPC | game.py:4101 |
| 59 | `TUT_REPLAY` | 1 | 教程回放真服包序 | game.py:6396 |
| 60 | `TUT_ROOM0_HEX` | — | 覆盖教程第 1 间 op29 | game.py:3988 |
| 61 | `WORN13` | 0 | 1=登录发 noti13 0x0b | game.py:2284 |
| 62 | `WORN_CURRENCY_ROWS` | 1 | 0x0b 前加 3 条货币伪行 | game.py:6287 |
| 63 | `WORN_IMMEDIATE` | 1 | 登录立即发 0x0b（配合 WORN13） | game.py:6278 |
| 64 | `WORN_LIST_EVERY` | 0 | 1=每次重发 0x0b（默认去重） | game.py:2289 |
| 65 | `ZLIB_LEVEL` | 0 | 下行 zlib 级别（真服=0） | crypto.py:203 |
| 66 | `EXP_SOURCE` | — | 自检专用：经验来源 | selftest.py:1637 |

> 另：`_probe/` 探针脚本里还有 2 个（`DROP_199`、`REPLACE_INIT`，`_probe/official_20261106/gproxy3.py:21-22`），不计入服务端。

---

## 5. 未实现 / 半成品（按影响排序）

| # | 项 | 状态 | 证据 | 说明 |
|---|---|---|---|---|
| 1 | op421 / op423 载荷（Sanicova 反外挂/周期上报） | ⬜ | `logs/game.log` 当前会话每约 25 s 一条 `UNKNOWN_OP opcode=421/423`；`03-解析文档/服务端数据接入清单.md:79` | 只有 op422 的信封被 383 条样本证实，421/423 布局未证；现在只解外层 AES 并记录，不回应 |
| 2 | 社交与多人：聊天（cmd17）、私聊、组队（cmd12/13/14）、交易（cmd26）、PVP、组队副本 | ⬜ | `game.py:1890-1911`；无对应 opcode 分支 | noti24/noti2 队伍段只填自己；没有多客户端同步验证 |
| 3 | 战斗数值裁决 / 怪物 HP 攻防 / 伤害管线 | ⬜（明确不接） | `03-解析文档/服务端数据接入清单.md:55-66` | 客户端无 C→S 伤害包；服务端只“代杀 + 补 noti38/经验” |
| 4 | 技能学习 / SP 加点 / 技能栏保存 / 转职觉醒 | ⬜ | `game.py:1905-1911`；日志 `NOT_IMPLEMENTED cmd=30/32` | 只发初始技能表（noti19） |
| 5 | 物品成长：强化 / 增幅 / 附魔 / 打孔 / 修理 / 合成 / 分解 / 租赁 / 整理 / 删除 / 钓鱼 | ⬜ | `game.py:1890-1911`；字段只读 | 能力字段（upgrade/amp/enchant/durability）能下发，不能操作 |
| 6 | 仓库（cargo）UI/转移 | 🟡 | `items.py:32/437/880/1109`；`game.py:6176-6199`（`CARGO_LIST=0`） | 数据层有 152 槽 + 容量，但登录不下发 type=2、无端到端验证 |
| 7 | 二次选角/会话恢复卡 Loading | 🟡 | `game.py:2501-2572`；`dungeon_mode.txt:102/110/116` 三实验全 off；`_tmp/reselect-revert.md` | 三个方案（断开重连 / 补 init / kick）均被证伪，现保持旧行为 |
| 8 | 装扮外观模型（模型 A/B/C 之争） | 🟡 | `07-当前配置/模拟服-启动配置与状态.md:83-86`；`_tmp/avatar-model.md`、`_tmp/avatar-slots.md` | “拥有 + 穿戴两份”已实现，但用户侧未验证；重选后穿戴回退未解 |
| 9 | 邮件“点领取”锁鼠标 | 🟡 | `game.py:3061-3072`；`dungeon_mode.txt:144` `mail_auto_extract=off` | 客户端 UI 输入模态不恢复，服务端补包补不好；默认改为自动代领（当前配置反而是手动） |
| 10 | 疲劳消耗 / 怪物经验基数 / 进图扣材料 | 🟡 | `03-解析文档/服务端数据接入清单.md:75-78` | 疲劳固定 187/188/1；怪物经验基数 `5+level*2` 回退；`[required item]` 只记日志不拦截 |
| 11 | 账号金库幻影格 / 0x0b 镜像污染 | 🟡 | `game.py:6245-6268`；`worn_skip_avatar_select=off`（当前） | 客户端把 0x0b 镜像进金库且不清空，只能靠过滤/少发规避 |
| 12 | 装备栏 9 格 / 金库 1 格提前解锁 | 🟡 | `07-当前配置/模拟服-启动配置与状态.md:86-87` | 客户端 UI 缓存 + 字段错位，未定案 |
| 13 | op422 读不出 seq | 🟡 | `03-解析文档/op422-判决报告.md`；`game.py:4292-4441` | 靠客户端 oracle 明文坐标精确击杀（实测 hint 命中率高），无 oracle 时用 nearest 会误杀 |
| 14 | op46 GET_ITEM 客户端几乎不发 | 🟡 | `game.py:4908`；全日志上行 op46 仅 1 次 | 已实现但客户端不用；靠 3s 后自动拾取兜底 |
| 15 | op397（0x18D）无 handler | ⬜ | `game.py:6588-6593` | 只记日志不回包（回包会被当未知包丢弃） |
| 16 | 客户端门控导致 cmd33~36 上行不可达 | 🟡 | `game.py:1854-1883`；`_probe/quest_remap.py` | 不打客户端补丁时必须服务端代接/代交；GM 面板是兜底 |
| 17 | 单人模式下的“多人副本/组队头像/队伍状态” | 🟡 | `dungeon.py:730-793` | noti2 subtype1 只发自己一队，属占位 |
| 18 | 死亡 / 虚弱 / 复活流程 | ⬜ | 无 handler；仅 op220 免费复活币 | |
| 19 | 账号/多角色槽位限制 | 🟡 | `game.py:924-943`（create 的槽位错误码） | 建角上限/名字校验有，账号体系无 |
| 20 | 服务器热重载 / 优雅关闭 / 多实例协调 | ⬜ | 无实现 | 端口冲突预检只做提示 |
| 21 | Sanicova 反外挂握手 | ⬜ | `03-解析文档/服务端数据接入清单.md:80` | 无协议样本 |
| 22 | 客户端渲染/动画（`.ani` 9.9% 缺口） | ⬜（服务端范围外） | `03-解析文档/status-report.md:87-111` | 属客户端 VMP 问题，非服务端功能 |

---

## 6. 统计口径与校验方法

1. **上行 opcode 数**：正则 `^\s*(?:el)?if op == (0x…|\d+)` 扫描 `game.py` 的 `handle_opcode` 区间（第 6,320 行到 `_roster_after` 之前），共 46 个不同数字；另加 `QUEST_CARRIERS` 的 100/101/102（99 与邮箱共用）。可用 `Select-String -Path dnf\game.py -Pattern "op == "` 复核。
2. **下行 opcode 数**：扫描 `send_noti(N`、`build_game_packet(kind, N`、`_send_dungeon_body(N` 得到 53 个数字；再并 `reference_packets.REF_LOGIN_SEQUENCE`（20 个，其中 15 个为新增）与 `ref_tutorial.REF_TUTORIAL_SEQUENCE`（44 个，其中仅 130 为新增）→ 69。`logs/game.log` 的 `SENT … opcode=` 直方图实测 66 个（= 69 − 未触发的 16/49/50/118/295 + `sweep_mode` 探针通道的 9/12）。
3. **os.environ 数**：正则 `os\.environ(\.get\(|\[)['"]NAME` 扫描 `02-模拟服务端/**/*.py`（排除 `_probe/`、`_tmp/`、`__pycache__`）→ 66；全目录 68。
4. **日志对账**：`logs/game.log` 行格式为 `<时间> <标签> …`；`SENT session=<id> <label> bytes=<n> opcode=<op>` 可用于下行；`FRAME session=… class=… opcode=…` 是上行；`PLAIN`/`UNKNOWN_OP`/`HANDLER_ERROR` 可定位异常。
5. **未验证项标注**：凡只有代码、没有日志/自检证据的行，一律标 🟡 并在备注写“未验证”。

### 6.1 日志里能直接对账的“跑通证据”（本次实测计数）

| 功能 | 日志标签 | 次数 |
|---|---|---|
| 入口服握手 | `logs/entrance.log` `SENT opcode=12/6/10/18` | 各 666 次（666 个会话） |
| 登录/进世界 | `login`、`enter-world-complete` | 625 / 683 |
| 选角 | `select-character` | 829 |
| 角色列表 | `character-list … roles=` | 数十次（roles 5~20） |
| 背包/装备 | `item-list-noti13 type=` | 3,736（含 0x0b 604、type1 802、type7 810） |
| 移动/穿脱 | `move-itemspace-reply`（含 swapped 184） | 1,104 |
| 商店买/卖 | `buy-item-reply` / `sell-item-reply` | 37 / 25 |
| 点券商城 | `cerashop-buy-reply` / `CERASHOP_BUY` | 120 |
| 邮件 | `mailbox-list-noti97` / `mail-extract-reply` / `mail-alarm-noti99` | 818 / 上百 / 179 |
| 副本 | `SELECT_DUNGEON index=` / `dungeon-info-noti28` / `start-map-noti29` | 148 / 148 / 92+ |
| 载入 | `MAP_STAGE op236 stage=` / `finish-loading-noti30` | 3,087 / 168+（-forced 168） |
| 战斗 | `DIE422`（含 hint 精确击杀 522）/ `die-monster-noti38` | 1,407 |
| 经验 | `kill-exp-noti37` / `exp-sync-noti37` | 375+ / 428 |
| 结算 | `clear-reward-noti35` / `clear-dungeon-noti31` | 20 / 20 |
| 任务 | `quest-list-noti21` / `quest-kill-trigger` / `finish-quest-ok` | 1,471 / 若干 / 若干 |
| 技能 | `skill-info-noti19` | 797 |
| 回城 | `RETURN_TOWN` / `return-town-noti23` | 72 |
| 免费复活币 | `free-coin-claim-reply` | 14 |
| GM 击杀/调试 | `GM_KILL` / `OP19_WATCH` / `MAIL_DELIVER` | 666 / 626 / 66 |
| 异常 | `HANDLER_ERROR` / `SEND_FAIL` | 48 / 2 |

---

## 7. 附注：对账时容易踩的坑

1. **游戏 opcode 数字空间分 noti/cmd 两张表**：同一个数字在两类包里含义不同（如 1/2/3/5/19/21/24/33~36/40/46/47/53/99/136/187/220/235 都双关）。看日志时以 `class`/`kind` 区分。
2. **`dungeon_mode.txt` 有两份且不一致**：`02-模拟服务端/`（服务端实际读取）与 `07-当前配置/`（归档快照），SHA 不同。核对当前行为必须看前者。
3. **大量行为受“环境变量”覆盖**（66 个），启动脚本 `07-当前配置/模拟服-启动配置与状态.md:11-20` 里那一组 env 才是当前线上形态（如 `WORN13=0`、`AVATAR_TEST=20`、`AVATAR_REFRESH=0`、`CARGO_LIST=1`）。
4. **`_ref_all` / `REF_ALL=1` 时**多个 handler 直接 return（op15/16/40/236），此时“已处理”的 opcode 实际不产生自建包，全由回放线程发包。
5. **`HANDLER_ERROR` 是历史日志**（2026-11-12：`STARTER_WEAPONS` NameError ×2、op19 `IndexError` ×数十），当前版本已修；对账时按时间过滤。
6. **当前在线会话（session=71072）仍在刷 `UNKNOWN_OP opcode=421/423`**，说明这两个周期包确实是实时的未实现点，不是历史遗留。
