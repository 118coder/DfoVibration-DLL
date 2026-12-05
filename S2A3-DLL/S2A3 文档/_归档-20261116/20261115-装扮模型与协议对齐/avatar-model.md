# 装扮数据模型改动报告（穿戴态迁入装扮容器 1 的 0–8 槽）

> 生成：2026-11-15 00:2x–01:0x（本地） · 子智能体：`avatar-model`
> 改动范围：`02-模拟服务端\dnf\items.py`、`02-模拟服务端\dnf\game.py`、新增 `tools\avatar_model_migrate.py`、`02-模拟服务端\items.db`
> **未改** `dnf/dungeon.py`、`dnf/crypto.py`；**未启动**服务端/客户端（实测时 7001/7002 无监听、无 python 进程）。
> 项目根 = `<USERPROFILE>\Desktop\DNF-5.382-完整打包-20261109-141404`；工作目录 = `<USERPROFILE>\Documents\deepseek-harness\default-workspace`（`tools\`、`_tmp\` 都在工作目录下）。

---

## 0. 结论速览（5 条）

1. **代码（items.py）**：装扮（`item_type==8`）的穿/脱改成**装扮容器(1) 内部换槽** ——
   `容器1[X] → 容器3[N]`（穿）与 `容器3[N] → 容器1[X]`（脱）都翻成 `avatar[X] ↔ avatar[N]`
   互换，`X==N` 按成功应答且不动数据；装备（容器 3 的 9–18 槽）与其它容器移动走原逻辑。
   开关 `AVATAR_WEAR_IN_AVATAR=0` 回退旧行为（默认 1）。
2. **代码（game.py）**：`worn()` 默认**只发 9..10 槽**（武器/称号），不再把 0–8 行塞进 noti2
   装备段；`N2_EQUIP_MIN_SLOT=0` 回到 0..10。顺带把 noti2 的**增量帧** `noti2_delta_slots()`
   也按同一开关过滤，避免穿/脱装扮时 incremental noti2 又把 0–8 槽发回客户端。
3. **DB 迁移**：role 24（test01）`equipslot[0..8]` 的 9 件**按同槽号**搬回 `avatar[0..8]`，
   `equipslot[0..8]` 清空；`avatar[21]=2684603`、`avatar[9..11]`、`equipslot[9]`、
   `equipslot[11..18]`、背包、金币/点券/复活币、仓库 cargo、宠物、其它角色行**逐槽逐列未动**。
4. **自检**：`py_compile` 3/3 通过；**单测 9/9 PASS**（含"装备移动序列旧代码 vs 新代码逐字节差分"）；
   独立读回校验 PASS（含 ItemStore 读回）。
5. **新 DB** `sha256 = e705a6b279cb019791d666b61f55907637c32d1becf72fb92a252ef1764b3e8e`
   （**前 12 位 = `e705a6b279cb`**，20,480 B）。回退见 §6。

---

## 1. 前提（用户实测结论，本报告不推翻）

把 `equipslot 0–8` 归位成规范 9 件、并让 `noti2` 发全量 10 行之后，用户实测**身上依旧没有
装扮外观**；历史对照：装扮容器 1 里曾有 9 件时外观能显示（只是槽位内容被交换搞错）。

→ **外观不是 noti2 装备段驱动的，而是 op13 `listType=1`（装扮容器 1 的 0–8 槽）驱动的。**
本报告据此把"穿戴态"落到 `avatar[0..8]`，并让 noti2 装备段只保留 9..10 行。

---

## 2. 代码改动

### 2.1 `02-模拟服务端\dnf\items.py`（1068 → 1147 行，+90/−11）

| 位置（新行号） | 内容 |
|---|---|
| **L64–L79** | 新增常量 `AVATAR_WEAR_SLOTS = 9`（装扮容器 0–8 = 穿戴位）与新开关 `avatar_wear_in_avatar_enabled()`（`AVATAR_WEAR_IN_AVATAR`，默认 1） |
| **L932–L943** | `_is_avatar_item(item)`：判定该格是否装扮（`item_type==8`；老记录 `item_type` 为 0 时用 PVF 模板兜底） |
| **L945–L955** | `_avatar_swap(inv, slot_a, slot_b)`：装扮容器内部两槽互换；同槽直接 `return 1, 0`（成功、不动数据） |
| **L957–L980** | `_avatar_wear_swap(...)`：把穿（`1[X]→3[N]`，N∈0..8）与脱（`3[N]→1[X]`）翻成 `avatar[X] ↔ avatar[N]`；不是装扮/不是 0–8 返回 `None` 交回旧逻辑 |
| **L982–L1010** | `move_item()`：更新文档说明；在 `inv = self.load()` 后挂钩 —— 开关开时先走 `_avatar_wear_swap`，命中即返回；未命中继续旧逻辑（旧 2026-11-14 重定向/交换代码完整保留，作为回退/迁移前旧库的 fallback） |

**行为矩阵（新模型默认）**

| 请求（cmd19 规范化后） | 结果 |
|---|---|
| `容器1[X] → 容器3[N]`，`0≤N≤8`，`avatar[X]` 是装扮 | `avatar[X] ↔ avatar[N]` 互换；`equipslot` 一行不动；返回 `(1, 0)` |
| 同上且 `X == N` | 成功应答 `(1, 0)`，数据不动（客户端只是把该槽标记成穿上） |
| `容器3[N] → 容器1[X]`，`0≤N≤8`，`avatar[N]` 是装扮（脱下） | `avatar[N] ↔ avatar[X]` 互换；`equipslot` 不动；返回 `(1, 0)` |
| 旧库（迁移前）：`avatar[N]` 空、`equipslot[N]` 是装扮 | 交回旧逻辑（旧重定向/跨容器交换），不破坏旧数据 |
| `容器0[x] → 容器3[9]` 等装备移动（槽 9–18） | **行为与改动前完全一致**（差分单测证明） |
| 装扮容器里不是装扮的物品（异常数据） | 交回旧逻辑，不误改 |
| `AVATAR_WEAR_IN_AVATAR=0` | 完全不进新函数，行为 = 改动前 |

### 2.2 `02-模拟服务端\dnf\game.py`（7442 → 7453 行，+31/−20）

| 位置（新行号） | 内容 |
|---|---|
| **L862–L883** | `worn()`：删除旧的 `_probe/worn_avatar.txt` 死代码；改为 `_minslot = noti2_equip_min_slot()`，只返回 `_minslot ≤ slot ≤ _maxslot` 的行。默认 `_minslot=9`、`_maxslot=10` → **只发 9/10 槽** |
| **L1675–L1686** | 新增 `noti2_equip_min_slot()`：读 `N2_EQUIP_MIN_SLOT`（默认 9，非法值回落 9） |
| **L1693–L1712** | `noti2_delta_slots()`：增量帧过滤条件改为 `_min ≤ _value ≤ 0xFF`，默认不再把容器 3 的 0–8 槽算进 noti2 增量帧（`N2_EQUIP_MIN_SLOT=0` 回到旧行为） |

**开关**

| 环境变量 | 默认 | 作用 |
|---|---|---|
| `AVATAR_WEAR_IN_AVATAR` | `1` | `0` = 回退旧的"装扮穿戴落 equipslot 0–8 / 跨容器交换"逻辑 |
| `N2_EQUIP_MIN_SLOT` | `9` | noti2 装备段（含增量帧）最小槽号；`0` = 回到旧行为（发 0..`N2_EQUIP_MAXSLOT`） |
| `N2_EQUIP_MAXSLOT` | `10`（原有） | 未改，保留上限 |

> 未改 `dungeon.py` / `crypto.py`；`_send_login_item_lists()`、`noti13 0x0b/0x0b`、`AVATAR_TEST`
> 等既有路径一律未动（`AVATAR_TEST` 控制登录时是否发 op13 `listType=1`，验证外观时需照旧设置）。

---

## 3. 自检

### 3.1 py_compile（3 个文件）

```
python -m py_compile dnf/items.py dnf/game.py tools/avatar_model_migrate.py
→ py_compile exit=0   （items/game 也额外带上 crypto.py/dungeon.py 编译过，未改动）
```

### 3.2 单测（直接调函数，不开进程；每条用独立临时 items.db）

脚本：`_tmp\avatar_model_selftest.py`（日志 `_tmp\avatar-model-selftest.log`）

| # | 用例 | 断言 | 结果 |
|---|---|---|---|
| A | 装扮 `容器1[3] → 容器3[3]`（同槽） | `error=0`；`avatar[3]` 不变；`equipslot[3]` 仍空；两个容器 BLOB 逐字节不变 | ✅ ok |
| B | 装扮 `容器1[21] → 容器3[4]`（跨槽） | `avatar[4]=2684603`；`avatar[21]=41000`（交换）；`equipslot[4]` 空 | ✅ ok |
| C | 反向 `容器3[4] → 容器1[21]`（脱下）+ 同槽反向 | `avatar[21]=41000`；`avatar[4]` 空；同槽反向成功且数据不动 | ✅ ok |
| D | 装备 `容器0[10] → 容器3[9]` 及反向/互换 | 与改动前一致（落 9 槽、脱下回背包、两件互换） | ✅ ok |
| E | `AVATAR_WEAR_IN_AVATAR=0` | 回退旧行为：件落 `equipslot[4]`、`avatar[21]` 清空 | ✅ ok |
| F | `worn()` | 默认只返回 `[9, 10]`；`N2_EQUIP_MIN_SLOT=0` 返回 `[0..10]` | ✅ ok |
| G | `noti2_delta_slots()` | 默认 `(1,21→3,4)=[]`、`(0,10→3,9)=[9]`；开关 0 时 `(1,21→3,4)=[4]` | ✅ ok |
| H | 装扮容器里的非装扮物品 | 交回旧逻辑、不误改 | ✅ ok |
| I | **装备差分**：同一组 4 次装备移动，旧代码（`items.py.bak_before_avatar_model_20261115`）vs 新代码 | 最终 `inventory`/`equipslot` 逐字节 + 返回码完全一致 | ✅ ok |

```
test_a_avatar_wear_same_slot_is_noop_success ... ok
test_b_avatar_wear_cross_slot_swaps_inside_avatar ... ok
test_c_avatar_unwear_reverse_swaps_inside_avatar ... ok
test_d_equipment_behavior_unchanged ... ok
test_e_switch_off_restores_legacy_cross_container_swap ... ok
test_f_worn_slots_switch ... ok
test_g_noti2_delta_slots_switch ... ok
test_h_non_avatar_item_in_avatar_container_falls_back ... ok
test_i_equipment_differential_old_vs_new ... ok
----------------------------------------------------------------------
Ran 9 tests in 0.444s
OK
```

### 3.3 DB 迁移前后对照（role 24 = test01）

**迁移前**（`items.db` sha256 `0d0346d5…`，与 lead 备份同 sha）：

```
equipslot(容器3) 0-8: slot0:2684078 slot1:39400 slot2:39800 slot3:2684603 slot4:41000
                      slot5:41800 slot6:40200 slot7:2684857 slot8:42200
