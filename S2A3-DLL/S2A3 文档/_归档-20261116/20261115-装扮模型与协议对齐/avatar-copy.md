# 装扮「拥有 + 穿戴」双份模型 —— 改动报告

- 时间：2026-11-15 00:47（Asia/Shanghai）
- 范围：`02-模拟服务端`（游戏服 7002 的 dnf 包）
- 目标角色：**24 = test01**（DB 里唯一持有规范 9 件的测试号；角色 6/20/21 也有零散装扮，未动）
- 状态：代码 + DB 迁移 + 单测全部完成；**服务端/客户端未启动**（7001/7002 空闲）。
- 结论：装扮穿 = `avatar[X]` **克隆**到 `equipslot[N]`（拥有保留）；脱 = 只清 `equipslot[N]`；
  noti2 装备段恢复发 **0..10**；DB 里 `avatar[0..8]` 与 `equipslot[0..8]` 已是同一批规范 9 件（61 字节逐字段一致）。

---

## 1. 改动清单

### 1.1 `dnf/items.py`（53711 → 58189 字节）

| 行号 | 内容 |
| --- | --- |
| L64-75 | 模块注释：双份模型定案（模型 A/B 两轮实测结论）+ `AVATAR_WEAR_SLOTS = 9` |
| **L78-86** | **新增 `avatar_wear_copy_enabled()`**：读 `AVATAR_WEAR_COPY`，默认 `'1'` |
| L89-97 | `avatar_wear_in_avatar_enabled()` 降级为「单份模型回落」，注释改写 |
| L892-902 | `worn_rows()` 文档改写：equipslot 0-8 = 装扮**穿戴副本**，9-18 = 普通装备 |
| **L981-1012** | **新增 `_avatar_wear_copy()`：穿/脱拷贝语义** |
| L1014-1033 | `_avatar_wear_swap()` 文档改写（现为 `AVATAR_WEAR_COPY=0` 时的回落） |
| **L1041-1075** | `move_item()`：双份模型优先 → 单份模型回落 → 更旧跨容器回落；装备路径未改 |

拷贝语义核心（items.py L993-1012）：

```python
# 穿：容器1[X] -> 容器3[N]（N 在 0..8 = 身体部位）
if s_type == 1 and d_type == 3 and 0 <= d_slot < AVATAR_WEAR_SLOTS:
    item = inv.avatar.get(s_slot)
    if not self._is_avatar_item(item):
        return None                  # 空槽/非装扮：交回旧逻辑（会按原样报错）
    inv.equipslot.set(d_slot, item.clone())   # 克隆；avatar[X] 保留
    self.save(inv)
    return 1, 0
# 脱：容器3[N] -> 容器1[Y]（N 在 0..8 = 身体部位）
if s_type == 3 and d_type == 1 and 0 <= s_slot < AVATAR_WEAR_SLOTS:
    worn = inv.equipslot.get(s_slot)
    if worn is not None and not worn.is_empty():
        if not self._is_avatar_item(worn):
            return None              # 槽里不是装扮（脏数据）：交回旧逻辑，避免丢件
        inv.equipslot.set(s_slot, InvenItem())   # 清空容器 3，avatar 一行不动
        self.save(inv)
    return 1, 0                      # 已是空槽：幂等成功
return None
```

`move_item()` 优先级（items.py L1064-1075）：

```python
# ① 双份模型（默认）：拷贝语义
if avatar_wear_copy_enabled():
    r = self._avatar_wear_copy(inv, src_type, src_slot, dst_type, dst_slot)
    if r is not None:
        return r
# ② AVATAR_WEAR_COPY=0：回退模型 B「容器 1 内部换槽」
if avatar_wear_in_avatar_enabled():
    r = self._avatar_wear_swap(inv, src_type, src_slot, dst_type, dst_slot)
    if r is not None:
        return r
# ③ AVATAR_WEAR_IN_AVATAR=0：更旧的跨容器交换（原代码原样保留）
```

- 装备路径（容器 3 的 9..18 槽）**完全未改**：`_avatar_wear_copy` 只认 `d_slot < 9` / `s_slot < 9`，
  其它槽返回 `None` 走原有逻辑。单测里与改动前 `items.py.bak_before_avatar_model_20261115`
  做了逐字节差分（见 §2.2 D 组）。

### 1.2 `dnf/game.py`（404375 → 404657 字节）

