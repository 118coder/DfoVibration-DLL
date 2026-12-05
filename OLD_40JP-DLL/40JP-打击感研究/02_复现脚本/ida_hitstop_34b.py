# -*- coding: utf-8 -*-
# 第34轮B: 千分值换算调用者=聚合器。A: 反编译 42F390/42FB60/4BCDF0/4BD510
# B: 虚表0x6C3B7C 在 .data/.bss 的存储点=速率类全局
import idaapi, idautils, idc, ida_funcs, ida_bytes, ida_hexrays, ida_segment

def log(s):
    with open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_34b.log", "a", encoding="utf-8") as f:
        f.write(s + "\n")

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_34b.log", "w").close()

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

for fea in (0x42F390, 0x42FB60, 0x4BCDF0, 0x4BD510):
    f = ida_funcs.get_func(fea)
    decompile_at(fea, "A. 千分值调用者 sub_%X size=%d" % (fea, f.size()))

log("### B. .data/.bss dwords == 0x6C3B7C")
for seg_ea in idautils.Segments():
    seg = ida_segment.getseg(seg_ea)
    nm = ida_segment.get_segm_name(seg)
    if nm not in (".data", ".bss"):
        continue
    ea = seg.start_ea
    while ea < seg.end_ea - 4:
        if ida_bytes.get_dword(ea) == 0x6C3B7C:
            log("  %s %08X" % (nm, ea))
        ea += 4
log("")

log("done")
idc.qexit(0)
