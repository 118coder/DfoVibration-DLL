> **研究证据（2026-12-23 审计标注）**：本文记录服务端源码与 op115 决策，不是 DLL 当前状态；当前实现见 [技术文档_90CNX_全量_20261223.md](../技术文档_90CNX_全量_20261223.md)。

# 90CNX 服务端（ServerS5A3-master）线索挖掘

> 2026-12-04 ｜ 来源：`ServerS5A3-master`（Go + Docs，429 份 md）｜ 只读源码，未运行 IDA（除文末一条串行复核）、未改动服务端任何文件
> 配套：`DfoVibration_90CNX\研究文档\通知表_完整还原.json`（1010 注册 / 765 编号）

## 零、一句话结论

**服务端不发任何打击感数据。** 全库搜 `震屏/镜头/抖动/shake/camera` 只剩三处无关命中（回城镜头、网络 handshake、剧情 CMT 台词）；搜 `连击/背击/破招/评分` 只有公会排名和任务计数，没有一条战斗表现通知。
→ 震动只能挂客户端本地表现函数，等服务端通知这条路从根上就是死的。与 A12、95CN 的结论完全一致。

服务端真正的价值是三样：**接收门机制**（解释"包发了但客户端不理"）、**方向表**（同号双向不同义）、**op115 完整证据链**（技术已核透，但产品上决定不接，见 §3.2）。

---

## 一、接收门位图机制（最高实用价值）

这套机制解释了"为什么服务端发了包，客户端 yet 不处理"——**注册表里有 handler 不代表包能进来，还要过接收门**。

### 1.1 门函数（实证）

| 项 | 值 | 证据 |
|---|---|---|
| 原入口 | `0x376E6C0`（头 6 字节 `jmp 0x6E83610`，位于 .rebuild 段） | `Docs/D33_SORT_LOCK_20261014.md:98` |
| 门函数 | `0x6E83610` | 同上、`CLIENT_RECEIVERS_V129_20261018.md:20` |
| 位图 | `0x6E92300`（按 u16 编号 bit 查询） | 同上 |
| 最大编号 | `0x5C2` = 1474（`cmp eax,0x5c2; ja→0`） | `D33_SORT_LOCK:98` |

门函数原文（`D33_SORT_LOCK:98`）：
```
movzx eax,[esp+4]; cmp eax,0x5c2; ja→0; bt dword ptr [0x6E92300],eax; setb al; movzx eax,al; ret 4
```

### 1.2 收包 → 分派链（实证）

```
接收入口 0x25239A0
  ├─ 02523a05 movzx ecx, word ptr [edi+1]     ; opcode 从报头 +1 取 u16
  ├─ 02523a13 call 0x376E6C0                  ; → 接收门 0x6E83610
  ├─ 02523c8a mov al,[ebp-0x5d] / 02523c94 cmp al,1 / 02523c96 jne 0x2523F47
  │     0x2523F47 只 mov eax,1 返回 —— 不分派也不报错（静默丢弃）
  └─ 02523c9c movzx ecx, byte ptr [edi]        ; [edi]=class
         class0 → 0x2523E95：02523f08 movzx eax,[edi+1] → 查全局表 0x57BD2A0 → 0x251E340 派发
         class1 → 0x2523CF6：命令路径
```
证据：`Docs/D33_SORT_LOCK_20261014.md:97,100,101,103`

**关键**：门判定在 class 分支**之前**，所以 class0 通知和 class1 命令同受一张位图控制（`D33_SORT_LOCK:103`）。

### 1.3 注册表体系（实证，多版本）

| 类别 | 注册器/工厂 | 全局表 | 证据 |
|---|---|---|---|
| class0（NOTI） | `0x251E340` 入口，`0x25244a0` 工厂，初始化 `0x2524320` 接入 `0x2001f60` 等 | `0x57BD2A0` | `STORY_PAUSE_GATE_20261017.md:21`、`D33_SORT_LOCK:101` |
| class1（CMD/ACK） | wrapper `0x251e1c0`，工厂 `0x2524210` | `0x56A3064` | `DESPAIR_RESULT_BUTTONS:9`、`COMPLETED_TOWN_OP42_ACK:20` |
| class0 另一注册器 | `0x251e280` | — | `GUILD_SEARCH.md:29`、`DESPAIR_SETTLEMENT:14` |
| ACK 分发 | `0x251e1e0` 取 handler，`0x251e260..26c` 传 opcode/结果/错误/上下文 | — | `D33_STACKABLE_ACTION_ACK:8` |

