# -*- coding: utf-8 -*-
# 第34轮C: 沿 sub_493D00(+164速率写者) 上爬。A: 本体反编译 B: 4个小包装调用者+它们的调用者
import idautils, idc, ida_funcs, ida_hexrays

def log(s):
    with open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_34c.log", "a", encoding="utf-8") as f:
        f.write(s + "\n")

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_34c.log", "w").close()

def decompile_at(ea, tag, maxlines=300):
    log("### DECOMPILE %08X (%s)" % (ea, tag))
    log("=" * 60)
    try:
        cf = ida_hexrays.decompile(ea)
        if cf:
            txt = str(cf).split("\n")
            log("\n".join(txt[:maxlines]))
            if len(txt) > maxlines:
                log("(...truncated, %d lines)" % len(txt))
        else:
            log("(failed)")
    except Exception as e:
        log("(exception %s)" % e)
    log("")

def callers_of(fea, label):
    callers = set()
    for x in idautils.XrefsTo(fea):
        f = ida_funcs.get_func(x.frm)
        if f:
            callers.add((f.start_ea, f.size()))
    log("### %s sub_%X callers: %s" % (label, fea, ", ".join("%08X(sz%d)" % c for c in sorted(callers)) or "none"))
    log("")
    return callers

decompile_at(0x493D00, "A. sub_493D00 +164速率写者本体", 120)
c1 = callers_of(0x4D50A0, "B1. 小包装")
c2 = callers_of(0x4D50F0, "B2. 小包装")
c3 = callers_of(0x495A10, "B3. 小包装")
c4 = callers_of(0x494240, "B4. 小包装")
for fea, sz in sorted(c1 | c2 | c3 | c4):
    if sz <= 900:
        decompile_at(fea, "C. 速率包装的调用者 sub_%X size=%d" % (fea, sz))

log("done")
idc.qexit(0)
