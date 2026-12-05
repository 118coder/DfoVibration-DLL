# -*- coding: utf-8 -*-
# 第34轮E: 大函数中只抽 493D00(速率写者)调用点上下文
import ida_hexrays, idc

def log(s):
    with open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_34e.log", "a", encoding="utf-8") as f:
        f.write(s + "\n")

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_34e.log", "w").close()

for fea in (0x4C5250, 0x4C9950, 0x4B99C0, 0x4BA730):
    try:
        cf = ida_hexrays.decompile(fea)
        txt = str(cf).split("\n") if cf else []
    except Exception as e:
        txt = ["(exception %s)" % e]
    log("### FUNC %08X lines=%d" % (fea, len(txt)))
    hits = [i for i, l in enumerate(txt) if "493D00" in l or "4D50A0" in l]
    log("hits: %d" % len(hits))
    shown = set()
    for i in hits:
        for j in range(max(0, i - 18), min(len(txt), i + 6)):
            if j not in shown:
                shown.add(j)
                log("%5d: %s" % (j, txt[j]))
        log("   ---")
    log("")

log("done")
idc.qexit(0)
