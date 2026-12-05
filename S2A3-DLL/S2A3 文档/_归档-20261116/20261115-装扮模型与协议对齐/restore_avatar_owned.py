"""把「身上(equipslot) 0-8 槽」的装扮**复制**回「装扮容器(1) 0-8 槽」。

背景：真服语义是「拥有」与「已穿戴」分离——
  * 装扮容器(1) = 玩家拥有的装扮（客户端「装扮页」列的是它）
  * equipslot 0-8 = 已穿戴（真服 op2 subtype0 装备段里就是这些槽）
所以同一个物品会同时出现在两处：一处表示拥有、一处表示穿着。
上一个迁移把容器 1 的 0-8 清空了，导致「装扮页」看不到那 9 件（其实没丢）。

用法： python tools\\restore_avatar_owned.py [--role 24] [--dry]
"""
import argparse
import os
import sys

SRV = r"<USERPROFILE>\Desktop\DNF-5.382-完整打包-20261109-141404\02-模拟服务端"
sys.path.insert(0, SRV)
os.chdir(SRV)

from dnf.items import ItemStore  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--role", type=int, default=24)
ap.add_argument("--dry", action="store_true")
args = ap.parse_args()

store = ItemStore(os.path.join(SRV, "items.db"))
inv = store.load(args.role)

restored = []
for slot in range(0, 9):
    eq = inv.equipslot.get(slot)
    if eq is None or eq.is_empty():
        continue
    av = inv.avatar.get(slot)
    if av is not None and not av.is_empty() and av.item_id == eq.item_id:
        continue                       # 已经是同一件，跳过
    restored.append((slot, eq.item_id))
    if args.dry:
        continue
    inv.avatar.set(slot, eq.clone())

if not args.dry and restored:
    store.save(inv)

print(("DRY " if args.dry else "") + "restored %d 行: %s" % (len(restored), restored))