equipslot(容器3) 9-18: slot9:27000 slot11:10000 slot12:14000 slot13:12000 slot14:18000
                       slot15:16000 slot16:20001 slot17:22001 slot18:24001
avatar(容器1):         slot9:2684733 slot10:2684731 slot11:40600 slot21:2684603
背包(容器0) 14 件、宠物 slot0:63022、仓库空、money=3167220 coin=1
```

**迁移后**（脚本 `tools\avatar_model_migrate.py --apply` 输出）：9 条 `MOVE equipslot[N] → avatar[N]`（N=0..8，同槽号），

| avatar 槽 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|---|
| 部位 | 帽 | 发 | 脸 | 衣 | 裤 | 鞋 | 胸 | 腰 | 肤 |
| itemId | 2684078 | 39400 | 39800 | 2684603 | 41000 | 41800 | 40200 | 2684857 | 42200 |
| 61B sha[0:16] | 78e4d4cf52683ff1 | f04b3f054f800db5 | 323d2243d7478ede | 7da3352e81764cf7 | eb53a10be78504e9 | 9b124e8eac614b96 | b8676cb7effffc4c | 97f9813206cb3e8d | be9a9726e356fa9c |

```
avatar[0..8]  = 上表 9 件（各槽 61B 记录 == 迁移前 equipslot 同槽记录，逐字节核对 OK）
equipslot[0..8] = 全空
avatar 其余    = slot9:2684733 slot10:2684731 slot11:40600 slot21:2684603（原样）
equipslot 其余 = slot9:27000 slot11..18 原样
背包/宠物/仓库/cargo/金币/点券/复活币 = 逐 BLOB 一致
其它角色行（两张表逐列指纹） = 全部未变
```

**独立读回校验**（`_tmp\avatar_model_readback.py`，只读 + 备份逐槽对照 + ItemStore 读回）：

```
[1] avatar[0..8] 9 件逐槽 OK
[2] equipslot[0..8] 剩余: [] → 全空 OK
[3] money/coin/pay_coin/event_coin/inventory/creature/cargo/cargo_capacity 未变 OK
    equipslot[9..22] 逐槽 61B: 未变 OK
    avatar[9..39] 逐槽 61B : 未变 OK
    avatar[0..8] == 迁移前 equipslot[0..8] 逐槽 61B: OK
    role 24 inventory 行变化列: ['equipslot', 'avatar']（只允许这两列）
    其它角色行/其它列对照: 全部未变 OK
