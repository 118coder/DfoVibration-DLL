# role 24（test01）「已穿戴装扮」归位报告

> 生成：2026-11-15 00:2x（本地）· 子智能体：`worn-reset`
> 数据改动范围：仅 `02-模拟服务端\items.db`；新增 `tools\worn_reset.py` 与本报告。
> **未改任何 `dnf\*.py`、未动 `tools\` 已有文件、未启动服务端/客户端（7001 空闲、无 python 进程）**。

## 0. 结论速览

1. **迁移前有 1 处错位 + 1 处重复**（证据见 §2）：
   - 错位：`equipslot[3] = 40600`，规范应为 `2684603`（衣）。40600 是"备用的另一件外套"，不属于这 9 件规范件。
   - 重复：`2684603`（衣）在**装扮容器**里出现两次 —— `avatar[1]` 与 `avatar[21]`，两行 61 字节记录**完全相同**（sha256 前 16 位都是 `7da3352e81764cf7`）。
2. **归位动作只有 2 步**（无删除、无伪造）：
   - `avatar[1]` 的 2684603 → `equipslot[3]`（同时清空 `avatar[1]`）；
   - 原 `equipslot[3]` 的 40600 → `avatar[11]`（**推断约定，见 §5 风险 2**：规范未指定落点，按"不删除、不占 0-8、不碰 21/26、取第一个自由槽"处理）。
3. **归位后**：`equipslot[0..8]` 恰好是规范的 9 件且 itemId 互不重复；`avatar[0..8]` 全空；`avatar[21]=2684603`、`avatar[26]=空` 原样；`equipslot[9]=27000`、`equipslot[11..18]` 原样；背包/金币/宠物/仓库/其它 24 个角色行一律未动（逐列/逐槽 61B 校验，见 §4）。
4. **缺失/未解决冲突：无**。9 件全部在 `equipslot`/`avatar` 里找到，没有用到"背包补位"，也没有"缺失"。
5. **新 DB**：`items.db`（单文件 20,480 B）
   `sha256 = 0d0346d54b679d4dc9dfa3fddb969ec2e510080e6c53e31dab6e7a0cde40fe76`
   **前 12 位 = `0d0346d54b67`**。WAL 已 checkpoint 落盘（`items.db-wal`/`-shm` 不再有内容）。
6. **回退**：备份 `02-模拟服务端\items.db.bak-before-worn-reset-20261115-001856`（20,480 B，sha256 `4f656195…e8f4`）。
   整库回退 = 用备份覆盖 `items.db` 并删掉 `items.db-wal`/`items.db-shm`；**注意该备份只含主文件、不含迁移前的 214,272 B WAL**，所以它回到的是 **00:08:02 检查点状态**；若要精确回到本次操作前的逻辑状态，用 §7 附录 A 的快照恢复 role 行。

---

## 1. 环境 / 数据模型 / 方法

| 项 | 值 |
|---|---|
| 项目根 | `<USERPROFILE>\Desktop\DNF-5.382-完整打包-20261109-141404` |
| DB | `02-模拟服务端\items.db`（SQLite，WAL 模式） |
| 角色 | `charac_no = 24` = `characters.json` 里的 `test01`（job 0 / level 4 / gold 3167220，与 DB `money=3167220` 一致） |
| 表/列 | `inventory` 表：`inventory`(背包 BLOB)、`equipslot`(身上 BLOB)、`creature`、`avatar`(装扮容器 BLOB)、`money/coin/pay_coin/event_coin`；`charac_inven_expand` 表：`cargo`、`cargo_capacity` |
| 容器编号 | `dnf/items.py` → `ItemStore.CONTAINER_SLOTS`：0=背包(inventory 249 槽)、1=装扮(avatar 40 槽)、2=仓库(cargo 152 槽)、3=身上(equipslot 23 槽)、7=宠物(creature 242 槽)；每槽 61 字节，整列 zlib 压缩存 BLOB |
| 规范来源 | 任务方给出的结论：`.equ [equipment type]` + 真服 op2 subtype0 抓包交叉验证（本地 `_tmp/avatar-slots.md` §2/§3 有同一套证据，可交叉复核）；本报告直接采用 |
| 方法 | 盘点/校验：`sqlite3` **只读连接**（`mode=ro`，不 checkpoint、不写 WAL）+ `dnf.items.ItemArray.decode`；写库：**仅一条 UPDATE 改 `equipslot`、`avatar` 两列** + `PRAGMA wal_checkpoint(TRUNCATE)`；读回：直接只读解码 + `ItemStore.load`（临时把 `dnf.items.normalize_home_slots` 换成 no-op，防止读档时的页签规范化顺手改背包） |

### 1.1 只读证据（dry-run 不碰库）

`python tools\worn_reset.py --dry --dump-pre` 运行前后三个文件 sha256 **完全一致**：

```
items.db      len=20480   sha256=4f65619509b420fb4c754907d066b03396078217a91bf2ede42b7d2e60bce8f4
items.db-wal  len=214272  sha256=d805ddae43406f7de34a6ae5426cc3b69848e024445f3c6183c82bc5392378ed
items.db-shm  len=32768   sha256=c2c145addb9377fe4e7013c9d0b06b87594bf60067e39be300e8fd41b14f3b59
unchanged: True
```

> 迁移前的**逻辑状态 = 主文件 + 214,272 B WAL**。主文件 sha（`4f65…`）与 lead 的备份 sha 相同，但 WAL 里还有 role 24 在 00:08:02 之后的最后几次穿脱（见 §5 风险 1）。

---

## 2. 迁移前盘点（只读）

### 2.1 role 24 的 5 个容器（迁移前）

```
money=3167220 coin=1 pay_coin=0 event_coin=0 cargo_capacity=0
背包(容器0)   249 槽，占用 14：slot03:10000 slot04:12000 slot05:14000 slot06:18000 slot07:16000 slot08:22001
                                  slot09:20001 slot10:24001 slot11:27600 slot12:27001
                                  slot73:2680329 slot74:2680328 slot75:2680314 slot76:2680313
