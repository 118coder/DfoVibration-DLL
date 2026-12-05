# -*- coding: utf-8 -*-
# 第34轮I: 最后一跳。A: sub_495310(实体速度总入口)调用者+反编译
# B: sub_47E9D0(参数getter)身份  C: 58FC30 内 495310 调用点上下文
import idautils, idc, ida_funcs, ida_hexrays

def log(s):
    with open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_34i.log", "a", encoding="utf-8") as f:
        f.write(s + "\n")

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_34i.log", "w").close()

def decompile_at(ea, tag, maxlines=250):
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

log("### A. callers of sub_495310")
callers = set()
for x in idautils.XrefsTo(0x495310):
    f = ida_funcs.get_func(x.frm)
    if f:
        callers.add((f.start_ea, f.size()))
        log("  call %08X in func %08X (size=%d)" % (x.frm, f.start_ea, f.size()))
log("")
for fea, sz in sorted(callers):
    if sz <= 4000:
        decompile_at(fea, "A. 速度入口调用者 sub_%X size=%d" % (fea, sz))
    else:
        try:
            cf = ida_hexrays.decompile(fea)
            txt = str(cf).split("\n")
            log("### CONTEXT %08X (large, %d lines) around 495310:" % (fea, len(txt)))
            for i, l in enumerate(txt):
                if "495310" in l:
                    for j in range(max(0, i - 20), min(len(txt), i + 6)):
                        log("%5d: %s" % (j, txt[j]))
                    log("   ---")
            log("")
        except Exception as e:
            log("(exception %s)" % e)

decompile_at(0x47E9D0, "B. sub_47E9D0 参数getter身份", 80)

log("done")
idc.qexit(0)