[4] ItemStore 读回：avatar slot0-8 = 上表 9 件；equipslot = slot9/11..18；货币一致
[PASS] 独立读回校验全部通过
```

---

## 4. 迁移脚本 `tools\avatar_model_migrate.py`（新增，766 行）

用法：

```
python tools\avatar_model_migrate.py --dry              # 只读盘点 + 打印计划（默认）
python tools\avatar_model_migrate.py --apply            # 写库（先自动做一致性备份）
python tools\avatar_model_migrate.py --dry --dump-pre   # 额外打印迁移前 blob 快照（base64，精确回退）
python tools\avatar_model_migrate.py --all-roles        # 迁移所有角色行（默认只 role 24）
```

* 规则：对 slot 0..8，`equipslot` 里的装扮按**同槽号**搬进 `avatar`；目标槽已有逐字节相同副本时
  只清 equipslot（DROP_DUP，不丢数据）；目标槽被别的装扮占着时先把占位件挪到空闲"拥有槽"
  （9..39，跳过保留槽 21/26）再搬（RELOCATE）；非装扮一律不动并报冲突（不猜）。
* **幂等**：迁移后再跑 `--dry`/`--apply` 都输出"已是目标状态…无需迁移/无事可做"，库 sha256 不变
  （已在临时副本和线上库上各验证一次）。
* 只 UPDATE 目标 role 的 `equipslot`/`avatar` 两列，SQL 里带原 BLOB 做乐观并发校验；写完
  `PRAGMA wal_checkpoint(TRUNCATE)`；读回失败自动用备份整体回滚。
* 验证时的读回在**临时副本**上做（并临时禁用 `normalize_home_slots`，避免无 PVF 模板时误挪背包），
  线上 `items.db` 读回前后 sha256 一致 → 读回不改库。
* 日志：`_tmp\avatar-model-migrate-dry.log`、`_tmp\avatar-model-migrate-apply.log`。

**范围说明**：默认只迁 `role 24`（test01，`characters.json` 里唯一的测试角色）。盘点时发现
DB 里还有一条**孤儿行 role 6**（不在 characters.json）也有 1 件装扮在 `equipslot[0]`
（且 `avatar[0]=39172` 占位，需 RELOCATE）：默认**不动**（避免越权改范围外数据），
`--all-roles` 可一并迁移（dry 计划：`RELOCATE avatar[0]→avatar[9]` + `MOVE equipslot[0]→avatar[0]`）。

---

## 5. sha256 / 文件

| 文件 | 大小 | sha256 |
|---|---|---|
| 迁移前 `items.db`（= lead 备份） | 20,480 | `0d0346d54b679d4dc9dfa3fddb969ec2e510080e6c53e31dab6e7a0cde40fe76` |
| **迁移后 `items.db`** | 20,480 | **`e705a6b279cb019791d666b61f55907637c32d1becf72fb92a252ef1764b3e8e`** |
| 脚本自动备份 `items.db.bak-before-avatar-model-migrate-20261115-003326` | 20,480 | `852154582584ad191e08c98ec0367a42456171093572f5a367c06ef760665f90`（逻辑内容与 lead 备份逐容器一致，已验证） |
| lead 备份 `items.db.bak-before-avatar-model-20261115-002801` | 20,480 | `0d0346d54b679d4dc9dfa3fddb969ec2e510080e6c53e31dab6e7a0cde40fe76` |

**新 DB sha256 前 12 位 = `e705a6b279cb`**。`items.db-wal` 为 0 B（已 checkpoint），无未落盘数据。

---

## 6. 回退方法

1) **整库回退（最省事，回到本轮改动前）**：

```cmd
copy /Y "<USERPROFILE>\Desktop\DNF-5.382-完整打包-20261109-141404\02-模拟服务端\items.db.bak-before-avatar-model-20261115-002801" ^
        "<USERPROFILE>\Desktop\DNF-5.382-完整打包-20261109-141404\02-模拟服务端\items.db"