装扮(容器1)    40 槽，占用  4：slot01:2684603 slot09:2684733 slot10:2684731 slot21:2684603
身上(容器3)    23 槽，占用 18：slot00:2684078 slot01:39400 slot02:39800 slot03:40600 slot04:41000
                                  slot05:41800 slot06:40200 slot07:2684857 slot08:42200 slot09:27000
                                  slot11:10000 slot12:14000 slot13:12000 slot14:18000 slot15:16000
                                  slot16:20001 slot17:22001 slot18:24001
宠物(容器7)   242 槽，占用  1：slot00:63022
仓库(容器2)   152 槽，占用  0：（空）
```

### 2.2 9 件目标 itemId 的**全部出现位置**（迁移前对照表）

| itemId | 部位 | inventory(背包) | avatar(装扮) | equipslot(身上) |
|---|---|---|---|---|
| 2684078 | 帽 | - | - | slot0 |
| 39400 | 发 | - | - | slot1 |
| 39800 | 脸 | - | - | slot2 |
| **2684603** | **衣** | - | **slot1, slot21** | **-**（slot3 被 40600 占着） |
| 41000 | 裤 | - | - | slot4 |
| 41800 | 鞋 | - | - | slot5 |
| 40200 | 胸 | - | - | slot6 |
| 2684857 | 腰 | - | - | slot7 |
| 42200 | 肤 | - | - | slot8 |

**诊断（脚本自动打印）**：

```
错位: equipslot[3]=40600  (应为 2684603 衣)
重复: 装扮(容器1) 里 2684603(衣) 出现在槽 [1, 21]
多余: equipslot[3]=40600 不属于 9 件规范件
备用品(不碰): avatar[9]=2684733 avatar[10]=2684731
```

- 9 件**全部存在**（没有缺失），其中 8 件在 `equipslot` 正确槽位，第 9 件（2684603 衣）只存在于 `avatar[1]/[21]`。
- 唯一"多余的件"是 40600（备用的另一套外套），它占着 `equipslot[3]`。
- `equipslot[0..8]` 内**没有其它重复 itemId**（每槽不同）。
- `avatar[1]` 与 `avatar[21]` 的 2684603 是**逐字节相同**的镜像行（61B sha 均 `7da3352e81764cf7`）。推断：迁移前 00:08→00:16 的连续穿脱把 `avatar[21]` 与 `equipslot[3]` 互换（`ItemStore.move_item` 的整格交换语义），又把 2684603 的镜像放进了 `avatar[1]`；这一区间内新出现的 `avatar[9]=2684733`、`avatar[10]=2684731` 则属于范围外持有物，本次保留原槽。

---

## 3. 每一步做了什么

| 步骤 | 动作 | 来源 → 目标 | itemId | 说明/证据 |
|---|---|---|---|---|
| 1 | `MOVE` | `avatar[1]` → `equipslot[3]` | 2684603（衣） | 用"拥有容器 0-8 里那件副本"补位；同时 `avatar[1]` 清空。61B 记录原样搬移（sha `7da3352e81764cf7`），不修改任何字段 |
| 2 | `PARK` | `equipslot[3]` → `avatar[11]` | 40600 | 40600 不是 9 件规范件，必须让出 `equipslot[3]`；不删除用户物品，落进装扮容器第一个自由槽（0-8 必须空、21/26 保留、9/10 已被占用 ⇒ 第一个可用是 11） |
| — | 背包补位 | 无 | — | 9 件都在 equipslot/avatar 里找到，**未触发**"从背包取一件"的兜底 |
| — | 删除 | 无 | — | `avatar[0..8]` 里没有"多余的 9 件副本"需要删（唯一那件正好用于补位） |
| — | 未动 | `avatar[9]=2684733`、`avatar[10]=2684731`、`avatar[21]=2684603`、`avatar[26]=空` | — | 只清 0-8；21/26 原样保留；9/10 保留原槽 |
| — | 未动 | `equipslot[9]=27000`、`equipslot[11..18]`、`equipslot[10]/[19..22]` 空槽 | — | 只改 0-8，逐槽 61B 校验未变 |
| — | 未动 | `inventory`（14 件）、`money=3167220`、`coin=1`、`pay_coin=0`、`event_coin=0`、`creature`、`cargo`、`cargo_capacity=0` | — | BLOB sha256 与迁移前完全一致（见 §4.2） |

写库实现（`tools\worn_reset.py` → `apply_plan`）：
- 写前重新读一次当前行，若与盘点时不一致则**拒绝写入**（防并发/误操作，退出码 3）；
- 只有一条 `UPDATE inventory SET equipslot=?, avatar=? WHERE charac_no=24`（`inventory`/`creature`/货币列连 SQL 都不出现）；
- `PRAGMA wal_checkpoint(TRUNCATE)` 把 WAL 落盘成单文件（方便实验和回退）；
- 写后校验失败会自动把盘点时的原始 BLOB 写回（自动回滚，退出码 4）；本次校验通过。

**命令与退出码**（`python` = `<USERPROFILE>\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe`）：

```
tools\worn_reset.py --dry --dump-pre   → exit 0（只读，三个文件 sha256 不变）
tools\worn_reset.py --apply            → exit 0（写入并通过全部校验）
tools\worn_reset.py --dry              → exit 0（幂等复核：0 步动作，"equipslot[0..8] 已符合规范，无需迁移"）
```

---

## 4. 读回结果（迁移前/后对照）

### 4.1 equipslot 0-8 最终表（读回）

| 槽 | 部位 | itemId | itemType | 61B 记录 sha256[0:16] |
|---|---|---|---|---|
| 0 | 帽 | 2684078 | 8 | `78e4d4cf52683ff1` |
| 1 | 发 | 39400 | 8 | `f04b3f054f800db5` |
| 2 | 脸 | 39800 | 8 | `323d2243d7478ede` |
| 3 | 衣 | 2684603 | 8 | `7da3352e81764cf7` |
| 4 | 裤 | 41000 | 8 | `eb53a10be78504e9` |
| 5 | 鞋 | 41800 | 8 | `9b124e8eac614b96` |
| 6 | 胸 | 40200 | 8 | `b8676cb7effffc4c` |
| 7 | 腰 | 2684857 | 8 | `97f9813206cb3e8d` |
| 8 | 肤 | 42200 | 8 | `be9a9726e356fa9c` |

```
完整 equipslot : slot00:2684078 slot01:39400 slot02:39800 slot03:2684603 slot04:41000 slot05:41800
                 slot06:40200 slot07:2684857 slot08:42200 slot09:27000
                 slot11:10000 slot12:14000 slot13:12000 slot14:18000 slot15:16000
                 slot16:20001 slot17:22001 slot18:24001