| 行号 | 内容 |
| --- | --- |
| L862-878 | `worn()` 文档改写：恢复发 0..`N2_EQUIP_MAXSLOT`（默认 0-10）；0-8=装扮穿戴副本、9=武器、10=称号 |
| **L1676-1687** | **`noti2_equip_min_slot()` 默认 `'9'` → `'0'`**（`N2_EQUIP_MIN_SLOT=9` 可回退模型 B） |
| L1696-1716 | `noti2_delta_slots()` 文档改写（默认 0 → 穿/脱装扮的槽 0-8 也进增量帧） |

- `worn()` 实现只调 `item_store.worn_rows(role_id)`（**只读 `inv.equipslot`**），再按
  `N2_EQUIP_MIN_SLOT <= slot <= N2_EQUIP_MAXSLOT` 过滤（`N2_EQUIP_MAXSLOT` 默认 10）。
  所以 `equipslot[0..8]`（穿戴副本）与 `equipslot[9..N]`（武器/称号）本来就一起返回，
  **只需把 min 默认改回 0**，没有别的过滤 —— 已确认。
- 穿/脱装扮后会走 `_handle_move_item_space → _refresh_own_equips(rows=…)`，
  `noti2_delta_slots` 因 min=0 重新包含 0-8：穿 = 给槽 N 发新物品号；脱 = 给槽 N 发 0 清槽。

### 1.3 `tools/avatar_copy_migrate.py`（**新增**，27039 字节）

一次性、幂等 DB 迁移。只 `UPDATE inventory` 的 `avatar` / `equipslot` **两列**，
不经过 `ItemStore.save()`，所以背包/宠物/cargo/金币/其它角色行在字节层面不会被重写。

```text
python tools\avatar_copy_migrate.py --dry                    # 只看差异（读临时副本，不改真库）
python tools\avatar_copy_migrate.py --dump-pre               # 导出两列回退快照 _tmp/avatar-copy-pre.json
python tools\avatar_copy_migrate.py --apply                  # 迁移（自动先建 items.db.bak-avatar-copy-<时间>）
python tools\avatar_copy_migrate.py --apply --dump-pre       # 迁移 + 回退快照（本次实际用法）
python tools\avatar_copy_migrate.py --restore _tmp\avatar-copy-pre.json   # 精确回退两列
```

- 规范 9 件常量（`CANONICAL_AVATAR_IDS`，L61-71）：
  `2684078 / 39400 / 39800 / 2684603 / 41000 / 41800 / 40200 / 2684857 / 42200`（槽 0..8）。
- 目标构造：`avatar[0..8]` 逐槽对齐规范件（本槽已对→保留原记录；缺→从容器 1 其它槽找同 itemId 的记录克隆）；
  `equipslot[0..8] = avatar[0..8].clone()`；其余槽 1:1 复制原样。
- 末尾强制：`PRAGMA wal_checkpoint(TRUNCATE)` + 重新 SELECT 读回校验（不信内存副本），
  并比对「其它槽 / 其它容器 / 货币列 / 其它角色行」逐槽逐列未变。
- 回退快照 `_tmp/avatar-copy-pre.json` 保存两列 BLOB 原始 hex + 逐槽 hex，
  `--restore` 写回后**逐字节读回校验**（已在副本上验证）。
- 默认 `--charac-no 24`；其它号要迁的话显式加 `--charac-no N`（脚本幂等）。

### 1.4 开关总表

| 环境变量 | 默认 | 作用 |
| --- | --- | --- |
| `AVATAR_WEAR_COPY` | `1` | `=1` 双份拷贝语义（本次上线）；`=0` 回退模型 B「容器 1 内部换槽」 |
| `AVATAR_WEAR_IN_AVATAR` | `1` | 仅 `AVATAR_WEAR_COPY=0` 时生效；`=0` 再回退更旧的跨容器交换 |
| `N2_EQUIP_MIN_SLOT` | `0` | noti2 装备段最小槽；默认发 0..10；`=9` 回退模型 B（只发 9..10） |
| `N2_EQUIP_MAXSLOT` | `10` | noti2 装备段最大槽（未改） |

---

## 2. 自检

### 2.1 `py_compile`

```
python -m py_compile dnf\items.py dnf\game.py tools\avatar_copy_migrate.py
→ exit=0  (PY_COMPILE OK)
```