del "<USERPROFILE>\Desktop\DNF-5.382-完整打包-20261109-141404\02-模拟服务端\items.db-wal"
del "<USERPROFILE>\Desktop\DNF-5.382-完整打包-20261109-141404\02-模拟服务端\items.db-shm"
```

（自动备份 `items.db.bak-before-avatar-model-migrate-20261115-003326` 同样可整库回退，逻辑内容与 lead 备份一致。）

2) **精确回退（只还原 role 24 那一行）**：用 `--dump-pre` 打印的 base64 快照
（已存 `_tmp\avatar-model-migrate-dry.log`）还原 `inventory`/`charac_inven_expand` 两行的对应 BLOB。

3) **代码回退（不换 DB，仅恢复旧行为）**：启动服务端前设

```cmd
set AVATAR_WEAR_IN_AVATAR=0
set N2_EQUIP_MIN_SLOT=0
```

或直接恢复备份文件：`02-模拟服务端\dnf\items.py.bak_before_avatar_model_20261115`、
`02-模拟服务端\dnf\game.py.bak_before_avatar_model_20261115`。
⚠ 只回退代码不回退 DB 时，DB 里装扮已在 `avatar[0..8]`，旧逻辑会把"穿上"又交换回 equipslot
——要完整回到旧模型请**代码 + 整库一起回退**（先删新服务端进程/DB 句柄再覆盖）。

---

## 7. 风险 / 待实测（重要）

1. **换装后的外观即时刷新未改**：cmd19 处理后原逻辑补发 `noti13 type=0` 背包 + `0x0b` 身上列表，
   而**不重发 op13 `listType=1`**；noti2 增量帧现在也不再带 0–8。所以"穿上装扮立刻变装"是否生效
   依赖客户端本地行为 —— 若用户实测发现穿上后不立刻刷新，**重选/重登后应正常**
   （登录会按 `AVATAR_TEST=n` 发 `listType=1`）。如需即时刷新，下一步可在 avatar 移动后补发一次
   `listType=1`（本轮按任务范围未做，避免动 login/item-list 时序）。
2. **`AVATAR_TEST` 环境**：登录时 op13 `listType=1` 只在 `AVATAR_TEST>0` 时发送（既有逻辑，未改）。
   用户实测外观时需保持与决定性实验相同的 env（例如 `AVATAR_TEST=10`），否则容器 1 不会下发，
   外观必为空。
3. **装扮栏 0–8 的语义**：现在 `avatar_rows()` 会把 0–8 的 9 件作为 `listType=1` 行下发；
   客户端是否把它们同时显示在"装扮页拥有列表"里、是否影响拖拽 UI，需用户实测确认（数据层已对齐实验前提）。
4. **`avatar[21]` 仍是 2684603 的重复件**（与穿戴中的衣同 itemId，按任务要求未动）；同理
   `avatar[9]=2684733`、`avatar[10]=2684731`、`avatar[11]=40600` 是"拥有"备用品，未动。
5. **孤儿行 role 6** 仍保留旧模型数据（不在 characters.json，登录不到），默认未迁；见 §4。
6. **`N2_EQUIP_MIN_SLOT` 同时影响 noti2 增量帧**：这是为了让装备段彻底不再出现 0–8（与任务依据一致）；
   `=0` 时两者一起回退，不会出现"只回退一半"的状态。
7. 未做端到端登录/穿脱实测（按要求不启动服务端/客户端）；以上均为函数级 + DB 层验证。

---

## 8. 复现/复核命令

```cmd
:: 单测（9 条）
python _tmp\avatar_model_selftest.py -v