完整 avatar    : slot09:2684733 slot10:2684731 slot11:40600 slot21:2684603
```

**迁移前 → 后**：

```
equipslot: slot03=40600  →  slot03=2684603（其余 0-8 及 9/11..18 全同）
avatar   : slot01:2684603 slot09:2684733 slot10:2684731 slot21:2684603
        →  slot09:2684733 slot10:2684731 slot11:40600 slot21:2684603
```

### 4.2 不许动的部分（逐列/逐槽校验，全部 PASS）

| 校验项 | 迁移前 | 迁移后 | 结果 |
|---|---|---|---|
| `inventory.inventory` BLOB sha256 | `b83424fbb220de3d…4009b` | `b83424fbb220de3d…4009b` | 一致 |
| 背包逐槽 61B 记录 | 14 件，见 §2.1 | 完全相同 | 一致 |
| `inventory.creature` BLOB sha256 | `6c99b1f0a687a905…d3e4` | `6c99b1f0a687a905…d3e4` | 一致 |
| `charac_inven_expand.cargo` BLOB sha256 | `ade759c579ee9d24…85c1` | `ade759c579ee9d24…85c1` | 一致 |
| `money / coin / pay_coin / event_coin` | 3167220 / 1 / 0 / 0 | 3167220 / 1 / 0 / 0 | 一致 |
| `cargo_capacity` | 0 | 0 | 一致 |
| `equipslot[9]`、`[11..18]` 逐槽 61B | 27000、10000/14000/12000/18000/16000/20001/22001/24001 | 完全相同 | 一致 |
| `equipslot[10]`、`[19..22]` | 空 | 空 | 一致 |
| `avatar[21]`、`avatar[26]` 逐槽 61B | 2684603 / 空 | 2684603 / 空 | 一致 |
| 其它 24 个角色行 | `inventory`+`charac_inven_expand` 全表逐列指纹 | 与迁移前完全相同 | 一致 |
| `PRAGMA integrity_check` | — | `ok`（25 行 / 25 行） | 通过 |

### 4.3 ItemStore 读回

```
ItemStore 读回 equipslot[0..8]: [2684078, 39400, 39800, 2684603, 41000, 41800, 40200, 2684857, 42200]
ItemStore 读回前后 items.db sha256: 0d0346d54b679d4d / 0d0346d54b679d4d（一致 → 读回未改库）
[PASS] 全部硬约束通过：equipslot[0..8] 恰好 9 件且不重复；avatar[0..8] 已清空；
       avatar[21]/[26] 未动；equipslot 9/11..18 未动；背包/金币/宠物/仓库未动；其它角色行未动。