> 这套 `6A 00 | 68 handler | 6A/68 id | 8B CE | E8 call` 的批量注册片段，正是我们 `noti_full.py` 扫描器的理论基础。

### 1.4 版本演进（**地址不可跨版混用**）

| 版本 | EXE SHA256（前 12） | 准入改动 | 证据 |
|---|---|---|---|
| v128 | `ea2f7639…` / 111808512 B / 23 节 | 基线，19 处注册 | `CLIENT_RECEIVERS_V129:4-7,20` |
| v129 | `37b230cd…` | 开放 169/182–189/195/334 共 11 位；改 5 个字节 + PE checksum | 同上 `:10-18` |
| v130 | `6e1dce90…` / 111812608 B | 新增 RX 节 `.clsgate` VA `0x6ea1000`，72B 适配器；class0 1483–1491、class1 658/668/820/889 | `CLIENT_CLASS_GATES_V130:4-14` |
| v136 | `22ec56fe…` | 适配器 72B→217B，开放 class0/1239 字体列表 | `CLIENT_DAMAGE_FONT_ADMISSION_V136:5-7` |
| v141 | `26abf551…` | 继承上述全部；用户实机确认字体可见 | 同上 `:9-11` |
| v143 | `1ea94c7d…` | — | `CLIENT_ONLINE_REWARD_561_V143:7`、`FIENDWAR_STAGE:7` |
| v150 | `f781c423…` | 角色死亡 op40 构造器 `0x2771A62`/`0x2771B02`/`0x2771F95`，另一路 `0x2D70011` | `DEATH_ZERO_TAIL_COMPAT:5` |
| v151 | — | 659/660 注册 `0x15707D3→0x15705F0`、`0x15707EB→0x156D500` | `D09_ANTON_PHASE0_CARDS:37` |
| 累计 | `534b5ef1…` | op29→`0x1ff8d80`@`0x2001f81`；op387→`0x1ffbbd0`@`0x20025ae` | `START_MAP_EXTRA_TAIL_CORRECTION:7` |

生成器：`scripts/client/patch_receivers_v128.py`、`patch_class_gates_v129.py`；测试用 Unicorn 穷举全部 65536 个 u16 编号 × class。

---

## 二、方向表：同号双向不同义（**踩过的坑**）

`go-server/internal/modules/dnf/dnfenum/cmdpacket_directional.go` 全文只有 3 条，但每条都是坑：

| 编号 | S→C（我们关心的方向） | C→S（同名枚举含义） | 证据 |
|---|---|---|---|
| 3 | `NotifyUserState` | `Exit` | `:5-7` |
| **38** | **`NotifyDieMonster`** | **`UseSkill`** | `:9-12` |
| **115 (0x73)** | **`NotifyBossDieCheck`**（tutorial/Boss completion） | `TraceError` | `:14-17` |

生成表 `cmdpacket.go` 里 `CmdPacketBossDieCheck = 117`（`:126`）是 **C→S**，别拿它当 NOTI 号。
→ 与 A12 的发现（C→S `DIE_MONSTER=42`、S→C `=38`）是同一个规律：**通知号稳定，命令号漂移，且同号在两方向复用**。

战斗反馈相关 C→S 编号（`cmdpacket.go`，仅列有明确语义的）：
`38 UseSkill` / `39 DieMonster` / `40 DieCharacter` / `55 DiePVPCharacter` / `69 ScoreScrollState` / `92 DieWarroomCharacter` / `106 WorldCupHitCount` / `117 BossDieCheck` / `138 AlldieMonster` / `144 DieAiCharacter` / `147 DieAssaultPlayer` / `180 SdcDamageCheck` / `255 DieBloodMonster` / `383 DieLabyrinthMonster` / `411 PVPMissionCombo` / `583 RequestComboScore` / `604 UserRankCombo` / `734 DungeonDamageInfo` / `735 AnalysisDungeonDamageInfo` / `877 PVPMissionComboDamageRate` / `929 KillPlayerLog`