:: DB 迁移（dry / 幂等检查 / apply）
python tools\avatar_model_migrate.py --dry
python tools\avatar_model_migrate.py --dry --dump-pre
python tools\avatar_model_migrate.py --apply

:: 迁移后独立读回（只读）
python _tmp\avatar_model_readback.py

:: py_compile
python -m py_compile 02-模拟服务端\dnf\items.py 02-模拟服务端\dnf\game.py tools\avatar_model_migrate.py
```

## 9. 改动文件清单

| 文件 | 状态 |
|---|---|
| `02-模拟服务端\dnf\items.py` | 修改（+90/−11；L64–79、L932–1010） |
| `02-模拟服务端\dnf\game.py` | 修改（+31/−20；L862–883、L1675–1712） |
| `tools\avatar_model_migrate.py` | **新增**（766 行，`--dry/--apply/--dump-pre/--all-roles/--role/--db`） |
| `02-模拟服务端\items.db` | 迁移（sha256 `e705a6b279cb…`） |
| `02-模拟服务端\items.db.bak-before-avatar-model-migrate-20261115-003326` | 脚本自动备份（新增） |
| `02-模拟服务端\dnf\items.py.bak_before_avatar_model_20261115`、`game.py.bak_before_avatar_model_20261115` | 改动前代码备份（新增） |
| `_tmp\avatar_model_selftest.py` / `_tmp\avatar_model_readback.py` / `_tmp\avatar-model-*.log` / `_tmp\avatar-model-diff.txt` | 验证脚本/日志（新增） |

未改动：`dnf/dungeon.py`、`dnf/crypto.py`、`characters.json`、背包/仓库/宠物/货币数据、其它角色行。