`dungeon.py` / `crypto.py` **未改**：mtime 仍为 2026-11-15 00:02:33 / 2026-11-14 23:49:40
（本次改动时间 00:42）；任务要求不碰这两文件，已遵守。

### 2.2 单测：**40 PASS / 0 FAIL**（`python _tmp\test_avatar_copy.py`）

原始日志：`_tmp\logs\unittest.log`。直接调 `ItemStore.move_item`（真函数，假模板表），
A~F 六组断言：

```
[A] 穿 容器1[3] -> 容器3[3]（拷贝语义）
  PASS 返回 error=0
  PASS avatar[3] 仍在（拥有不消失）
  PASS equipslot[3] 有同 itemId 克隆
  PASS 两份 61 字节逐字段一致
  PASS avatar 容器逐字节未变
  PASS equipslot[9..] 未动

[B] 穿 容器1[21](40600) -> 容器3[4]
  PASS 返回 error=0
  PASS equipslot[4] 变成 40600
  PASS avatar[4] 不变（仍 2684078）
  PASS avatar[21] 不变（仍 40600）
  PASS avatar 容器逐字节未变

[C] 脱 容器3[4] -> 容器1[21]
  PASS 返回 error=0
  PASS equipslot[4] 已清空
  PASS avatar[21] 仍在（仍 40600）
  PASS avatar[4] 仍 2684078
  PASS avatar 容器逐字节未变
  PASS equipslot 已全空（本例只穿过 4 号槽）

[E] AVATAR_WEAR_COPY=0 回落（模型 B：容器 1 内部交换）
  PASS 返回 error=0（1[21]→3[4] 翻成 avatar[21]<->avatar[4]）
  PASS avatar[4] 变成 40600（交换）
  PASS avatar[21] 变成 2684078（交换）
  PASS equipslot[4] 仍为空（旧实现不写容器 3）
  PASS 旧实现同槽 1[3]->3[3] 成功且数据不动

[D] 装备回归：与改动前 items.py 逐字节一致（旧实现=dnf\items.py.bak_before_avatar_model_20261115）
  PASS 0[9]  -> 3[9] 穿戴 18113：返回 (moved,error) 一致
  PASS 0[9]  -> 3[9] 穿戴 18113：五个容器编码逐字节一致
  PASS 3[9]  -> 0[9] 脱下：返回 (moved,error) 一致
  PASS 3[9]  -> 0[9] 脱下：五个容器编码逐字节一致
  PASS 0[10] -> 3[10] 装备互换(两格都有件)：返回 (moved,error) 一致
  PASS 0[10] -> 3[10] 装备互换(两格都有件)：五个容器编码逐字节一致
  PASS 装备路径与装扮开关无关（先穿后脱两开关一致）

[F] noti2：N2_EQUIP_MIN_SLOT 默认 0 / worn() 槽位 / 包体槽号
  PASS N2_EQUIP_MIN_SLOT 默认 = 0（恢复发 0..10）
  PASS delta 1[21]→3[4] 含槽 4
  PASS delta 3[4]→1[21] 含槽 4
  PASS delta 装备 0[9]→3[9] 含槽 9
  PASS delta 0[10]→3[10] 含槽 10
  PASS worn() 同时返回 0-8（穿戴）与 9..N（武器/称号）
  PASS worn() 槽 0..8 物品号 = 规范 9 件
  PASS noti2 装备段条数 = 10（0-9）
  PASS noti2 装备段槽号 = 0..9
  PASS noti2 槽 0..8 物品号 = 规范 9 件
  PASS noti2 槽 9 = 武器 27000

结果：PASS=40  FAIL=0
```

> noti2 实测包体：`noti2_own_body(...)` 装备段 `count=10`，槽号 0..9
> （0-8 = 装扮穿戴副本 2684078…42200，9 = 武器 27000；10 = 称号槽当前为空所以不发）。
> 「发 0-10」是允许范围；有件才会出行。

### 2.3 DB 迁移：前后对照

命令（真库，角色 24）：

```
python tools\avatar_copy_migrate.py --apply --dump-pre --dump-path _tmp\avatar-copy-pre.json
→ exit=0，自动备份 items.db.bak-avatar-copy-20261115-004705
```

迁移前 `items.db` 主文件 sha256（先把旧 WAL checkpoint 后的真实运行态）：
`b8145de99d7c9926b1be556aa5ed4642b484e2d4977d48e2637084617bdd19d2`

`avatar`（容器 1）0..8：