——全是**上报/统计**，没有一条是"下发给客户端让它震"。再次印证第零节。

---

## 三、死亡链包体格式（实证）

### 3.1 op38 DIE_MONSTER（S→C，class0）

源码原文 `dungeon_death_response.go:79-83`：
```go
// Current NoPack class-0/op38 reads:
// u16 target key, u8 drop count,
// count * (u32 + raw[0x77] + u16 + owner u16),
// then u8 post flag, u8 mode, u8 progression, u8 optional-room flag.
// The zero-drop form remains the canonical seven-byte body.
```

| 字段 | 宽度 | 源码行 |
|---|---|---|
| target key | u16 | `:85` |
| drop count | u8 | `:86` |
| 每条：SceneObjectKey | u32 | `:88` |
| 每条：item raw | 119 B | `:89` |
| 每条：UnknownTailSentinel | u16 | `:90` |
| 每条：OwnerActorObjectKey | u16 | `:91` |
| post flag | u8（0） | `:93` |
| mode | u8（0） | `:94` |
| progression | u8（0xFF） | `:95` |
| optional-room flag | u8（0 或 1 + X/Y 各 u8） | `:96-102` |

零掉落 **7 B**；每条掉落 **127 B**（`currentDungeonDeathDropWireSize = 4 + 119 + 2 + 2`，`:28`）。
客户端读器 `sub_1D4E680`（`dungeon_death_response.go:31` 注释）——与 90CN 通知表独立扫描结果 `0x01D4E680` 一致。

### 3.2 op115 BOSS_DIE_CHECK（S→C，class0）—— 已评估，**决定不接**

`dungeon_boss_die_state.go:252-258`：
```go
func buildCurrentDungeonBossDieCheckResponse(targetObjectKey uint16) []byte {
    body := make([]byte, 4)          // currentDungeonBossDieCheckResponseSize = 4 (:13)
    body[0] = 1
    body[1] = 1
    binary.LittleEndian.PutUint16(body[2:4], targetObjectKey)
    return body
}
```

发送时机：`dungeon_boss_die_settlement.go:177-200`，在最终 CMT 完成、结算落库之后发 op115，随后发**无包体**的 op31（`:211` 日志串 `op117_op115_bodyless_op31`）。注意 "bodyless" 修饰的是 op31，不是 op115。

**客户端侧串行复核（本次唯一一次反汇编，未并发）**：`0x01FF0040`（我们扫出的 0x73 handler）开头：
```
01FF006B  push 1 ; lea eax,[ebp-0Dh] ; ... call 0x37E82E0     ← 读 u8 → 检查 ==1  ↔ body[0]
01FF0082  push 1 ; lea ecx,[ebp-0Eh] ; ... call 0x37E82E0     ← 读 u8 → 检查 ==1  ↔ body[1]
01FF008E  mov dword ptr [ebp-14h], 0FFFFh                      ← u16 缺省 0xFFFF
01FF009A  lea edx,[ebp-14h] ; call 0x37E8350                   ← 读 u16 ↔ body[2:4]
```
**四个字段逐一对齐，零偏移、零猜测。** 读原语 `0x37E82E0`(u8) / `0x37E8350`(u16)，与 CF-006~009 那组写原语 `0x0374F390/3C0/3F0/420` 同属一个体系。

三版 0x73 handler（来自完整通知表，全部标准 SEH 序言 `55 8B EC 6A FF 68 … 64 A1`）：
| 版本 | handler |
|---|---|
| 90CN | `0x01D3F4D0` |
| 90CNX | `0x01FF0040` |
| 95CN | `0x02384CF0` |

→ **决策（2026-12-04，用户拍板）：不接。**
> Boss 死亡与怪物死亡是同一件事，op38(`DIE_MONSTER`) 已覆盖；再接 op115 只会让同一次击杀震两遍。
> 证据链是完整的，问题不在技术上，在产品上不需要。三版 `vib_protocol.h` 已写入决策注释，
> 通道 17 枚举保留兼容宿主，不新增发送点，DLL 二进制不变。

