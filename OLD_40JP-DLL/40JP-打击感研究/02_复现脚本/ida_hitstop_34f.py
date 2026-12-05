# -*- coding: utf-8 -*-
# 第34轮F: sub_493D00 剩余直接调用者全扫，找速率生产者
import ida_hexrays, idc

def log(s):
    with open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_34f.log", "a", encoding="utf-8") as f:
        f.write(s + "\n")

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_34f.log", "w").close()

# sub_4D50A0 本体全文(79B) + 其余调用者只抽上下文
for fea, full in ((0x4D50A0, True), (0x4D50F0, True), (0x495A10, True),
                  (0x5CABB0, False), (0x5DACE0, False), (0x60F110, False),
                  (0x612390, False), (0x61A070, False), (0x61A400, False), (0x620680, False)):
    try:
        cf = ida_hexrays.decompile(fea)
        txt = str(cf).split("\n") if cf else []
    except Exception as e:
        txt = ["(exception %s)" % e]
    log("### FUNC %08X lines=%d" % (fea, len(txt)))
    if full:
        log("\n".join(txt[:80]))
    else:
        hits = [i for i, l in enumerate(txt) if "493D00" in l]
        shown = set()
        for i in hits:
            for j in range(max(0, i - 14), min(len(txt), i + 5)):
                if j not in shown:
                    shown.add(j)
                    log("%5d: %s" % (j, txt[j]))
            log("   ---")
        if not hits:
            log("(no direct call text)")
    log("")

log("done")
idc.qexit(0)
