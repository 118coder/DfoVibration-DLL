# -*- coding: utf-8 -*-
# 第34轮K: vt+888(0x378)调用上下文抽取(4C9950) + 4B89D0 全文
import ida_hexrays, idc

def log(s):
    with open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_34k.log", "a", encoding="utf-8") as f:
        f.write(s + "\n")

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_34k.log", "w").close()

cf = ida_hexrays.decompile(0x4C9950)
txt = str(cf).split("\n")
log("### 4C9950 total %d lines" % len(txt))
hits = [i for i, l in enumerate(txt) if "+ 888)" in l or "+378h" in l]
log("hits: %d" % len(hits))
shown = set()
for i in hits:
    for j in range(max(0, i - 12), min(len(txt), i + 4)):
        if j not in shown:
            shown.add(j)
            log("%5d: %s" % (j, txt[j]))
    log("   ---")
log("")

cf = ida_hexrays.decompile(0x4B89D0)
log("### DECOMPILE 004B89D0 (7 sites)")
log(str(cf))

log("done")
idc.qexit(0)
