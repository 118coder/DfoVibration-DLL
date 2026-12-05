"""只读检查 items.db 里 role 24 的三个容器（背包/身上/装扮）。

做法：先把线上 DB 用 SQLite backup API 快照到 _tmp（源连接 read-only），
再对**快照**用 ItemStore 解析（ItemStore.load 会写库，但写的是快照，不碰线上）。
"""
import os
import sqlite3
import sys

SRV = r"<USERPROFILE>\Desktop\DNF-5.382-完整打包-20261109-141404\02-模拟服务端"
TMP = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\_tmp"
LIVE = os.path.join(SRV, "items.db")
SNAP = os.path.join(TMP, "items_snapshot.db")
ROLE = 24

os.makedirs(TMP, exist_ok=True)
if os.path.exists(SNAP):
    os.remove(SNAP)

src = sqlite3.connect("file:%s?mode=ro" % LIVE.replace("\\", "/"), uri=True)
dst = sqlite3.connect(SNAP)
src.backup(dst)
dst.close()
src.close()
print("snapshot ->", SNAP)

sys.path.insert(0, SRV)
os.chdir(SRV)
from dnf.items import ItemStore  # noqa: E402

store = ItemStore(SNAP)
inv = store.load(ROLE)

print("\n== 背包 inventory ==")
rows = list(inv.inventory.iter_items())
print("rows:", len(rows))
for slot, item in sorted(rows, key=lambda r: r[0])[:40]:
    print("  slot %-3d item=%-8d n=%s type=%s" % (slot, item.item_id, getattr(item, "count", getattr(item, "stack", "?")), getattr(item, "item_type", "?")))

print("\n== 身上 equipslot ==")
rows = list(inv.equipslot.iter_items())
print("rows:", len(rows))
for slot, item in sorted(rows, key=lambda r: r[0]):
    print("  slot %-3d item=%-8d type=%s" % (slot, item.item_id, getattr(item, "item_type", "?")))

print("\n== 装扮 avatar ==")
rows = list(inv.avatar.iter_items())
print("rows:", len(rows))
for slot, item in sorted(rows, key=lambda r: r[0]):
    print("  slot %-3d item=%-8d type=%s" % (slot, item.item_id, getattr(item, "item_type", "?")))
