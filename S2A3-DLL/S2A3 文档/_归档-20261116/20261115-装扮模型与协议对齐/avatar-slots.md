# 装扮槽位核对 + 「模型对不上」根因排查报告（role 24 / test01）

> 生成：2026-11-15 00:0x（本地） · 负责子智能体：avatar-slots
> 只读/写入范围：`items.db`、新增 `tools/migrate_avatar_slots.py`、本报告。
> 未改任何 `dnf/*.py`，未动 equipslot 槽 9–18，未启动服务端/客户端。

---

## 0. 结论速览（4 条）

1. **槽位映射不是“随便放”；而且本库 9 件已经全部在正确槽位（identity 映射，不需要搬槽）。**
   真服 op2 subtype0 装备段的槽 0–8 是**固定部位顺序**：
   `0=hat 1=hair 2=face 3=coat 4=pants 5=shoes 6=breast 7=waist 8=skin`（9=武器、10=称号）。
   证据：真服抓包 `tools/bicap4.jsonl:24/355/425/478` 的 (slot→itemId) 用本地 5.382
   `Script.pvf` 逐件反查 `[equipment type]`，9 个槽正好对应 9 个部位（见 §2）。
   物品属于哪个部位由 `.equ` 的 `[equipment type]` 决定，槽号只是“穿戴位编号”。
2. **9 件部位互不重复**：hat/hair/face/coat/pants/shoes/breast/waist/skin 各 1 件，
   没有任何两件抢同一槽（§3）。
3. **找到真问题（lead 猜的第 2 条成立）：同一件同时“已穿戴 + 已拥有”。**
   装扮容器(1) 的 0–8 槽是 `tools/restore_avatar_owned.py` 从 equipslot 复制出来的
   **9 行一模一样（61 字节逐字节相同）的镜像**；真服穿 9 件装扮时 op13 `listType=1`
   是 `count=0`（`tools/bicap4.jsonl` 可解码的 5 个 type=1 帧全部空表，21 个 op13 帧）。另容器 1 的 21/26 还有
   两件备用（40600 外套、2684603 第二件外套，后者 itemId 与已穿戴外套相同）。
   后果（已用日志+回放证实）：**任何一次“脱下”都会把你点的部位和另一件互换**
   —— 用户最后实测（`logs/game.log` 23:58:01）脱下腰带(槽7)时，服务端把容器1 0 槽的
   **帽子**换进身上 7 号（腰）槽，并把 slot7=2684078(帽) 作为 delta noti2 发回客户端
   → 帽子出现在腰槽 = 用户说的“部位错位/对不上”。9 次“脱下”后 0–8 槽全部错位（§4.3）。
4. **已按最小改动修 DB**：删掉装扮容器(1) 0–8 的 9 行镜像（equipslot 一件不动、槽 9–18
   不动、容器 21/26 两件备用保留）。执行后读回 PASS；sha256
   `757C4F43…3D83 → 4F656195…E8F4`。回退 = 还原
   `02-模拟服务端\items.db.bak-before-slots-20261115-000000` 或跑
   `tools\restore_avatar_owned.py --apply`。

---

## 1. 证据来源与方法

| # | 来源 | 用途 |
|---|---|---|
| E1 | `01-客户端\Script.pvf`（经 `dnf/item_template.py: ItemTemplates(client_dir)` 只读打开） | 9 个 itemId 的 `[equipment type]` / `[icon]` / `[layer variation]` / `[avatar type select]` 与 `.equ` 原文 |
| E2 | `tools/bicap4.jsonl`（真服线上登录抓包，Frida ws2_32 hook） | 真服 op2 subtype0 装备段每槽 itemId；op13 `listType=1` 行数 |
| E3 | 本地 5.382 PVF 反查 E2 里的 itemId | 把真服槽号翻译成部位，得到固定映射 |
| E4 | `logs/game.log`（用户最后一次实测：2026-11-14 23:57:59–23:59:57） | 18 次 cmd19 真实槽号、登录时下发内容 |
| E5 | `dnf/items.py:ItemStore.move_item` 语义 + 上述 18 次移动回放 | 证明“重复品 → 穿脱变成空操作/错位互换” |
| E6 | `items.db` / 备份快照（只读副本） | 执行前后对照、61 字节记录比对 |

