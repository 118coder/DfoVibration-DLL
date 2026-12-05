# -*- coding: utf-8 -*-
r"""worn_reset.py — role 24 (test01)「已穿戴装扮」归位。

背景
----
用户在游戏里反复穿脱，把 9 件装扮在 equipslot（身上，容器 3）的 0-8 槽和
avatar（拥有容器，容器 1）之间来回交换，结果 equipslot 0-8 的槽位已经不是
原来的部位（例如 equipslot[3] 放的是 40600 而不是规范要求的 2684603）。

规范（由 .equ 的 [equipment type] + 真服 op2 subtype0 抓包交叉验证）
--------------------------------------------------------------------
「已穿戴装扮」在 equipslot 的固定槽位::

    0=帽 2684078    1=发 39400     2=脸 39800     3=衣 2684603
    4=裤 41000      5=鞋 41800     6=胸 40200     7=腰 2684857
    8=肤 42200
    9=武器 27000（不动）   10/19..22 空   11..18 普通装备（不动）

归位后的硬约束
--------------
* equipslot[0..8] 恰好是上表 9 件、顺序对应、itemId 互不重复；
* avatar（拥有容器）0-8 槽全部清空（这 9 件的副本按规范"删掉"= 不再占 0-8，
  其中能用于补位的只剩一件时是"搬走"）；avatar[21]/[26] 原样保留；
* equipslot[9]、equipslot[11..18]、背包（inventory）、金币/点券、cargo、
  宠物栏（creature）一律不动；其余角色行一律不动；
* 某个 itemId 在 equipslot[0..8] / avatar 里都找不到时，按任务要求从**背包**里
  取一件补位（并记录取了哪个背包槽）；背包也没有就标"缺失"，不伪造。

实现说明
--------
* 盘点/校验一律用 sqlite3 只读连接（``mode=ro``）+ ``dnf.items.ItemArray`` 解码，
  只读阶段绝不 checkpoint、绝不写库；
* 写库只做一条 ``UPDATE inventory SET equipslot=?, avatar=? WHERE charac_no=?``，
  其余列（inventory/creature/money/coin/pay_coin/event_coin）连 SQL 都不碰；
* 写后 ``PRAGMA wal_checkpoint(TRUNCATE)`` 把 WAL 落盘成单文件，方便实验/回退；
* 读回验证用 ``dnf.items.ItemStore.load``（临时把 ``normalize_home_slots`` 换成
  no-op，避免读档时的"页签规范化"顺手改背包），并用读回前后 items.db 的
  sha256 一致性证明"读回不改库"。

用法
----
::

    python tools\worn_reset.py --dry              # 只读盘点 + 打印迁移计划（默认）
    python tools\worn_reset.py --apply            # 真正写库
    python tools\worn_reset.py --dry --dump-pre   # 另输出迁移前 role24 行 base64 快照

退出码：0=成功/校验通过；2=有缺失/冲突/目标不满足（未写库）；
        3=库在盘点后被并发改动（未写库）；4=写后校验失败（已自动回滚）。
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import sqlite3
import sys

# --------------------------------------------------------------------------- #
# 常量
# --------------------------------------------------------------------------- #
SRV = r"<USERPROFILE>\Desktop\DNF-5.382-完整打包-20261109-141404\02-模拟服务端"
DEFAULT_DB = os.path.join(SRV, "items.db")
DEFAULT_ROLE = 24
BACKUP = os.path.join(SRV, "items.db.bak-before-worn-reset-20261115-001856")

sys.path.insert(0, SRV)
from dnf.items import (  # noqa: E402
    AVATAR_SLOTS,
    CARGO_SLOTS,
    CREATURE_SLOTS,
    EQUIPSLOT_SLOTS,
    INVENTORY_SLOTS,
    ItemArray,
    InvenItem,
    ItemStore,
    FIRST_ITEM_SLOT,
)

# (槽号, itemId, 部位名) —— 规范：equipslot 0-8 固定顺序
PART_SLOTS = (
    (0, 2684078, "帽"),
    (1, 39400, "发"),
    (2, 39800, "脸"),
    (3, 2684603, "衣"),
    (4, 41000, "裤"),
    (5, 41800, "鞋"),
    (6, 40200, "胸"),
    (7, 2684857, "腰"),
    (8, 42200, "肤"),
)
TARGET_IDS = frozenset(item_id for _, item_id, _ in PART_SLOTS)
PART_LABEL = {item_id: label for _, item_id, label in PART_SLOTS}
TARGET_ORDER = {item_id: slot for slot, item_id, _ in PART_SLOTS}

PROTECTED_AVATAR = (21, 26)          # 这两槽原样保留
CLEAR_AVATAR = range(0, 9)           # 0-8 必须清空
UNTOUCHED_EQ = tuple(range(9, EQUIPSLOT_SLOTS))   # equipslot 9..22 一律不动

CONTAINER_LABEL = {
    "inventory": "背包(容器0)",
    "avatar": "装扮(容器1)",
    "equipslot": "身上(容器3)",
    "creature": "宠物(容器7)",
    "cargo": "仓库(容器2)",
}


# --------------------------------------------------------------------------- #
# 基础工具
# --------------------------------------------------------------------------- #
def sha256_bytes(data: bytes | None) -> str:
    return hashlib.sha256(data or b"").hexdigest()


def sha256_file(path: str) -> str:
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def file_line(path: str) -> str:
    if not os.path.exists(path):
        return "%-46s <不存在>" % os.path.basename(path)
    return "%-46s len=%-7d sha256=%s" % (
        os.path.basename(path), os.path.getsize(path), sha256_file(path))


def db_files(path: str) -> list[str]:
    return [path, path + "-wal", path + "-shm"]


def item_raw(item: InvenItem | None) -> bytes:
    """61 字节原始记录；空槽返回 61 个 0（与 ItemArray.encode 完全一致）。"""
    if item is None or item.is_empty():
        return b"\0" * 61
    raw = bytearray(61)
    item.write(raw, 0)
    return bytes(raw)


def slot_raw(array: ItemArray, slot: int) -> bytes:
    return item_raw(array.get(slot))


def array_raw(array: ItemArray) -> list[bytes]:
    return [slot_raw(array, slot) for slot in range(array.slots)]


def raw_sha16(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()[:16]


def describe(array: ItemArray, only_ids: frozenset | None = None) -> list[str]:
    rows = []
    for slot, item in array.iter_items():
        if only_ids is not None and item.item_id not in only_ids:
            continue
        rows.append("slot%02d:%d" % (slot, item.item_id))
    return rows


def slot_map(array: ItemArray) -> dict[int, int]:
    return {slot: item.item_id for slot, item in array.iter_items()}


def read_conn(path: str) -> sqlite3.Connection:
    """只读连接：绝不创建/修改 -wal，也不 checkpoint。"""
    uri = "file:" + path.replace("\\", "/") + "?mode=ro"
    return sqlite3.connect(uri, uri=True, timeout=10)


# --------------------------------------------------------------------------- #
# 读库
# --------------------------------------------------------------------------- #
def load_role(path: str, role: int) -> dict:
    """只读读出 role 的行 + 解码后的 5 个容器（以及原始 BLOB）。"""
    conn = read_conn(path)
    try:
        row = conn.execute(
            "SELECT money, coin, pay_coin, event_coin, inventory, equipslot, "
            "creature, avatar FROM inventory WHERE charac_no = ?", (role,)).fetchone()
        if row is None:
            raise SystemExit("[FATAL] items.db 里没有角色行 charac_no=%d" % role)
        expand = conn.execute(
            "SELECT cargo, cargo_capacity FROM charac_inven_expand WHERE charac_no = ?",
            (role,)).fetchone()
        if expand is None:
            raise SystemExit("[FATAL] items.db 里没有 charac_inven_expand 行 charac_no=%d" % role)
        return {
            "role": role,
            "money": int(row[0] or 0),
            "coin": int(row[1] or 0),
            "pay_coin": int(row[2] or 0),
            "event_coin": int(row[3] or 0),
            "blobs": {
                "inventory": row[4] or b"",
                "equipslot": row[5] or b"",
                "creature": row[6] or b"",
                "avatar": row[7] or b"",
                "cargo": expand[0] or b"",
            },
            "cargo_capacity": int(expand[1] or 0),
            "arrays": {
                "inventory": ItemArray.decode(row[4], INVENTORY_SLOTS),
                "equipslot": ItemArray.decode(row[5], EQUIPSLOT_SLOTS),
                "creature": ItemArray.decode(row[6], CREATURE_SLOTS),
                "avatar": ItemArray.decode(row[7], AVATAR_SLOTS),
                "cargo": ItemArray.decode(expand[0], CARGO_SLOTS),
            },
        }
    finally:
        conn.close()


def other_rows_fingerprint(path: str, skip_role: int) -> dict:
    """除 role 外所有行（两张表）的逐列指纹，用来证明"其它角色一行没动"。"""
    conn = read_conn(path)
    try:
        fingerprints = {}
        for table in ("inventory", "charac_inven_expand"):
            cols = [desc[1] for desc in conn.execute("PRAGMA table_info(%s)" % table)]
            rows = conn.execute(
                "SELECT * FROM %s ORDER BY charac_no" % table).fetchall()
            for row in rows:
                charac_no = int(row[0])
                if charac_no == skip_role:
                    continue
                values = []
                for value in row:
                    if isinstance(value, bytes):
                        values.append("b64:" + base64.b64encode(value).decode("ascii"))
                    else:
                        values.append(repr(value))
                fingerprints[(table, charac_no)] = values
        return fingerprints
    finally:
        conn.close()


def pre_snapshot_json(state: dict) -> str:
    """迁移前 role 行快照（base64），用于"精确回退到操作前逻辑状态"。"""
    payload = {
        "role": state["role"],
        "money": state["money"],
        "coin": state["coin"],
        "pay_coin": state["pay_coin"],
        "event_coin": state["event_coin"],
        "inventory_b64": base64.b64encode(state["blobs"]["inventory"]).decode("ascii"),
        "equipslot_b64": base64.b64encode(state["blobs"]["equipslot"]).decode("ascii"),
        "creature_b64": base64.b64encode(state["blobs"]["creature"]).decode("ascii"),
        "avatar_b64": base64.b64encode(state["blobs"]["avatar"]).decode("ascii"),
        "cargo_b64": base64.b64encode(state["blobs"]["cargo"]).decode("ascii"),
        "cargo_capacity": state["cargo_capacity"],
        "blob_sha256": {name: sha256_bytes(blob) for name, blob in state["blobs"].items()},
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


# --------------------------------------------------------------------------- #
# 盘点 / 诊断
# --------------------------------------------------------------------------- #
def occurrences(arrays: dict, ids: frozenset) -> dict[int, list[tuple[str, int]]]:
    found: dict[int, list[tuple[str, int]]] = {item_id: [] for item_id in ids}
    for name in ("inventory", "avatar", "equipslot"):
        for slot, item in arrays[name].iter_items():
            if item.item_id in ids:
                found[item.item_id].append((name, slot))
    return found


def diagnose(state: dict) -> dict:
    arrays = state["arrays"]
    eq, av, inv = arrays["equipslot"], arrays["avatar"], arrays["inventory"]
    found = occurrences(arrays, TARGET_IDS)
    diag = {"wrong_slot": [], "empty_slot": [], "duplicates": [], "extra_in_slot": [],
            "in_backpack": [], "missing": [], "protected_only": [], "spare_avatar": []}

    for slot, item_id, label in PART_SLOTS:
        current = eq.get(slot)
        if current is None or current.is_empty():
            diag["empty_slot"].append((slot, item_id, label))
        elif current.item_id != item_id:
            diag["wrong_slot"].append(
                (slot, label, current.item_id, item_id, TARGET_ORDER.get(current.item_id)))
    # 同一容器内目标 itemId 重复
    for name in ("inventory", "avatar", "equipslot"):
        seen: dict[int, list[int]] = {}
        for slot, item in arrays[name].iter_items():
            if item.item_id in TARGET_IDS:
                seen.setdefault(item.item_id, []).append(slot)
        for item_id, slots in seen.items():
            if len(slots) > 1:
                diag["duplicates"].append((name, item_id, list(slots)))
    # equipslot 0-8 里不属于规范的件
    for slot in range(9):
        current = eq.get(slot)
        if current is not None and not current.is_empty() \
                and current.item_id not in TARGET_IDS:
            diag["extra_in_slot"].append((slot, current.item_id))
    # 目标件掉在背包里
    for slot, item in inv.iter_items():
        if item.item_id in TARGET_IDS:
            diag["in_backpack"].append((slot, item.item_id))
    # 完全找不到 / 只在受保护槽
    for item_id in sorted(TARGET_IDS):
        places = found[item_id]
        if not places:
            diag["missing"].append(item_id)
        elif all(name == "avatar" and slot in PROTECTED_AVATAR
                 for name, slot in places):
            diag["protected_only"].append((item_id, places))
    # 装扮容器 0-8 / 21/26 之外的其他持有件（本次不碰，仅记录）
    for slot, item in av.iter_items():
        if slot not in CLEAR_AVATAR and slot not in PROTECTED_AVATAR \
                and item.item_id not in TARGET_IDS:
            diag["spare_avatar"].append((slot, item.item_id))
    return diag


# --------------------------------------------------------------------------- #
# 归位计划
# --------------------------------------------------------------------------- #
def first_free_avatar_slot(av: ItemArray) -> int:
    """在 avatar 里找第一个可安置槽：跳过 0-8（必须空）、21/26（保留）。"""
    for slot in range(9, AVATAR_SLOTS):
        if slot in PROTECTED_AVATAR:
            continue
        item = av.get(slot)
        if item is None or item.is_empty():
            return slot
    return -1


def build_plan(state: dict) -> dict:
    """在解码副本上算出目标 equipslot/avatar 与动作清单（不写库）。"""
    arrays = state["arrays"]
    eq = ItemArray.decode(state["blobs"]["equipslot"], EQUIPSLOT_SLOTS)
    av = ItemArray.decode(state["blobs"]["avatar"], AVATAR_SLOTS)
    inv = ItemArray.decode(state["blobs"]["inventory"], INVENTORY_SLOTS)
    actions: list[tuple] = []
    problems: list[tuple] = []

    # ---- 阶段 A：把 equipslot 0-8 与 avatar 0-8 的现有物全部收进池子并清空
    pool: list[dict] = []
    for slot in range(9):
        item = eq.get(slot)
        if item is not None and not item.is_empty():
            pool.append({"origin": "equipslot", "slot": slot, "item": item})
            eq.set(slot, InvenItem())
    for slot in range(9):
        item = av.get(slot)
        if item is not None and not item.is_empty():
            pool.append({"origin": "avatar", "slot": slot, "item": item})
            av.set(slot, InvenItem())

    # ---- 阶段 B：按规范顺序重建 equipslot 0-8
    for slot, item_id, label in PART_SLOTS:
        candidates = [entry for entry in pool if entry["item"].item_id == item_id]
        if candidates:
            def _pref(entry: dict):
                if entry["origin"] == "equipslot" and entry["slot"] == slot:
                    return (0, entry["slot"])
                if entry["origin"] == "equipslot":
                    return (1, entry["slot"])
                return (2, entry["slot"])       # 优先用 av 0-8 里的（正好要清空）
            picked = min(candidates, key=_pref)
            pool.remove(picked)
            eq.set(slot, picked["item"])
            if not (picked["origin"] == "equipslot" and picked["slot"] == slot):
                actions.append(("MOVE", "%s[%d]" % (picked["origin"], picked["slot"]),
                                "equipslot[%d]" % slot, item_id, label))
            continue

        # 目标件不在 0-8 池里：先在 avatar 9..39 的非保护槽找（搬过来仍是"拥有→穿戴"）
        moved = False
        for slot2 in range(9, AVATAR_SLOTS):
            if slot2 in PROTECTED_AVATAR:
                continue
            entry = av.get(slot2)
            if entry is not None and not entry.is_empty() and entry.item_id == item_id:
                av.set(slot2, InvenItem())
                eq.set(slot, entry)
                actions.append(("MOVE", "avatar[%d]" % slot2, "equipslot[%d]" % slot, item_id, label))
                moved = True
                break
        if moved:
            continue

        # 只在 21/26（要求原样保留）里出现 → 冲突，不搬
        protected_hits = [slot2 for slot2 in PROTECTED_AVATAR
                          if (lambda it: it is not None and not it.is_empty()
                              and it.item_id == item_id)(av.get(slot2))]
        if protected_hits:
            problems.append(("protect-only", slot, item_id, label, protected_hits))
            continue

        # 背包兜底（任务要求：三个容器都没有就从背包取，并记录槽号）
        bag_hit = None
        for slot2 in range(FIRST_ITEM_SLOT, INVENTORY_SLOTS):
            entry = inv.get(slot2)
            if entry is not None and not entry.is_empty() and entry.item_id == item_id:
                bag_hit = slot2
                break
        if bag_hit is not None:
            entry = inv.get(bag_hit)
            inv.set(bag_hit, InvenItem())
            eq.set(slot, entry)
            actions.append(("FALLBACK_BAG", "inventory[%d]" % bag_hit,
                            "equipslot[%d]" % slot, item_id, label))
            continue

        problems.append(("missing", slot, item_id, label))

    # ---- 阶段 C：处理池子里的剩余件
    for entry in list(pool):
        pool.remove(entry)
        item = entry["item"]
        if entry["origin"] == "avatar" and item.item_id in TARGET_IDS:
            # 规范：装扮容器 0-8 里这 9 件的副本 → 删掉（不再占 0-8）
            actions.append(("DROP_DUP_AVATAR", "avatar[%d]" % entry["slot"],
                            "-", item.item_id, PART_LABEL.get(item.item_id, "")))
            continue
        target_slot = first_free_avatar_slot(av)
        if target_slot < 0:
            problems.append(("no-room", entry["origin"], entry["slot"], item.item_id))
            continue
        av.set(target_slot, item)
        actions.append(("PARK", "%s[%d]" % (entry["origin"], entry["slot"]),
                        "avatar[%d]" % target_slot, item.item_id,
                        PART_LABEL.get(item.item_id, "")))

    # ---- 编码（与 ItemArray.encode 一致）
    new_eq_blob = eq.encode()
    new_av_blob = av.encode()
    return {
        "eq": eq,
        "av": av,
        "inv": inv,
        "actions": actions,
        "problems": problems,
        "new_eq_blob": new_eq_blob,
        "new_av_blob": new_av_blob,
        "new_eq_raw": array_raw(ItemArray.decode(new_eq_blob, EQUIPSLOT_SLOTS)),
        "new_av_raw": array_raw(ItemArray.decode(new_av_blob, AVATAR_SLOTS)),
        "new_inv_raw": array_raw(ItemArray.decode(inv.encode(), INVENTORY_SLOTS)),
    }


def plan_violations(plan: dict) -> list[str]:
    """写库前：目标状态本身是否满足全部硬约束。"""
    errors = []
    eq, av = plan["eq"], plan["av"]
    if plan["problems"]:
        for problem in plan["problems"]:
            errors.append("未解决: %r" % (problem,))
    final_ids = []
    for slot, item_id, label in PART_SLOTS:
        item = eq.get(slot)
        if item is None or item.is_empty():
            errors.append("equipslot[%d] 空，应为 %d(%s)" % (slot, item_id, label))
            continue
        final_ids.append(item.item_id)
        if item.item_id != item_id:
            errors.append("equipslot[%d]=%d，应为 %d(%s)"
                          % (slot, item.item_id, item_id, label))
    if len(set(final_ids)) != len(final_ids):
        errors.append("equipslot[0..8] 有重复 itemId: %r" % (final_ids,))
    for slot in CLEAR_AVATAR:
        item = av.get(slot)
        if item is not None and not item.is_empty():
            errors.append("avatar[%d]=%d 未清空" % (slot, item.item_id))
    return errors


# --------------------------------------------------------------------------- #
# 写库 + 校验
# --------------------------------------------------------------------------- #
def column_equal(a: bytes | None, b: bytes | None) -> bool:
    return (a or b"") == (b or b"")


def apply_plan(path: str, state: dict, plan: dict) -> dict:
    """只 UPDATE equipslot/avatar 两列；写前确认库没被并发改动。"""
    conn = sqlite3.connect(path, timeout=10)
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        current = conn.execute(
            "SELECT money, coin, pay_coin, event_coin, inventory, equipslot, "
            "creature, avatar FROM inventory WHERE charac_no = ?", (state["role"],)).fetchone()
        expected = (state["money"], state["coin"], state["pay_coin"], state["event_coin"],
                    state["blobs"]["inventory"], state["blobs"]["equipslot"],
                    state["blobs"]["creature"], state["blobs"]["avatar"])
        if tuple(current) != expected:
            raise RuntimeError("盘点后 items.db 被并发改动，拒绝写入")
        cursor = conn.execute(
            "UPDATE inventory SET equipslot = ?, avatar = ? WHERE charac_no = ?",
            (plan["new_eq_blob"], plan["new_av_blob"], state["role"]))
        if cursor.rowcount != 1:
            raise RuntimeError("UPDATE 影响行数 %d != 1" % cursor.rowcount)
        conn.commit()
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        return {"ok": True}
    finally:
        conn.close()


def restore_pre(path: str, state: dict) -> None:
    """写后校验失败时的自动回滚：把盘点时的原始 BLOB 写回。"""
    conn = sqlite3.connect(path, timeout=10)
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute(
            "UPDATE inventory SET money = ?, coin = ?, pay_coin = ?, event_coin = ?, "
            "inventory = ?, equipslot = ?, creature = ?, avatar = ? WHERE charac_no = ?",
            (state["money"], state["coin"], state["pay_coin"], state["event_coin"],
             state["blobs"]["inventory"], state["blobs"]["equipslot"],
             state["blobs"]["creature"], state["blobs"]["avatar"], state["role"]))
        conn.execute(
            "UPDATE charac_inven_expand SET cargo = ?, cargo_capacity = ? WHERE charac_no = ?",
            (state["blobs"]["cargo"], state["cargo_capacity"], state["role"]))
        conn.commit()
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    finally:
        conn.close()


def verify(path: str, state: dict, plan: dict) -> tuple[list[str], str, dict]:
    """读回验证：直接只读解码 + ItemStore.load（禁用读档规范化）。"""
    errors = []
    pre_arrays = state["arrays"]
    pre_blobs = state["blobs"]

    # ---- 1) 直接只读解码（权威）
    post = load_role(path, state["role"])
    arrays = post["arrays"]
    for slot, item_id, label in PART_SLOTS:
        item = arrays["equipslot"].get(slot)
        if item is None or item.is_empty() or item.item_id != item_id:
            errors.append("读回 equipslot[%d] != %d(%s)" % (slot, item_id, label))
    ids = [arrays["equipslot"].get(slot).item_id
           for slot, _, _ in PART_SLOTS
           if arrays["equipslot"].get(slot) is not None]
    if len(set(ids)) != len(ids):
        errors.append("读回 equipslot[0..8] 有重复: %r" % (ids,))
    for slot in CLEAR_AVATAR:
        item = arrays["avatar"].get(slot)
        if item is not None and not item.is_empty():
            errors.append("读回 avatar[%d] 未清空" % slot)

    # ---- 2) 期望的完整槽数组（逐字节）
    if array_raw(arrays["equipslot"]) != plan["new_eq_raw"]:
        errors.append("读回 equipslot 61B 记录与计划不一致")
    if array_raw(arrays["avatar"]) != plan["new_av_raw"]:
        errors.append("读回 avatar 61B 记录与计划不一致")

    # ---- 3) 不许动的部分
    if not column_equal(post["blobs"]["inventory"], pre_blobs["inventory"]):
        errors.append("背包 inventory BLOB 被改动")
    if not column_equal(post["blobs"]["creature"], pre_blobs["creature"]):
        errors.append("宠物 creature BLOB 被改动")
    if not column_equal(post["blobs"]["cargo"], pre_blobs["cargo"]):
        errors.append("仓库 cargo BLOB 被改动")
    if post["cargo_capacity"] != state["cargo_capacity"]:
        errors.append("cargo_capacity 被改动")
    for name in ("money", "coin", "pay_coin", "event_coin"):
        if post[name] != state[name]:
            errors.append("%s 被改动" % name)
    for slot in UNTOUCHED_EQ:
        if slot_raw(arrays["equipslot"], slot) != slot_raw(pre_arrays["equipslot"], slot):
            errors.append("equipslot[%d] 被改动" % slot)
    for slot in PROTECTED_AVATAR:
        if slot_raw(arrays["avatar"], slot) != slot_raw(pre_arrays["avatar"], slot):
            errors.append("avatar[%d]（受保护）被改动" % slot)
    # 背包逐槽 61B 记录一致（比 BLOB 更细）
    if array_raw(arrays["inventory"]) != array_raw(pre_arrays["inventory"]):
        errors.append("背包逐槽 61B 记录被改动")

    # ---- 4) 其它角色一行没动
    other_before = other_rows_fingerprint(path, state["role"])   # 写后读
    # 注：other_before 只能证明"当前其它行"，真正的比对在 main 里用 pre/post 指纹；
    # 这里用 state 里保存的 pre 指纹（调用方注入）做对比。
    pre_other = state.get("other_fingerprint")
    if pre_other is not None and pre_other != other_before:
        errors.append("items.db 里其它角色行被改动")

    # ---- 5) ItemStore 读回（禁用读档规范化，避免顺手改背包）
    store_errors: list[str] = []
    store_ids = None
    sha_before = sha256_file(path)
    try:
        import dnf.items as dnf_items
        original_normalize = dnf_items.normalize_home_slots
        dnf_items.normalize_home_slots = lambda inv, template_of: False
        try:
            store = ItemStore(path)
            try:
                inv = store.load(state["role"])
            finally:
                store.close()
        finally:
            dnf_items.normalize_home_slots = original_normalize
        store_ids = [inv.equipslot.get(slot).item_id for slot, _, _ in PART_SLOTS]
        want_ids = [item_id for _, item_id, _ in PART_SLOTS]
        if store_ids != want_ids:
            store_errors.append("ItemStore 读到的 equipslot[0..8]=%r 与规范不符" % (store_ids,))
        direct_avatar = [(slot, arrays["avatar"].get(slot).item_id)
                         for slot in range(AVATAR_SLOTS)
                         if arrays["avatar"].get(slot) is not None
                         and not arrays["avatar"].get(slot).is_empty()]
        store_avatar = [(slot, inv.avatar.get(slot).item_id)
                        for slot in range(AVATAR_SLOTS)
                        if inv.avatar.get(slot) is not None
                        and not inv.avatar.get(slot).is_empty()]
        if direct_avatar != store_avatar:
            store_errors.append("ItemStore 读到的 avatar 与直接解码不一致")
        if array_raw(inv.equipslot) != plan["new_eq_raw"]:
            store_errors.append("ItemStore 读到的 equipslot 61B 记录与计划不一致")
        if array_raw(inv.inventory) != array_raw(pre_arrays["inventory"]):
            store_errors.append("ItemStore 读到的背包与迁移前不一致")
        if (inv.money, inv.coin, inv.pay_coin, inv.event_coin) != \
                (state["money"], state["coin"], state["pay_coin"], state["event_coin"]):
            store_errors.append("ItemStore 读到的货币列与迁移前不一致")
    except Exception as exc:      # noqa: BLE001 - 读回失败也要如实报告
        store_errors.append("ItemStore 读回异常: %r" % (exc,))
    sha_after = sha256_file(path)
    if sha_after != sha_before:
        errors.append("ItemStore 读回前后 items.db sha256 变化（读回改库了）")

    info = {
        "post": post,
        "sha_before_readback": sha_before,
        "sha_after_readback": sha_after,
        "itemstore_errors": store_errors,
        "store_ids": store_ids,
    }
    errors.extend(store_errors)
    return errors, sha_after, info


# --------------------------------------------------------------------------- #
# 打印
# --------------------------------------------------------------------------- #
def print_header(args, db_path: str) -> None:
    mode = "APPLY（会写库）" if args.apply else "DRY-RUN（只读，不写库）"
    print("=" * 78)
    print("worn_reset.py — role %d「已穿戴装扮」归位  模式: %s" % (args.role, mode))
    print("DB: %s" % db_path)
    print("=" * 78)
    print("[0] 迁移前文件指纹")
    for line in db_files(db_path):
        print("   ", file_line(line))
    backup_line = file_line(BACKUP)
    print("    backup:", backup_line)
    print()


def print_before(state: dict, diag: dict) -> None:
    arrays = state["arrays"]
    print("[1] 迁移前盘点 — role %d 的 5 个容器" % state["role"])
    print("    money=%d coin=%d pay_coin=%d event_coin=%d cargo_capacity=%d"
          % (state["money"], state["coin"], state["pay_coin"],
             state["event_coin"], state["cargo_capacity"]))
    for name in ("inventory", "avatar", "equipslot", "creature", "cargo"):
        array = arrays[name]
        print("    %-12s %2d 槽，占用 %2d：%s"
              % (CONTAINER_LABEL[name], array.slots, array.used(),
                 " ".join(describe(array)) or "（空）"))
    print()
    print("[2] 9 件目标 itemId 在 三个容器 里的全部出现位置（迁移前对照表）")
    print("    %-8s %-4s %-18s %-18s %-18s" % ("itemId", "部位", "inventory(背包)", "avatar(装扮)", "equipslot(身上)"))
    found = occurrences(arrays, TARGET_IDS)
    for slot, item_id, label in PART_SLOTS:
        columns = []
        for name in ("inventory", "avatar", "equipslot"):
            hits = [s for cname, s in found[item_id] if cname == name]
            columns.append(",".join("slot%d" % s for s in hits) or "-")
        print("    %-8d %-4s %-18s %-18s %-18s"
              % (item_id, label, columns[0], columns[1], columns[2]))
    print()
    print("[3] 迁移前诊断（错位 / 重复 / 多余 / 缺失）")
    if diag["wrong_slot"]:
        for slot, label, current_id, want_id, current_part in diag["wrong_slot"]:
            print("    错位: equipslot[%d]=%d  (应为 %d %s%s)"
                  % (slot, current_id, want_id, label,
                     "，%d 是 %s 部位的件" % (current_id, current_part) if current_part else ""))
    if diag["empty_slot"]:
        for slot, item_id, label in diag["empty_slot"]:
            print("    空槽: equipslot[%d] 空 (应为 %d %s)" % (slot, item_id, label))
    if diag["duplicates"]:
        for name, item_id, slots in diag["duplicates"]:
            print("    重复: %s 里 %d(%s) 出现在槽 %r"
                  % (CONTAINER_LABEL[name], item_id, PART_LABEL.get(item_id, "额外"), slots))
    if diag["extra_in_slot"]:
        for slot, item_id in diag["extra_in_slot"]:
            print("    多余: equipslot[%d]=%d 不属于 9 件规范件" % (slot, item_id))
    if diag["in_backpack"]:
        for slot, item_id in diag["in_backpack"]:
            print("    背包: inventory[%d]=%d 是 9 件之一" % (slot, item_id))
    if diag["protected_only"]:
        for item_id, places in diag["protected_only"]:
            print("    冲突: %d 只出现在受保护槽 %r" % (item_id, places))
    if diag["missing"]:
        print("    缺失: %r 在 三个容器 + 背包 里都找不到" % (diag["missing"],))
    if diag["spare_avatar"]:
        print("    备用品(不碰): " + " ".join("avatar[%d]=%d" % pair for pair in diag["spare_avatar"]))
    if not (diag["wrong_slot"] or diag["empty_slot"] or diag["duplicates"]
            or diag["extra_in_slot"] or diag["missing"]):
        print("    equipslot[0..8] 已符合规范，无需迁移")
    print()


def print_plan(plan: dict) -> None:
    print("[4] 归位计划（共 %d 步）" % len(plan["actions"]))
    if not plan["actions"]:
        print("    （无需动作）")
    for action in plan["actions"]:
        kind, source, target, item_id, label = action
        print("    %-15s %-16s -> %-16s item=%d %s"
              % (kind, source, target, item_id, label))
    if plan["problems"]:
        for problem in plan["problems"]:
            print("    未解决: %r" % (problem,))
    print()


def print_final(arrays: dict,
                title: str = "[5] 归位后 equipslot 0-8 最终表（读回结果）") -> None:
    print(title)
    print("    %-4s %-4s %-8s %-4s %-18s" % ("槽", "部位", "itemId", "type", "61B sha256[0:16]"))
    for slot, item_id, label in PART_SLOTS:
        item = arrays["equipslot"].get(slot)
        raw = item_raw(item)
        print("    %-4d %-4s %-8d %-4d %-18s"
              % (slot, label, item.item_id, item.item_type, raw_sha16(raw)))
    print("    完整 equipslot :", " ".join(describe(arrays["equipslot"])))
    print("    完整 avatar    :", " ".join(describe(arrays["avatar"])) or "（空）")
    print()


# --------------------------------------------------------------------------- #
# main
# --------------------------------------------------------------------------- #
def main() -> int:
    parser = argparse.ArgumentParser(
        description="role 24「已穿戴装扮」归位（默认 dry-run，--apply 才写库）")
    parser.add_argument("--db", default=DEFAULT_DB, help="items.db 路径")
    parser.add_argument("--role", type=int, default=DEFAULT_ROLE, help="角色编号（默认 24）")
    parser.add_argument("--dry", action="store_true", help="只读盘点 + 打印计划（默认行为）")
    parser.add_argument("--apply", action="store_true", help="真正写库")
    parser.add_argument("--dump-pre", action="store_true",
                        help="额外打印迁移前 role 行 base64 快照（精确回退用）")
    args = parser.parse_args()
    if args.apply and args.dry:
        parser.error("--dry 与 --apply 不能同时使用")
    db_path = os.path.abspath(args.db)

    print_header(args, db_path)

    # 只读盘点
    state = load_role(db_path, args.role)
    state["other_fingerprint"] = other_rows_fingerprint(db_path, args.role)
    if args.dump_pre:
        print("[pre] 迁移前 role %d 行快照（base64，精确回退用）" % args.role)
        print(pre_snapshot_json(state))
        print()
    diag = diagnose(state)
    print_before(state, diag)

    plan = build_plan(state)
    print_plan(plan)
    violations = plan_violations(plan)
    if violations:
        print("[!] 目标状态不满足硬约束，拒绝写库：")
        for error in violations:
            print("    -", error)
        return 2

    pre_db_sha = sha256_file(db_path)
    if not args.apply:
        # dry-run 收尾：先给出计划态最终表，再证明只读盘点没碰库
        print_final({"equipslot": plan["eq"], "avatar": plan["av"]},
                    title="[5] 归位后 equipslot 0-8 最终表（计划态，未落库）")
        print("    提示: 这是计划态（未落库）；加 --apply 才会写入。")
        print()
        now_db_sha = sha256_file(db_path)
        print("[6] DRY-RUN 结束（未写库）")
        print("    items.db sha256 盘点前后:", pre_db_sha)
        print("    unchanged:", pre_db_sha == now_db_sha)
        for line in db_files(db_path):
            print("   ", file_line(line))
        return 0 if pre_db_sha == now_db_sha else 4

    # ---- 写库
    print("[6] APPLY：只 UPDATE equipslot/avatar 两列 + WAL checkpoint")
    try:
        apply_plan(db_path, state, plan)
    except RuntimeError as exc:
        print("    [ABORT]", exc)
        return 3
    new_db_sha = sha256_file(db_path)
    print("    写库完成。items.db 写前 sha256 =", pre_db_sha)
    print("    写库完成。items.db 新 sha256 =", new_db_sha)
    for line in db_files(db_path):
        print("   ", file_line(line))
    print()

    # ---- 读回验证
    print("[7] 读回验证（直接只读解码 + ItemStore.load）")
    errors, sha_after, info = verify(db_path, state, plan)
    post = info["post"]
    print_final(post["arrays"])
    print("    迁移前/后对照（container: 前 -> 后）")
    for name, array in (("equipslot", post["arrays"]["equipslot"]),
                        ("avatar", post["arrays"]["avatar"])):
        print("      %-10s %s -> %s"
              % (name,
                 " ".join(describe(state["arrays"][name])) or "（空）",
                 " ".join(describe(array)) or "（空）"))
    print("    背包/金币/宠物/仓库 sha256 对照:")
    for name in ("inventory", "creature", "cargo"):
        before_sha = sha256_bytes(state["blobs"][name])
        after_sha = sha256_bytes(post["blobs"][name])
        print("      %-10s %s -> %s  %s"
              % (name, before_sha[:16], after_sha[:16],
                 "一致" if before_sha == after_sha else "!! 被改动"))
    print("    ItemStore 读回 equipslot[0..8]:", info["store_ids"])
    print("    ItemStore 读回前后 items.db sha256: %s / %s (%s)"
          % (info["sha_before_readback"][:16], info["sha_after_readback"][:16],
             "一致，读回未改库" if info["sha_before_readback"] == sha_after
             else "不一致"))
    if errors:
        print("    [FAIL] 校验失败，自动回滚到迁移前 BLOB：")
        for error in errors:
            print("      -", error)
        restore_pre(db_path, state)
        print("    已回滚。items.db sha256 =", sha256_file(db_path))
        return 4
    print("    [PASS] 全部硬约束通过：equipslot[0..8] 恰好 9 件且不重复；"
          "avatar[0..8] 已清空；avatar[21]/[26] 未动；equipslot 9/11..18 未动；"
          "背包/金币/宠物/仓库未动；其它角色行未动。")
    print()

    # ---- 回退说明
    old_wal = BACKUP
    print("[8] 回退方法")
    print("    备份(主文件, sha256=%s): %s"
          % (sha256_file(old_wal), BACKUP))
    print("    整库回退: 复制备份覆盖 items.db，并删除 items.db-wal / items.db-shm，")
    print("              重启服务端即可。注意该备份只含主文件（不含迁移前的 214KB WAL）,")
    print("              用备份回退 = 回到 00:08:02 的检查点状态；")
    print("              如需精确回到本次操作前的逻辑状态，用 --dump-pre 的 base64 快照恢复 role 行。")
    print("    新 items.db sha256 = %s" % new_db_sha)
    print("    新 items.db sha256 前 12 位 = %s" % new_db_sha[:12])
    return 0


if __name__ == "__main__":
    sys.exit(main())