| 槽 | 迁移前 | 迁移后 | 来源 |
| --- | --- | --- | --- |
| 0 | 2684078 | 2684078 | 本槽 |
| 1 | 39400 | 39400 | 本槽 |
| 2 | 39800 | 39800 | 本槽 |
| 3 | 2684603 | 2684603 | 本槽 |
| 4 | **(空)** | **41000** | 容器1[9]（本轮末次拖拽把它拖到 9 了） |
| 5 | 41800 | 41800 | 本槽 |
| 6 | 40200 | 40200 | 本槽 |
| 7 | 2684857 | 2684857 | 本槽 |
| 8 | 42200 | 42200 | 本槽 |

`equipslot`（容器 3）0..8：迁移前全空 → 迁移后 = 上面 9 件的**克隆**（逐槽 61 字节一致：

| 槽 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| itemId | 2684078 | 39400 | 39800 | 2684603 | 41000 | 41800 | 40200 | 2684857 | 42200 |

未动的部分（逐槽校验通过）：

- `equipslot[9]=27000`（武器）、`equipslot[10]=(空)`、`equipslot[11..18]=10000/14000/12000/18000/16000/20001/22001/24001`
- `avatar[9]=41000, avatar[10]=2684731, avatar[11]=40600, avatar[21]=2684603, avatar[22]=2684733`
- 金币 3167220、coin 1、pay_coin 0、event_coin 0、cargo_capacity 0 全未变
- `inventory` sha256 `b83424fbb220de3d…`（同迁移前）、`creature` `6c99b1f0a687a905…`、`cargo` `ade759c579ee9d24…`
- 其它 24 个角色行逐列未变（脚本内 `snapshot_all_rows` 对比）

BLOB 级变化：

| 列 | 迁移前 | 迁移后 |
| --- | --- | --- |
| `avatar` BLOB | 92 字节 sha256 `91b50c5b10820162…` | 91 字节 sha256 `759d2985ca425e67…` |
| `equipslot` BLOB | 78 字节 sha256 `608b0eb2f52bc5d4…` | 122 字节 sha256 `e5fdfeefe3c85197…` |

**新 `items.db` sha256**：

```
d0906aac8fd4f45e469f3ad41b994f7168f42abef6c28b691cbeacbe7bc59b88
前 12 位 = d0906aac8fd4
```

`items.db-wal` = 不存在（checkpoint 已并回主库）；`items.db` 20480 字节。

独立读回校验（`_tmp\verify_db_after.py`，不 import 迁移脚本）：

```
RESULT: PASS
avatar[0..8] 与 equipslot[0..8] 逐槽 61 字节一致 = YES × 9
inventory / creature / cargo 与迁移前快照 sha256 一致 = True
equipslot[9..] / avatar[9..] 与迁移前快照 hex 一致 = True
```

幂等复跑（真库）：

```
python tools\avatar_copy_migrate.py --dry
→ avatar/equipslot 变动槽：0 个，「已经是目标状态（幂等）：不写库」
→ 复跑前后 items.db sha256 均 = D0906AAC8FD4…（未改文件）
```

### 2.4 回退验证（在迁移后 DB 的副本上真跑，未动真库）

```
copy items.db → _tmp\restoretest\items.db
python tools\avatar_copy_migrate.py --db _tmp\restoretest\items.db \
       --restore _tmp\avatar-copy-pre.json
→ 读回逐字节一致 [OK]
再 --dry：
→ avatar 变动槽 [4]、equipslot 变动槽 [0..8] 重新出现（= 已回到迁移前状态）
→ avatar blob 92B sha 91b50c5b… / equipslot blob 78B sha 608b0eb2…（与迁移前完全一致）
```

---

## 3. 风险 / 复测注意事项

1. **`avatar[9]=41000` 是重复件（按任务「其它槽一律不动」保留）**。
   实测发现任务给的备份 `items.db.bak-before-avatar-copy-20261115-003805` **只复制了 items.db
   主文件、没带 -wal**：它读到的是 00:33:26 的状态（avatar[4]=41000、avatar[9]=2684733、
   avatar[22]=空）；而真实运行态 WAL 里还记着 00:36:32~39 客户端把 0..8 全拖了一遍
   （结果 avatar[4]=空、41000 跑到 avatar[9]、2684733 跑到 avatar[22]）。
   本次迁移以**真实运行态**为准：只把 `avatar[0..8]` 补成规范 9 件（41000 从 avatar[9]
   克隆回 4），`avatar[9]` 按任务要求**没动** → 装扮页「拥有」里 41000 会看到两份
   （2684603 本来就有 3 和 21 两份，多款式件可能有先例）。若要去重，需另做一步
   （清 avatar[9] 后重跑迁移即可，脚本幂等；但没有实测前不建议动）。