方法：所有判断优先用“明文模板字段”或“真服抓包 + 本地 PVF 反查”，**不靠猜**；
PVF 读取走 `PvfArchive`，DB 读取一律先拷副本再用 `ItemStore`（不动线上文件）。

---

## 2. 9 件装扮逐个证据（PVF 明文 + 图标路径）

`.equ` 里的行号 = `dnf.pvf.PvfArchive.text(path)` 解码后按行计数（`path:行`）。

| 穿戴槽 | itemId | 名称 | `[equipment type]`（=部位） | `[icon]` 路径（部位词） | `.equ` 路径:行 | 其它键 |
|---|---|---|---|---|---|---|
| 0 | 2684078 | 黑色休闲棒球帽 | `` `[hat avatar]` `` | `item/avatar/swordman/sm_acap.img` 313 | `equipment/character/swordman/avatar/cap/chn_equ_avatar_swordman_cap_2684078.equ:14` | `[layer variation] 2100 cap_a`(:25)；含 `[avatar type select]`(:16–20) |
| 1 | 39400 | 鬼剑士之发 | `` `[hair avatar]` `` | `item/avatar/swordman/sm_ahair.img` | `.../avatar/hair/ahair_default.equ:11` | `[layer variation] 2000 hair_a`(:19) |
| 2 | 39800 | 恶鬼面罩 | `` `[face avatar]` `` | `item/avatar/swordman/sm_aface.img` | `.../avatar/face/aface_ghost.equ:12` | `[layer variation] 100 face_b`(:25)；含 `[avatar type select]`(:14–18) |
| 3 | 2684603 | 蓝色短袖休闲外套 | `` `[coat avatar]` `` | `item/avatar/swordman/sm_acoat.img` 359 | `.../avatar/coat/chn_equ_avatar_swordman_coat_2684603.equ:14` | `[layer variation] 1800 coat_a`(:25)；含 `[avatar type select]`(:16–20) |
| 4 | 41000 | 鬼剑之裤 | `` `[pants avatar]` `` | `item/avatar/swordman/sm_apants.img` | `.../avatar/pants/apants_default.equ:11` | `1500 pants_a`(:19) / `1300 pants_b`(:21) |
| 5 | 41800 | 鬼剑士之鞋 | `` `[shoes avatar]` `` | `item/avatar/swordman/sm_ashoes.img` | `.../avatar/shoes/ashoes_default.equ:11` | `1400 shoes_a`(:19) / `1200 shoes_b`(:21) |
| 6 | 40200 | 朱红色围巾 | `` `[breast avatar]` `` | `item/avatar/swordman/sm_aneck.img` | `.../avatar/neck/aneck_muffler.equ:12` | `1975 neck_x`(:25) / `600 neck_d`(:27)；含 `[avatar type select]`(:14–18) |
| 7 | 2684857 | 红色简易休闲腰包 | `` `[waist avatar]` `` | `item/avatar/swordman/sm_abelt.img` 275 | `.../avatar/belt/chn_equ_avatar_swordman_belt_2684857.equ:14` | `[layer variation] 1950 belt_c`(:25)；含 `[avatar type select]`(:16–20) |
| 8 | 42200 | 默认皮肤 (鬼剑士) | `` `[skin avatar]` `` | `item/avatar/swordman/sm_abody.img` | `.../avatar/skin/askin_default.equ:11` | （皮肤无 layer variation） |

**判据与可靠度**

| 判据 | 可靠度 | 说明 |
|---|---|---|
| `.equ` 的 `[equipment type]` = `[hat/hair/face/coat/pants/shoes/breast/waist/skin avatar]` | **实测明文**（最硬） | 直接决定模型部位；9 件一一对应 9 个部位 |
| `.equ` 文件目录名（cap/hair/face/coat/pants/shoes/neck/belt/skin） | **实测明文** | 与 `[equipment type]` 完全一致（`neck` 目录 = `[breast avatar]`，胸部围巾） |
| `[icon]` 文件名（sm_acap/ahair/aface/acoat/apants/ashoes/aneck/abelt/abody） | 实测明文（交叉验证） | 图标库按部位分，词根与上面一致 |
| `[layer variation]`（cap_a/hair_a/face_b/coat_a/pants_a/shoes_a/neck_x/belt_c/皮肤无） | 实测明文（佐证） | 图层名自带部位前缀，优先级数值也是标准时装层序 |
| 槽 0–8 的固定顺序 | **真服抓包+PVF反查**（实测） | 见 §3；不是“按图标尺寸推断”，是抓包里 itemId 反查出来的 |