### 3.3 角色死亡 op40（C→S，非怪物）

`DEATH_ZERO_TAIL_COMPAT:5`：v150 客户端接受 `x:u16,y:u16` 或恰好追加 `zero:u16` 的 6B 请求，非零尾/短/长包均拒绝。构造器地址见版本表。

---

## 四、注册点 → handler 总表（文档实证，带版本）

全库 56 条"两个以上 VA + 注册/绑定/→"的候选行，剔除无 handler 的纯流程行后：

| 编号/类别 | 注册点 VA | handler / 目标 VA | 客户端版本 | 出处 |
|---|---|---|---|---|
| C→S 39（怪物死亡） | — | `0x02758B10`（函数内片段，入口未定） | `2af985b6…` / 111734784 B | `CLIENT_FUNCTION_INDEX.md:28,42-45` |
| C→S 978 | `0x01FE86C1` | `0x01FD4B00` | 同上 | `:30,50` |
| NOTI 947 | `0x020469B4` | `0x0203AE60` | 同上 | `:31,50` |
| NOTI 1371 | `0x02032A7E` | `0x0201FE50` | 同上 | `:32,56` |
| NOTI 348 | `0x01C581DD`/`0x01C581E9` | `0x01C577A0` | v?（未标） | `DESPAIR_SETTLEMENT:14` |
| CMD 557 | `0x04454063` | `0x02126160` | v111 `f9a2f9f2…` | `DESPAIR_RESULT_BUTTONS:9` |
| class0/561 | `0x0443D1F0` | `0x01E80DB0` | v143 `1ea94c7d…` | `CLIENT_ONLINE_REWARD_561_V143:7` |
| class0/561（另一版） | `0x0403D1F0` | `0x01A80DB0` | 未标 | `ONLINE_PCROOM_REWARDS:41` |
| class0/488 | `0x01B551C0` | `0x01B53610` | 未标 | `GUILD_BENEFITS:25` |
| NOTI 65 | `0x01C31B3A` | `0x01C1B510` | 未标 | `GUILD_CHAT:14` |
| class1/515 | `0x04480670` | `0x024F3580` | 未标 | `D33_STACKABLE_ACTION_ACK:9` |
| class1/438 | `0x0447A740` → `0x251E1C0` → `0x2524210` | `0x024836B0` | 未标 | `D33_FORGING:23` |
| class1/598 | `0x01FE8630` | `0x01FBF0D0` | 未标 | `BUGS_STORE_PLACEMENT:18` |
| class1 267/268/269 | — | `0x01FBD7A0`/`0x01FCA010`/`0x01FBD880` | v96 `8bf1d39d…` | `BUGS_EQUIPMENT_LOCK_ACK:7` |
| CMD 868 | `0x01FBA2C6` | `0x01FADF80` | 未标 | `ITEM_SPACE_SYNC_RECOVERY:11` |
| NOTI 10 | `0x02031975` | `0x0200ABD0` | 未标 | `PARTY_EXP_PERSONAL_RETURN:16` |
| NOTI 16 | `0x020319CA` | `0x0200AF50` | v125 | `TRADE_LOCK_CONFIRM_BOUNDARY:13` |
| NOTI 170 | `0x020022D7` | `0x01FEB5E0` | 未标 | `STORY_PAUSE_GATE:21` |
| NOTI 254 | `0x02002479` | `0x01FEA260` | v112 `c82cb803…` | `SUSPICIOUS_ELEVATOR_CLIENT254:7` |
| NOTI 600 / 659 / 660 | `0x15707D3` / `0x15707EB` | `0x15705F0` / `0x156D500` | v151 | `D09_ANTON_PHASE0_CARDS:37` |
| op29（START_MAP 掉落） | `0x02001F81` | `0x01FF8D80` | v141 `26abf551…` / 累计 `534b5ef1…` | `START_MAP_EXTRA_ROW_WIDTH:10`、`TAIL_CORRECTION:7` |
| op387 | `0x020025AE` | `0x01FFBBD0` | 累计 `534b5ef1…` | `TAIL_CORRECTION:7` |
| class0/812 | RVA `0xC4C7CB` | RVA `0xC49E00` | v141 `26abf551…` | `DIMENSION_COUNT_NATIVE_V141:7` |
| COMMAND 475 | RVA `0x01BE84F2` | `0x01BBEC30` | v124 | `QST-005:55` |
| class1/1450 | `0x029825E4` → `0x251E1C0` | `0x029782D0` | 未标 | `GUILD_SEARCH:25` |
| class1/80 | `0x01FE7B25` | `0x01FE02A0` | `47861160…` | `UPGRADE_GOLD_AND_RESULT_TAIL:5` |
| 装备锁 ACK 267/268/269 | — | 三个回调先查分发器成功状态 | v96 `8bf1d39d…` | `BUGS_EQUIPMENT_LOCK_ACK:7` |