```

> 说明：`ItemStore.load` 内部会调用 `normalize_home_slots` 把背包里"放错页签"的物品搬正并落盘。读回验证时脚本把该函数临时换成 no-op（只影响本次进程），以免验证动作本身改背包；服务端自己的启动逻辑不变（见 §5 风险 4）。

### 4.4 与 lead 备份（00:08:02 检查点态）对比（全表）

- 新库与备份相比，**只有 role 24 一行的 `inventory`、`avatar` 两列不同**；其余 24 个角色、全部 `charac_inven_expand` 行**逐列相同**。
- 其中 `inventory` 的差异是**本次操作前**用户穿脱造成的既有变化（迁移前 WAL 里就是这样，本脚本未碰背包）：背包布局从 00:08 的 `41-48` 变成现在的 `09-12` + `73-76`（服务端上次运行时做的页签规范化）。
- 有意思的是：**归位后的 `equipslot` BLOB 与备份里的 `equipslot` 逐字节相同**（sha256 都是 `e5fdfeefe3c85197…55c4`）——即"身上 0-18 槽"与 00:08 的干净态完全一致，差别只在 avatar/背包。

---

## 5. 缺失 / 冲突 / 风险

- **缺失项：无。** 9 件全部在三个容器（背包/装扮/身上）里找到，未触发背包兜底，未伪造任何物品。
- **冲突：无未解决项。** 迁移前的"2684603 在 avatar[1] 与 avatar[21] 各一份"已消解：`avatar[1]` 那份搬到 `equipslot[3]`（变成"穿戴"），`avatar[21]` 那份按约束保留（仍是"拥有"的备用件）。最终 2684603 跨容器各 1 处：`equipslot[3]`（穿戴）+ `avatar[21]`（拥有）——这是本项目的"拥有/已穿戴分离"语义（`dnf/items.py` 注释、`tools/restore_avatar_owned.py` 同款）。
- **风险 1（回退口径，重要）**：lead 的备份 `items.db.bak-before-worn-reset-20261115-001856` 只有**主文件** 20,480 B（sha `4f65…`），没有复制迁移前的 214,272 B WAL（sha `d805…`）。当前逻辑状态 = 主文件+WAL，所以用备份回退 = 回到 **00:08:02 检查点态**，会丢掉 role 24 在 00:08→00:16 的最后几次穿脱结果（`inventory`/`avatar` 两列；`equipslot` 恰好不变）。所有其它角色行不受影响（已全表核对）。若要精确回到操作前逻辑状态，用 §7 附录 A（已验证逐列一致）。
- **风险 2（推断约定）**：40600 的落点 `avatar[11]` 是**推断**选择。规范只说"0-8 清空、21/26 保留"，没指定 40600 放哪；按"不删除、不占 0-8、不碰 21/26、取第一个自由槽"落到 11。它作为拥有物不影响穿戴槽；若更希望放回 21，需要先决定 21 现有的 2684603 去哪里（会破坏"21 原样"），故未做。可随时用 `--apply` 之外的 SQL 或后续脚本调整。
- **风险 3（范围外持有物）**：`avatar[9]=2684733`、`avatar[10]=2684731` 是迁移前逻辑态（WAL）里出现、不属于这 9 件的装扮持有物。按"只清 0-8、只处理规范内件"的原则保留原槽，未核其来源（推断：00:08→00:16 期间穿脱/获得产生）。
- **风险 4（服务端既有行为，非本脚本）**：`ItemStore.load` 的 `normalize_home_slots` 会在读档时把背包放错页签的物品搬正并落盘。本次背包布局是上次服务端运行时规范化后的结果（装备 9-12、材料 73-76），预计服务端启动后 no-op；但若背包里仍有错页签物品，服务端会搬动它们——这是既有逻辑，本次未改代码。
- **风险 5（附注）**：本机 SQLite 只读连接会在 WAL 模式库旁边**生成 0 字节 `items.db-wal` 与 `items.db-shm`**。交付前已删除，最终是单文件；任何工具再打开可能重新生成空 sidecar，属正常现象、不含数据。
- **未启动任何进程**：操作前后 `7001` 无监听、无 python 进程；只做 SQLite 文件读写。

---

## 6. 回退方法

**A. 整库回退到 lead 备份（推荐，回到 00:08:02 检查点态）**

```powershell
$srv = '<USERPROFILE>\Desktop\DNF-5.382-完整打包-20261109-141404\02-模拟服务端'
# 确认服务端/客户端已停（7001 无监听）
Copy-Item "$srv\items.db.bak-before-worn-reset-20261115-001856" "$srv\items.db" -Force
Remove-Item "$srv\items.db-wal","$srv\items.db-shm" -Force -ErrorAction SilentlyContinue
```

**B. 精确回退到本次操作前的逻辑状态（含 WAL 里最新穿脱结果）**：用 §7 附录 A 的 base64 快照恢复 role 24 两表行（只改 role 24，不动其它角色），然后 checkpoint。已在副本上验证：恢复后 8 列 + expand 与快照**逐字节一致**。

**C. 只想重放/重跑归位**：`python tools\worn_reset.py --apply`（幂等：已归位时 0 步动作、PASS）。

---

## 7. 附录 A — 迁移前 role 24 行快照（精确回退用）

`tools\worn_reset.py --dry --dump-pre` 输出（迁移前、WAL 应用后的逻辑态）：

```json
{
  "role": 24,
  "money": 3167220,
  "coin": 1,
  "pay_coin": 0,
  "event_coin": 0,
  "inventory_b64": "VTsAAHic7cshEkFRGIDR+ySaMWPmBcUIJFEUxTeKaAHGCjRLsgU7sASFLpIId/T33/Rmzklf+VLqpmo4zzUJzPdlrjowX1a5xoF5u8k1CszndcH82rWf/vO0KZiv+4L5dsw1C8ynQ3wGAACA1gbPRUq94NwvmT+P31wF53fJDAAAAAAAAAAAANAdX3pKD20=",
  "equipslot_b64": "ewUAAHicY+BY90WDgVzA8WIm2XoZOCpmU6B5xjwKNGssoECzx2IKNHPMpUDzzu8URNWNJeTbzFiRCWUpk28IeTYLqENZMmRo3mAGZYmSofmBHpQlQYbmADcoS4gMzQ12FGhW9CNdE1zzx1AKNB+MJV/zCAQA40cTVQ==",
  "creature_b64": "qjkAAHic7cEhAQAACAOwG+rQP9k1HdDbMtsAAAAAAAAAAAAAAAAAAPBwII4BKg==",
  "avatar_b64": "iAkAAHicY2CgBHDs/qZBkQGjYEgADtvv5MczhzUFmkfBKKAtGC3DRsEoGAUDCwAZ+gaJ",
  "cargo_b64": "OCQAAHic7cEBAQAAAIIg/69uSEABAAAAAAAAAABvBiQ4AAE=",
  "cargo_capacity": 0,
  "blob_sha256": {
    "inventory": "b83424fbb220de3db5ae04a87401cfbd7ca617246048573e31e301472404009b",
    "equipslot": "620dd0d122151d6e40d65e20ab8a9740fed3879d28b73548524112fede03fc60",
    "creature": "6c99b1f0a687a90520443f1450550178740cc5c5a492b736f09f4ac15e44d3e4",
    "avatar": "1d43425428c2b6d5e1a6c78ef7487732ea52096ec3d551df293baa4c33a97157",
    "cargo": "ade759c579ee9d244ff96cafbf71d6cee889252b3c67aed94f0fadd0bda385c1"
  }
}
```

恢复脚本（把上面的 JSON 存成 `pre_role24.json` 后运行；已在副本上验证 `rollback exact match: True`）：

```python
import json, sqlite3, base64
PRE = json.load(open(r'pre_role24.json', encoding='utf-8-sig'))
DB  = r'<USERPROFILE>\Desktop\DNF-5.382-完整打包-20261109-141404\02-模拟服务端\items.db'
conn = sqlite3.connect(DB)
conn.execute(
    'UPDATE inventory SET money=?, coin=?, pay_coin=?, event_coin=?, '
    'inventory=?, equipslot=?, creature=?, avatar=? WHERE charac_no=24',
    (PRE['money'], PRE['coin'], PRE['pay_coin'], PRE['event_coin'],
     base64.b64decode(PRE['inventory_b64']), base64.b64decode(PRE['equipslot_b64']),
     base64.b64decode(PRE['creature_b64']), base64.b64decode(PRE['avatar_b64'])))