> 注：`[avatar type select]` 出现在 2684078/39800/2684603/40200/2684857 这 5 件（多款式）。
> 项目旧结论（`00-总览与现状.md` §4.35–4.38）说这类物品会被客户端额外镜像进“账号金库”，
> 与本次“槽位/重复”问题是两件事，改槽位不影响它。

---

## 3. 真服交叉验证：0–8 槽的固定部位顺序（结论：本库已经正确）

### 3.1 抓包证据（`tools/bicap4.jsonl`，uid=1「风暴剑圣」）

`op2 subtype0` 的装备段 = `u8 count + count×14B 行`（`u8 slot | u32 itemId | u8 flags |
u32 clearAvatar | u32 enchant`，见 `_tmp/op2-decode.md` §2）。用本地 PVF 反查后：

| 抓包 | 槽:itemId | 反查 `[equipment type]` |
|---|---|---|
| `bicap4.jsonl:24` / `:79` / `:425` / `:478` | 0:2684051 → `[hat avatar]` 蓝色飞鹰羽毛头饰 | 帽 |
| 同上 | 1:2684175 → `[hair avatar]` 金色飞鹰武士束发 | 发 |
| 同上 | 2:2684313 → `[face avatar]` 绿色狂暴杀戮眼珠 | 脸 |
| 同上 | 3:2684567 → `[coat avatar]` 蓝色飞鹰武士上衣 | 上衣 |
| 同上 | 4:2684698 → `[pants avatar]` 蓝色飞鹰武士长裤 | 裤 |
| 同上 | 5:2684956 → `[shoes avatar]` 蓝色飞鹰武士短靴 | 鞋 |
| 同上 | 6:2684432 → `[breast avatar]` 蓝色缎面真丝围巾 | 胸(围巾) |
| 同上 | 7:2684826 → `[waist avatar]` 蓝色飞鹰武士腰带 | 腰 |
| `bicap4.jsonl:355`（同账号 34 级） | 8:42207 → `[skin avatar]` 白玉色光洁皮肤 | 皮肤 |
| 同上 | 9:28234 → `[weapon]`、10:26134 → `[title name]` | 武器/称号 |

旁证：`bicap4.jsonl:21/76`（uid=3 木子言）槽 8=42204 `[skin avatar]`；
`:357/427/480`（uid=2）槽 0=39072 `[hat avatar]`、槽 8=42204 `[skin avatar]`
—— **跨账号稳定：0 恒为帽、8 恒为皮肤**。
另 `_tmp/op2-decode.md` §2.2（209 帧统计）里槽 3 出现的示例 itemId 就有 **2684603**
（本库的这件外套），槽 6/7 示例也都是 `[breast avatar]`/`[waist avatar]`→ 与上表一致。

### 3.2 结论

* 真服槽 0–8 **存在固定部位映射**（装备段/`equipslot`；注意：`op13 listType=1` 的
  装扮**背包**格子没有部位含义，那 60B 行的 slot 只是容器格子号——两者别混淆）。
* 本库 equipslot 0–8 当前是
  `0:帽 1:发 2:脸 3:衣 4:裤 5:鞋 6:胸 7:腰 8:肤` → **与真服完全一致**。
* 因此 **旧槽→新槽映射 = identity（不搬迁）**；原计划“按模板重排 0–8”无对象，
  `tools/migrate_avatar_slots.py` 的核对结果为“无重排映射”。

| 旧槽 | 新槽 | itemId | 部位 |
|---|---|---|---|
| 0 | 0 | 2684078 | hat |
| 1 | 1 | 39400 | hair |
| 2 | 2 | 39800 | face |
| 3 | 3 | 2684603 | coat |
| 4 | 4 | 41000 | pants |
| 5 | 5 | 41800 | shoes |
| 6 | 6 | 40200 | breast |
| 7 | 7 | 2684857 | waist |
| 8 | 8 | 42200 | skin |

