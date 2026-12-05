# -*- coding: utf-8 -*-
# 第33轮J(收尾): A: sub_491630(混合还原) B: sub_424760(精灵四边形提交器) C: sub_42B420(alpha脉动)
import idaapi, idc, ida_funcs, ida_hexrays

def log(s):
    with open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_33j.log", "a", encoding="utf-8") as f:
        f.write(s + "\n")

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_33j.log", "w").close()

def decompile_at(ea, tag, maxlines=200):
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

decompile_at(0x491630, "A. sub_491630 blend restore", 80)
decompile_at(0x424760, "B. sub_424760 sprite quad submitter", 220)
decompile_at(0x42B420, "C. sub_42B420 alpha pulse helper", 60)

log("done")
idc.qexit(0)