conn.execute('UPDATE charac_inven_expand SET cargo=?, cargo_capacity=? WHERE charac_no=24',
             (base64.b64decode(PRE['cargo_b64']), PRE['cargo_capacity']))
conn.commit()
conn.execute('PRAGMA wal_checkpoint(TRUNCATE)')
conn.close()
```

## 8. 附录 B — 文件改动清单 / 复现

| 文件 | 变化 |
|---|---|
| `02-模拟服务端\items.db` | **改**：仅 role 24 行的 `equipslot`、`avatar` 两列；sha256 `4f65…e8f4` → `0d0346…fe76`；WAL 已 checkpoint（`items.db-wal`/`-shm` 已无内容） |
| `tools\worn_reset.py` | **新增**：归位脚本（`--dry` 默认只读 / `--apply` 写库 / `--dump-pre` 输出回退快照；写前并发校验、写后自动校验失败回滚） |
| `_tmp\worn-reset.md` | **新增**：本报告 |
| `dnf\*.py`、`tools\` 其它文件、其它 `items.db.bak*` | 未动 |
| 服务端/客户端 | 未启动（7001 无监听） |

复现/核对命令：

```powershell
$py = '<USERPROFILE>\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
cd <USERPROFILE>\Documents\deepseek-harness\default-workspace
& $py -X utf8 tools\worn_reset.py --dry      # 只读盘点；应显示 0 步动作
```