2. **复测启动环境**：`noti13 listType=1`（拥有通道）只在 `AVATAR_TEST > 0` 时下发
   （`game.py` L6155，默认 0 = 不发），上一轮实测就是外部设了 `AVATAR_TEST` 才有 10 行装扮表。
   复测时保持和上一轮相同的启动环境（如 `AVATAR_TEST=40`），并**不要**设
   `AVATAR_WEAR_COPY=0`、`N2_EQUIP_MIN_SLOT=9`、`AVATAR_WEAR_IN_AVATAR=0`。
3. **noti13 0x0b（身上列表）通道未改，但现在会包含 equipslot 0-8 的装扮行**：
   `worn_bag()` 直接读 equipslot，迁移后 0-8 有件。当前 `dungeon_mode.txt`：
   `n13_worn=on`、`worn_skip_avatar_select=off`、`WORN13`/`WORN_LIST_EVERY` 默认 → 登录只发一次。
   若复测出现金库镜像/外观被 0x0b 覆盖等旧问题，用这些实验开关排查（本次未动该通道）。
4. **noti2 增量帧依赖配置**：`_refresh_own_equips` 需要 `dungeon_config.n2own` 与
   `equip_refresh=on`（dungeon_mode.txt 现为 on），否则穿/脱后不发 noti2 增量帧。
5. **只迁了角色 24**。角色 6/20/21 也有零散 avatar 数据（0/9/10 槽等），未迁移；
   若要用别的号复测，先 `python tools\avatar_copy_migrate.py --charac-no N --dry` 看差异再 `--apply`。
6. 旧库/新角色在 `avatar[0..8]` 不规范时，穿装扮会因 `avatar[X]` 为空走回旧逻辑
   （不写 equipslot）→ 表现是「穿不上/不换外观」，需先跑迁移。
7. 迁移脚本默认要求**服务端已停**（本次执行时 7001/7002 空闲、无 python 进程）；
   若服务端在跑，先停再跑（WAL 写冲突会报 busy）。

---

## 4. 交付文件

| 文件 | 说明 |
| --- | --- |
| `dnf/items.py` | 拷贝语义 + `AVATAR_WEAR_COPY` 开关（旧实现保留在回落路径） |
| `dnf/game.py` | `noti2_equip_min_slot()` 默认 0；`worn()` / `noti2_delta_slots()` 文档 |
| `tools/avatar_copy_migrate.py` | **新增**：DB 迁移（`--dry/--apply/--dump-pre/--restore`，幂等） |
| `_tmp/avatar-copy.md` | 本报告 |
| `_tmp/avatar-copy-pre.json` | 迁移前 avatar/equipslot 两列逐字节回退快照 |
| `_tmp/test_avatar_copy.py` + `_tmp/logs/unittest.log` | 单测脚本与 40 PASS 日志 |
| `_tmp/verify_db_after.py` + `_tmp/logs/verify-after.log` | 迁移后独立读回校验 |
| `_tmp/logs/real-apply.log` | 真库迁移完整日志（前后对照 + 校验） |
| `_tmp/db-backup-before-avatar-copy-20261115-003858/` | 动手前的完整备份（items.db + -wal + -shm） |
| `items.db.bak-avatar-copy-20261115-004705` | 脚本自动生成的迁移前整库备份（checkpoint 后，可直接还原） |

**回退方式**（任选其一）：

```text
# a) 精确回退两列（推荐，字节级）
python tools\avatar_copy_migrate.py --restore _tmp\avatar-copy-pre.json

# b) 整库还原到迁移前（停服后，删掉 -wal/-shm）
copy items.db.bak-avatar-copy-20261115-004705 items.db
del items.db-wal items.db-shm   （不存在则忽略）

# c) 更早的任务备份（注意：它没带 -wal，只到 00:33:26 状态）
copy items.db.bak-before-avatar-copy-20261115-003805 items.db
```

回退后 `items.db` 的 sha256 不会等于迁移前那个（SQLite 重写页布局），
但两列数据字节级一致（`--restore` 会读回校验并打印 `[OK]`）。
