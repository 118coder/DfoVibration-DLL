"""把「装扮容器(1) 的 0-8 槽」迁移到「身上(equipslot) 的 0-8 槽」。

原因：真服 op2 subtype0 的装备段里 slot 0-8 就是已穿戴的装扮（209 帧实测），
所以穿戴态应当存在 equipslot 0-8；装扮容器(1) 只保存"拥有的装扮"。
旧模型把穿戴态放在容器 1 的 0-8 槽，这里做一次性迁移。

用法： python tools\migrate_avatar_worn.py [--role 24] [--dry]
"""
import argparse
import os
import sys

SRV = r"<USERPROFILE>\Desktop\DNF-5.382-完整打包-20261109-141404\02-模拟服务端"
sys.path.insert(0, SRV)
os.chdir(SRV)

from dnf.items import ItemStore, InvenItem  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--role", type=int, default=24)
ap.add_argument("--dry", action="store_true")
args = ap.parse_args()

store = ItemStore(os.path.join(SRV, "items.db"))
inv = store.load(args.role)

moved = []
for slot in range(0, 9):
    av = inv.avatar.get(slot)
    if av is None or av.is_empty():
        continue
    eq = inv.equipslot.get(slot)
    if eq is not None and not eq.is_empty():
        print("skip slot %d: equipslot 已被占用 item=%s" % (slot, eq.item_id))
        continue
    moved.append((slot, av.item_id))
    if args.dry:
        continue
    inv.equipslot.set(slot, av)
    inv.avatar.set(slot, InvenItem())

if not args.dry and moved:
    store.save(inv)

print(("DRY " if args.dry else "") + "moved %d 行: %s" % (len(moved), moved))