**互不重复检查**：9 个部位各 1 件，无“两件抢同一槽”；equipslot 0–8 无重复 itemId。

---

## 4. 真正的冲突：「已穿戴」和「已拥有」重复（同一件当两件用）

### 4.1 数据事实

执行前 `items.db`（role 24）：

| 容器 | 内容 |
|---|---|
| equipslot（容器 3） | 0–8 = 上述 9 件装扮；9 = 27000 武器；11–18 = 普通装备（这次不动） |
| avatar（容器 1） | **0–8 = 与 equipslot 0–8 逐字节相同的 9 行**（61B 全等，连 guid 都是 0）；21 = 40600（`[coat avatar]` 备用）；26 = 2684603（第二件同款外套备用） |

逐字节对比（`items.py:InvenItem.write` 后 61 字节）：`eq[slot] == av[slot]` 对 0–8 全部 **True**；
`av[26] == eq[3]` 也 **True**。→ 装扮容器里的 0–8 不是“另买的一件”，而是
`tools/restore_avatar_owned.py` 从 equipslot **复制**过去（该脚本 docstring 自述“复制回去让装扮页看得到”）。

### 4.2 真服对照（同一状态的正常样子）

`tools/bicap4.jsonl` 里 uid=1..6 的登录批次：**可解码的 5 个 `op13 listType=1`（装扮）帧
全部是 `count=0`**（`:18 :73 :348 :418 :471`；该文件共 21 个可解码 op13 帧），而这些账号
身上正穿着 9 件装扮（subtype0 槽 0–8）。
即真服语义：**穿在身上的装扮不会再出现在“装扮容器”里**（容器 1 只放“拥有但没穿”的）。
本库恰好相反：9 件同时出现在两处。

### 4.3 后果实证：用户最后一次实测（`logs/game.log` 2026-11-14 23:58:01–23:58:14）

日志里用户先「脱下全部 9 件」再「穿上全部 9 件」，共 18 次 cmd19，真实槽号：

```
脱下: (3,7)->(1,0) (3,4)->(1,1) (3,5)->(1,2) (3,3)->(1,3) (3,6)->(1,4)
      (3,1)->(1,5) (3,0)->(1,6) (3,2)->(1,7) (3,8)->(1,8)
穿上: (1,8)->(3,8) (1,7)->(3,2) (1,0)->(3,7) (1,1)->(3,4) (1,2)->(3,5)
      (1,3)->(3,3) (1,4)->(3,6) (1,5)->(3,1) (1,6)->(3,0)
```

`ItemStore.move_item` 是**交换语义**。因为容器 1 的 0–8 已经有同款复制品：

* **第 1 次“脱下腰带”(3,7)→(1,0)**：源 eq[7]=2684857(腰)，目标 av[0]=2684078(**帽子**)
  → 交换结果 **eq[7]=帽子**、av[0]=腰带。随后 `_refresh_own_equips` 把
  `slot 7 = 2684078` 作为 delta noti2 发给客户端 → **帽子被放到腰槽**。
  （这正是“帽子进了腰槽/部位错位”的直接机制；`game.py:3305-3318` 用的是移动后
  当前槽内容，见 `logs/game.log` 的 `equip-changed-noti2 delta slots=7`。）
* 连续 9 次“脱下”后回放出来的 **equipslot 0–8 全部错位**：

  | 槽 | 0 帽位 | 1 发位 | 2 脸位 | 3 衣位 | 4 裤位 | 5 鞋位 | 6 胸位 | 7 腰位 | 8 皮位 |
  |---|---|---|---|---|---|---|---|---|---|
  | 应穿 | 2684078帽 | 39400发 | 39800脸 | 2684603衣 | 41000裤 | 41800鞋 | 40200胸 | 2684857腰 | 42200皮 |
  | 错位后 | **40200胸** | **41800鞋** | **2684857腰** | 2684603衣 | **39400发** | **39800脸** | **41000裤** | **2684078帽** | 42200皮 |