> **版本警告**：`CLIENT_FUNCTION_INDEX` 记录的 DNF.exe 是 **111734784 B / SHA256 `2af985b6…`**，我们的 90CNX 客户端是 **112930816 B / md5 `d2495d1c…`**，不是同一版。此前用该索引 14 个锚点做字节哈希复核，**14/14 同址命中**——说明这些小窗口代码在两版未变，但整版 SHA 不同，其余地址不能无脑套用。

---

## 五、对震动 hook 有价值的东西（排序）

1. ~~op115 BOSS_DIE_CHECK → 最终击杀~~ —— **已决定不接**：虽然它是唯一一条服务端包体与客户端 handler 逐字节对上的战斗反馈通道（4B 包体、`0x01FF0040` 读 u8/u8/u16），但 Boss 死亡=怪物死亡，op38 已覆盖，不再新接。
2. **接收门机制**：若将来DLL要"发新包"触发客户端行为，必须同时置位图 `0x6E92300` 对应 bit + 注册表 handler，只注册不放行 = 静默丢弃（`0x2523F47` 直接返回 1）。
3. **方向表三条**：任何按编号查协议的代码，先分清 S→C / C→S；38 和 115 的两个方向语义完全不同。
4. **死亡包 owner 缺省 `0xFFFF`**：`dungeon_death_response.go` 与客户端 CF-001 `0x02758B39` 的 `mov [ebp],0FFFFh` 对应，做击杀归属判断时别把 0xFFFF 当真 actor。

**没有的**：震屏/镜头/连击/背击/破招/hit-stop/伤害数字。三个服务端一致，别再找了。

---

## 六、未验证 / 存疑（别当结论用）

- 报告里大量"实机收益待安装后确认""原生接收门回放只证明准入，不替代界面"——服务端作者自己就划了边界，我们没有越过。
- op115 语义是 `tutorial/Boss completion notification`（`cmdpacket_directional.go:15`），接近"通关确认"而非"Boss 死亡瞬间"，且发送在最终 CMT + 结算之后。这条也已计入"不接"的理由（会晚半拍 + 与 op38 重复）。
- `CLIENT_FUNCTION_INDEX` 的 DNF.exe SHA 与我们客户端不同，虽然 14/14 锚点同址，仍属跨版复用。
- `0x8xxxxxx` 段地址在这份仓库里也有出现（A66 官方服务端参考实现），不是客户端地址。
- A21 枚举名套 S5A3 版本会出现同名不同义；引用以编号为准，名字只当提示。

---

## 七、复现命令

```bash
# 接收门 / class 适配器
grep -rn "0x6E83610\|0x6E92300\|0x25239A0" Docs/*.md

# 方向表
cat go-server/internal/modules/dnf/dnfenum/cmdpacket_directional.go

# op115 包体
sed -n '252,258p' go-server/internal/services/dnfbridge/dungeon_boss_die_state.go

# 全库注册点
python - <<'EOF'
import re,os
for dp,_,fs in os.walk('Docs'):
    for fn in fs:
        if not fn.endswith('.md'): continue
        p=os.path.join(dp,fn)
        for ln,line in enumerate(open(p,encoding='utf-8',errors='ignore'),1):
            if re.search(r'注册|绑定|→|->',line) and len(re.findall(r'0x[0-9a-fA-F]{6,8}',line))>=2:
                print('%s:%d %s'%(p,ln,line.strip()[:160]))
EOF
```
