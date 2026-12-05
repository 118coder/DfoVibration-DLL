# -*- coding: utf-8 -*-
# 第36轮A: 飘字系统。A: sub_4D7960(飘字咽喉)全文 B: sub_4D71B0 尾部+40/+44 装配段上下文
# C: sub_432EA0(字符串键特效派发) D: CNNumberSet 构造器 426BD0 + vtable
import idaapi, idautils, idc, ida_funcs, ida_bytes, ida_hexrays

def log(s):
    with open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_36a.log", "a", encoding="utf-8") as f:
        f.write(s + "\n")

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_36a.log", "w").close()

def decompile_at(ea, tag, maxlines=300):
    log("### DECOMPILE %08X (%s)" % (ea, tag))
    log("=" * 60)
    try:
        cf = ida_hexrays.decompile(ea)
        if cf:
            txt = str(cf).split("\n")
            log("\n".join(txt[:maxlines]))
            if len(txt) > maxlines:
                log("(...truncated %d lines)" % len(txt))
        else:
            log("(failed)")
    except Exception as e:
        log("(exception %s)" % e)
    log("")

decompile_at(0x4D7960, "A. sub_4D7960 飘字咽喉", 260)

cf = ida_hexrays.decompile(0x4D71B0)
txt = str(cf).split("\n")
log("### B. sub_4D71B0 total %d lines, +40/+44 装配段:" % len(txt))
hits = [i for i, l in enumerate(txt) if "+ 40)" in l or "+ 44)" in l or "+40h" in l or "+44h" in l]
shown = set()
for i in hits:
    for j in range(max(0, i - 10), min(len(txt), i + 8)):
        if j not in shown:
            shown.add(j)
            log("%5d: %s" % (j, txt[j]))
    log("   ---")
log("")

decompile_at(0x432EA0, "C. sub_432EA0 字符串键特效派发", 200)
decompile_at(0x426BD0, "D1. sub_426BD0 CNNumberSet 构造器", 120)
decompile_at(0x44E0D0, "D2. sub_44E0D0 common5 写点(+40/+44)", 160)

log("done")
idc.qexit(0)