* 之后 9 次“穿上”又恰好把它们还原成原样（同一套双射），所以 **DB 前后逐字节没变**
  （执行前备份 sha256 = 执行前 items.db sha256 = `757C4F43…`；回放实验见 §6.2）。
  → 用户看到“穿了/脱了”，服务端存档却从未变化；中间的错位状态就是“对不上”。

**回放实验**（`ItemStore.move_item` 按日志槽号执行 18 次，DB 用副本，不写线上）：
* 修复前快照：18 次移动 0 错误，最终 equipslot/avatar **完全回到原样**（整体 no-op），
  中途「脱下 9 件后」= 上表错位状态；
* 修复后快照：18 次移动 0 错误，中途「脱下 9 件后」equipslot 0–8 全空、
  avatar 0–8 = 9 件（正常脱下），最终同样回到原样（正常穿上）→ **穿脱语义恢复为真移动**。

---

## 5. 修复：最小改动 + 执行结果

### 5.1 改动内容

`tools/migrate_avatar_slots.py --apply`（默认 dry；`--dry` 与之互斥）：

1. 用 `ItemTemplates` 读 9 件 `.equ` 的 `[equipment type]` → 规范槽；
2. 核对 equipslot 0–8：当前已全部在规范槽 → **不搬槽**（脚本只会对“真错位”做重排）；
3. 删除装扮容器(1) 里 **与 equipslot 同槽同 itemId 的镜像行**（本次 0–8 共 9 行）；
   `--also-cross-slot` 可连带删“itemId 同已穿戴件但槽号不同”的备用拷贝（本次=容器1 槽26 的第二件外套），默认**不删**；
4. 容器 1 的 21（40600 外套备用）与 26（2684603 备用外套）默认保留；
5. 写库后重新开副本**回读校验**，并打印回退方法。

### 5.2 执行前后对照（role 24）

| 项 | 执行前 | 执行后 |
|---|---|---|
| equipslot 0–8 | 2684078,39400,39800,2684603,41000,41800,40200,2684857,42200 | **不变**（一件没动） |
| equipslot 9 | 27000（武器） | 不变 |
| equipslot 11–18 | 10000,14000,12000,18000,16000,20001,22001,24001 | 不变 |
| avatar（容器1） | 0–8 九个镜像 + 21:40600 + 26:2684603 | **21:40600 + 26:2684603**（删 9 行镜像） |
| money / coin / 主背包 | 3167220 / 1 / 14 格 | 不变 |
| items.db sha256 | `757C4F4345DD040C63A80D00B1F17F3051D38F0E2AD517BF80CD3815A94C3D83` | `4F65619509B420FB4C754907D066B03396078217A91BF2EDE42B7D2E60BCE8F4` |
| 大小 | 20480 B | 20480 B |

回读校验输出（脚本自动打印）：
```
[OK]   装扮容器(1) 的 0-8 已无「已穿戴件」复制品
[INFO] 容器1 保留行：{21: 40600, 26: 2684603}
[INFO] equipslot 9-18 未动：{9: 27000, 11: 10000, 12: 14000, 13: 12000, 14: 18000,
                            15: 16000, 16: 20001, 17: 22001, 18: 24001}
回读校验：PASS
```
第二次 `--dry` 复跑 = `no-op`（幂等）。

### 5.3 关于 WAL 与备份

* 执行前库是 WAL 模式（`items.db-wal` 168KB）。只读打开时 SQLite 会 checkpoint，因此
  当前 `items.db` 是“checkpoint 后”的内容；**已核对：checkpoint 后的 sha256 与 lead 的
  备份 `items.db.bak-before-slots-20261115-000000` 完全相同**（`757C4F43…`），
  说明 WAL 里没有备份外的额外改动，备份有效。
* 执行后已无残留 `items.db-wal/-shm`（正常关闭自动 checkpoint），可直接复制走。
* 更早的 `items.db-shm.bak_*/items.db-wal.bak_*` 是历史文件，未动。

---

## 6. 风险、回退、未确定项

### 6.1 风险 / 代价

1. **客户端「装扮页」可能看不到这 9 件**（它们在 equipslot 穿着、容器 1 已清空）。
   这是 `restore_avatar_owned.py` 当初造镜像要解决的正是这个显示问题；请把这看成
   “用显示换正确的穿脱语义”的 A/B 实验。如果用户更在意装扮页列表，可随时回退（§6.2）。
