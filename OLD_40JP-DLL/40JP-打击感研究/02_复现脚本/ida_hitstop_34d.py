# -*- coding: utf-8 -*-
# 第34轮D: 消歧。sub_494240本体(速率vs部件id) + 4319E0(值计算) + 4C4890/4AF560/432640
import idautils, idc, ida_funcs, ida_hexrays

def log(s):
    with open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_34d.log", "a", encoding="utf-8") as f:
        f.write(s + "\n")

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_34d.log", "w").close()

def decompile_at(ea, tag, maxlines=280):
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

decompile_at(0x494240, "A. sub_494240 本体(132B)", 60)
decompile_at(0x4319E0, "B. sub_4319E0 值计算", 160)
decompile_at(0x4C4890, "C. sub_4C4890 (681B)", 240)
decompile_at(0x4AF560, "D. sub_4AF560 (225B)", 100)
decompile_at(0x432640, "E. sub_432640 (881B, 493D00调用者)", 260)

log("done")
idc.qexit(0)
