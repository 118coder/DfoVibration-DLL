# -*- coding: utf-8 -*-
"""migrate_avatar_slots.py —— 核装/修正 role 24 的 9 件装扮槽位 + 清理「已穿戴件的复制品」。

背景（全部证据见 `_tmp/avatar-slots.md`）：
  * 客户端身上容器（container 3 / `equipslot`）的 0-8 槽是装扮穿戴位，槽号→部位是
    **固定映射**：0=hat 1=hair 2=face 3=coat 4=pants 5=shoes 6=breast 7=waist 8=skin
    （真服 op2 subtype0 抓包 `tools/bicap4.jsonl:24/355/425/478` 的槽位→itemId，
     再用本地 5.382 `Script.pvf` 反查 [equipment type] 得出；另见 `_tmp/op2-decode.md` §2.2）。
    物品属于哪个部位由该物品 `.equ` 的 `[equipment type]` 决定，不是由槽号“猜”出来的。
  * 上一版 `tools/restore_avatar_owned.py` 为了让客户端「装扮页」能看到这 9 件，
    把 equipslot 0-8 的记录**复制**进了装扮容器(1) 的 0-8 —— 于是同一件物品同时
    处于「已穿戴(equipslot)」和「已拥有(avatar 容器)」两个状态。真服没有这种状态：
    真服穿 9 件装扮时 op13 `listType=1` 的 count=0（`tools/bicap4.jsonl` 全部 type=1 帧）。
    后果：客户端穿/脱（cmd19 容器1↔容器3）在服务端是「同 item 两格互换」= 空操作，
    用户看到“穿了/脱了”，DB 却纹丝不动（2026-11-14 23:58:0x~23:59:57 日志实测 18 次
    移动全部是这种 swap，执行后 DB 逐字节回到原样）。

本脚本做两件事（默认只读 dry-run，`--apply` 才写库）：
  1) **槽位核对（不轻易搬）**：读 9 个 itemId 的 `[equipment type]` → 规范槽号，与
     equipslot 当前槽比对；只有「部位与槽号不符」时才给出重排映射，`--apply` 才真重排。
     本库当前 9 件已全部在规范槽（identity），不需要重排。
  2) **去重复制品**：装扮容器(1) 里与 equipslot 同槽同 itemId 的行 = 上一版复制品，
     `--apply` 时删除（默认只删 0-8 的同槽镜像；`--also-cross-slot` 连“itemId 与
     已穿戴件相同但槽号不同”的备用拷贝也删）。equipslot 槽 9-18、容器 21/26 的
     非镜像备用件一律不动。

用法：
  python tools\\migrate_avatar_slots.py                     # 只读检查（dry）
  python tools\\migrate_avatar_slots.py --apply             # 实际写库（备份先确认）
  python tools\\migrate_avatar_slots.py --apply --also-cross-slot
  python tools\\migrate_avatar_slots.py --role 24 --dry
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys
import tempfile

SRV = r"<USERPROFILE>\Desktop\DNF-5.382-完整打包-20261109-141404\02-模拟服务端"
ROOT = os.path.dirname(SRV)
CLIENT = os.path.join(ROOT, "01-客户端")
DB = os.path.join(SRV, "items.db")
CACHE = os.path.join(SRV, "runs", "pvf")

sys.path.insert(0, SRV)
os.chdir(SRV)

from dnf.items import InvenItem, ItemStore  # noqa: E402

# 规范槽位：真服 op2 subtype0 装备段的 0-8 槽（证据见模块 docstring）
PART_OF_SLOT = {
    0: "hat avatar",
    1: "hair avatar",
    2: "face avatar",
    3: "coat avatar",
    4: "pants avatar",
    5: "shoes avatar",
    6: "breast avatar",
    7: "waist avatar",
    8: "skin avatar",
}
SLOT_OF_PART = {part: slot for slot, part in PART_OF_SLOT.items()}

# 目标物品（role 24 身上穿的 9 件装扮）。脚本不依赖这份表也能跑：
# 从 equipslot 读 0-8 再查模板即可；这里列出来只为打印对比/防止漏项。
EXPECTED_IDS = [2684078, 39400, 39800, 2684603, 41000, 41800, 40200,
                2684857, 42200]


# --------------------------------------------------------------------------- #
# 只读：DB 快照
# --------------------------------------------------------------------------- #
def _copy_db_to_tmp() -> str:
    tmp = tempfile.mkdtemp(prefix="avatarslots-")
    for ext in ("", "-wal", "-shm"):
        src = DB + ext
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(tmp, os.path.basename(DB) + ext))
    return os.path.join(tmp, os.path.basename(DB))


def dump_state(inv) -> dict:
    """把 role 的两处容器拍成纯数据，便于前后对照。"""
    eq = {slot: (item.item_id, item.item_type) for slot, item in inv.equipslot.iter_items()}
    av = {slot: (item.item_id, item.item_type) for slot, item in inv.avatar.iter_items()}
    return {
        "money": inv.money,
        "coin": inv.coin,
        "equipslot": eq,
        "avatar": av,
        "inventory_used": len(list(inv.inventory.iter_items())),
    }


def read_snapshot(role: int) -> tuple[dict, dict]:
    """用 DB 副本读盘（不触发服务端任何写路径），返回 (state, items_raw)。"""
    path = _copy_db_to_tmp()
    store = ItemStore(path)
    try:
        inv = store.load(role)
        state = dump_state(inv)
        raw = {
            "inventory": inv.inventory.encode(),
            "equipslot": inv.equipslot.encode(),
            "avatar": inv.avatar.encode(),
        }
    finally:
        store.close()
        shutil.rmtree(os.path.dirname(path), ignore_errors=True)
    return state, raw


# --------------------------------------------------------------------------- #
# 模板：itemId → [equipment type] / 规范槽
# --------------------------------------------------------------------------- #
def load_templates():
    from dnf.item_template import ItemTemplates
    tpl = ItemTemplates(CLIENT, CACHE, lambda m: None)
    tpl._ensure()
    if not tpl.ready:
        raise SystemExit("ItemTemplates 加载失败：%s（检查 %s\\Script.pvf）"
                         % (tpl.error, CLIENT))
    return tpl


def equipment_type_of(tpl, item_id: int) -> tuple:
    """返回 (equipment_type 裸词, path, 行号, 那一行原文)。"""
    info = tpl.lookup(int(item_id))
    path = info.get("path") or ""
    if not path:
        return "", "", 0, ""
    try:
        text = tpl.archive.text(path)
    except Exception:
        return "", path, 0, ""
    for lineno, line in enumerate(text.splitlines(), 1):
        if line.strip().lower().startswith("[equipment type]"):
            raw = line.strip()
            tok = ""
            if "`" in raw:
                tok = raw.split("`")[1].strip().strip("[]").strip()
            return tok, path, lineno, raw
    return "", path, 0, ""


# --------------------------------------------------------------------------- #
# 分析
# --------------------------------------------------------------------------- #
def analyse(role: int) -> tuple:
    state, raw = read_snapshot(role)
    tpl = load_templates()
    try:
        rows = []          # [(item_id, name, etype, want_slot, cur_slot, path, line, rawline)]
        seen = set()
        for slot in range(9):
            cell = state["equipslot"].get(slot)
            if not cell:
                continue
            item_id = cell[0]
            seen.add(item_id)
            etype, path, lineno, rawline = equipment_type_of(tpl, item_id)
            name = tpl.lookup(item_id).get("name", "")
            want = SLOT_OF_PART.get(etype.lower())
            rows.append((item_id, name, etype, want, slot, path, lineno, rawline))
        # 列表里有但不在 equipslot 0-8 的（漏穿/错位）也补出来
        for item_id in EXPECTED_IDS:
            if item_id in seen:
                continue
            etype, path, lineno, rawline = equipment_type_of(tpl, item_id)
            name = tpl.lookup(item_id).get("name", "")
            rows.append((item_id, name, etype, SLOT_OF_PART.get(etype.lower()), None,
                         path, lineno, rawline))
    finally:
        tpl.close()

    # 重排映射：only 当“当前槽 != 规范槽”才需要搬
    remap = []
    for item_id, name, etype, want, cur, path, lineno, rawline in rows:
        if want is None:
            continue
        if cur is not None and cur != want:
            remap.append((item_id, name, etype, cur, want))

    # 部位冲突检查：同一部位出现两件
    by_part: dict[str, list] = {}
    for item_id, name, etype, want, cur, path, lineno, rawline in rows:
        if want is not None:
            by_part.setdefault(want, []).append((item_id, cur))
    part_conflicts = {part: v for part, v in by_part.items() if len(v) > 1}

    # 复制品检查：装扮容器(1) 里与已穿戴件重复的记录
    worn_ids = {slot: state["equipslot"][slot][0] for slot in range(9)
                if slot in state["equipslot"]}
    dup_mirror = []       # 同槽同 itemId（上一版复制品）
    dup_cross = []        # itemId 相同但槽号不同（备用同物拷贝）
    for slot, cell in sorted(state["avatar"].items()):
        item_id = cell[0]
        if slot in worn_ids and worn_ids[slot] == item_id:
            dup_mirror.append((slot, item_id))
        elif item_id in worn_ids.values():
            dup_cross.append((slot, item_id))

    return state, raw, rows, remap, part_conflicts, dup_mirror, dup_cross, worn_ids


# --------------------------------------------------------------------------- #
# 打印
# --------------------------------------------------------------------------- #
def print_report(role, state, rows, remap, part_conflicts, dup_mirror, dup_cross, worn_ids):
    print("=" * 78)
    print("role %d  槽位核对（容器3/equipslot 0-8 = 装扮穿戴位）" % role)
    print("=" * 78)
    print("%-3s %-9s %-18s %-15s %-7s %-7s %s" % (
        "槽", "itemId", "名称", "[equipment type]", "规范槽", "当前槽", "结论"))
    print("-" * 78)
    for item_id, name, etype, want, cur, path, lineno, rawline in sorted(
            rows, key=lambda r: (r[4] if r[4] is not None else 99)):
        if want is None:
            verdict = "部位未知(模板缺失)"
        elif cur is None:
            verdict = "未穿戴"
        elif cur == want:
            verdict = "OK"
        else:
            verdict = "错位 -> 应搬 %d" % want
        print("%-3s %-9d %-18s %-15s %-7s %-7s %s" % (
            cur if cur is not None else "-", item_id, (name or "")[:18],
            "[%s]" % etype if etype else "?", want if want is not None else "?",
            cur if cur is not None else "-", verdict))
    print()
    print("-- 重排映射（旧槽 -> 新槽）--")
    if not remap:
        print("  无：9 件全部已在规范槽（identity 映射），不需要搬槽。")
    for item_id, name, etype, cur, want in remap:
        print("  slot %d -> %d   item %d %s [%s]" % (cur, want, item_id, name, etype))
    print()
    print("-- 部位冲突（同一部位 >=2 件）--")
    if not part_conflicts:
        print("  无：9 件装备类型互不重复，每部位恰好 1 件。")
    for part, items in part_conflicts.items():
        print("  [%s] 抢同一槽：%s" % (part, items))
    print()
    print("-- 「已穿戴」与「已拥有(容器1)」重复检查 --")
    print("  已穿戴(equipslot 0-8) itemId: %s" % sorted(worn_ids.values()))
    print("  ① 同槽同 itemId 复制品（restore_avatar_owned.py 造的镜像）：%s"
          % (dup_mirror or "无"))
    print("  ② itemId 相同但槽号不同的备用拷贝：%s" % (dup_cross or "无"))
    others = [(s, c[0]) for s, c in sorted(state["avatar"].items())
              if s not in dict(dup_mirror) and (s, c[0]) not in dup_cross]
    print("  ③ 容器1 其余备用件（不动）：%s" % (others or "无"))
    print()


def print_state(title, state):
    print("-- %s --" % title)
    print("  equipslot: %s" % {s: v[0] for s, v in sorted(state["equipslot"].items())})
    print("  avatar   : %s" % {s: v[0] for s, v in sorted(state["avatar"].items())})
    print("  money=%d coin=%d inv_used=%d"
          % (state["money"], state["coin"], state["inventory_used"]))


# --------------------------------------------------------------------------- #
# 主流程
# --------------------------------------------------------------------------- #
def main() -> int:
    ap = argparse.ArgumentParser(description="装扮槽位核对 + 清理已穿戴件的复制品")
    ap.add_argument("--role", type=int, default=24)
    ap.add_argument("--dry", action="store_true", help="只读检查（默认行为）")
    ap.add_argument("--apply", action="store_true", help="实际写库（默认不写）")
    ap.add_argument("--also-cross-slot", action="store_true",
                    help="连 itemId 与已穿戴件相同但槽号不同的备用拷贝也删")
    args = ap.parse_args()
    if args.dry and args.apply:
        ap.error("--dry 与 --apply 不能同时给")
    dry = not args.apply

    state, raw, rows, remap, part_conflicts, dup_mirror, dup_cross, worn_ids = \
        analyse(args.role)
    print_report(args.role, state, rows, remap, part_conflicts, dup_mirror, dup_cross, worn_ids)
    print_state("执行前", state)

    # 需要写的动作：重排（仅错位时）+ 删复制品
    to_remove = list(dup_mirror)
    if args.also_cross_slot:
        to_remove += list(dup_cross)
    actions = []
    if remap:
        actions.append("重排 %d 件" % len(remap))
    if to_remove:
        actions.append("删除容器1复制品 %d 行 %s" % (len(to_remove), to_remove))
    print()
    if not actions:
        print("结论：数据已符合真服语义，无需改动（no-op）。")
        return 0
    print("计划动作：%s" % "；".join(actions))

    if dry:
        print("\n[DRY] 未写库。确认无误后加 --apply 执行。")
        return 0

    # ---- 写库 ----
    store = ItemStore(DB)
    try:
        inv = store.load(args.role)
        if remap:
            # 先把 9 件按规范槽重排（只有错位时才会走到这里；本库 identity）
            tmp = {}
            for item_id, name, etype, cur, want in remap:
                tmp[want] = inv.equipslot.get(cur).clone()
                inv.equipslot.set(cur, InvenItem())
            for want, item in tmp.items():
                inv.equipslot.set(want, item)
        for slot, item_id in to_remove:
            cur = inv.avatar.get(slot)
            if cur is not None and not cur.is_empty() and cur.item_id == item_id:
                inv.avatar.set(slot, InvenItem())
        store.save(inv)
    finally:
        store.close()

    after, _raw_after = read_snapshot(args.role)
    print()
    print_state("执行后", after)
    print()
    # 回读校验
    ok = True
    for slot in range(9):
        cell = after["equipslot"].get(slot)
        if not cell or cell[0] not in EXPECTED_IDS:
            ok = False
            print("  [FAIL] equipslot slot %d 不是预期装扮：%r" % (slot, cell))
    for slot, item_id in to_remove:
        if slot in after["avatar"]:
            ok = False
            print("  [FAIL] avatar slot %d 未清空：%r" % (slot, after["avatar"][slot]))
    if not any(slot in after["avatar"] for slot in range(9)):
        print("  [OK] 装扮容器(1) 的 0-8 已无「已穿戴件」复制品")
    else:
        ok = False
        print("  [FAIL] 装扮容器(1) 0-8 仍有残留：%s"
              % {s: v for s, v in after["avatar"].items() if s < 9})
    kept = {s: v[0] for s, v in after["avatar"].items()}
    print("  [INFO] 容器1 保留行：%s" % kept)
    print("  [INFO] equipslot 9-18 未动：%s"
          % {s: v[0] for s, v in sorted(after["equipslot"].items()) if s >= 9})
    print()
    print("回读校验：%s" % ("PASS" if ok else "FAIL"))
    print("回退：把备份 %s 复制回 items.db（并删除 items.db-wal/-shm），"
          "或 python tools\\restore_avatar_owned.py --apply 重新造镜像。"
          % os.path.join(SRV, "items.db.bak-before-slots-20261115-000000"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