2. 容器 1 的 26 槽仍有 itemId=2684603 的备用外套（与已穿戴外套同 itemId、不同槽）。
   如果客户端是“按 itemId 查重”出问题，这件可能仍造成外套重复；需要的话：
   `python tools\migrate_avatar_slots.py --apply --also-cross-slot`（会一并删掉，**不可逆**，先备份）。
3. 若重测后模型仍“对不上”，则“重复品”不是唯一原因（本报告只能证明它是数据层确定的
   异常并给出可复现的错位机制）；下一步应查客户端是否按槽号渲染 + `[avatar type select]`
   多款式（5 件）的变体选择、以及 `worn_skip_avatar_select`/0x0b 过滤等行为。

### 6.2 回退方法（二选一，均不改代码）

```powershell
# 方式 1：还原 DB 备份（最彻底；先停服务端）
Copy-Item "02-模拟服务端\items.db.bak-before-slots-20261115-000000" "02-模拟服务端\items.db" -Force
Remove-Item "02-模拟服务端\items.db-wal","02-模拟服务端\items.db-shm" -ErrorAction SilentlyContinue

# 方式 2：用旧脚本重新造 0–8 镜像（恢复“装扮页看得到”的旧行为）
python tools\restore_avatar_owned.py --apply
```

### 6.3 复跑/验证命令

```powershell
python tools\migrate_avatar_slots.py            # 只读：9 件部位表 + 槽位核对 + 重复检查
python tools\migrate_avatar_slots.py --dry      # 同上（显式 dry）
python tools\migrate_avatar_slots.py --apply    # 真正写库（幂等）
```

重测建议：服务端以默认 `AVATAR_TEST=0` 启动（与真服一致：type=1 空表）；若坚持要发
装扮列表，`AVATAR_TEST=2` 只会发 21/26 两件备用，不会再重复发送已穿戴件。

### 6.4 仍不确定 / 无法在本次证实

1. **客户端渲染到底按 `slot` 还是按 `[equipment type]`**：本报告证明“服务端发出去的
   槽位内容在重复品存在时会错位”，但没有开客户端实测“错位槽 → 错位模型”的目视对照
   （任务约束：不启动客户端）。不过用户描述的部位错位与 §4.3 的错位表形态高度吻合。
2. `equipslot` 槽 11–18（普通装备）的真服槽位无 209 帧对照（真服样本只出现 0–10），
   本报告按既有实测表（`00-总览与现状.md` §4.19：11 衣/12 肩/13 裤/14 鞋/15 腰带/
   16 项链/17 手镯/18 戒指）未动，仍属“无真服对照”。
3. `[avatar type select]` 多款式装扮的“款式索引”在 61B 记录/行李里没有字段（`[variation]`
   只在 .equ 里），客户端选款行为未解；它和金库镜像问题是独立问题。
4. 本次只修 role 24。其他角色的容器 1 也有装扮（role 6 两件、role 20 八件、role 21 两件），
   但都不是“同槽逐字节镜像”：role 6 是身上穿 39000 帽、容器里另有一件 39172 帽（合法
   “穿着+备用”）；role 20/21 没有穿戴装扮（equipslot 0–8 空），不构成同样问题。

---

## 7. 附：本次产出文件

| 文件 | 说明 |
|---|---|
| `tools/migrate_avatar_slots.py` | 新增。槽位核对 + 镜像去重，默认 dry，`--apply` 写库 |
| `_tmp/avatar-slots.md` | 本报告 |
| `02-模拟服务端/items.db` | 已按 §5 修改（已备份 `items.db.bak-before-slots-20261115-000000`） |

**证据索引（正文引用）**
`01-客户端\Script.pvf`：9 个 `.equ`（路径见 §2 表）；
`tools/bicap4.jsonl:24/79/355/425/478`（真服 subtype0 槽 0–10）、
`:18/73/348/418/471`（真服 type=1 count=0）、`:21/76/357/427/480`（跨账号槽 0=帽、8=肤）；
`_tmp/op2-decode.md` §2/§2.2/§5.1；
`logs/game.log` 2026-11-14 23:57:59–23:59:57（18 次 MOVE_ITEMSPACE + 登录下发）。
