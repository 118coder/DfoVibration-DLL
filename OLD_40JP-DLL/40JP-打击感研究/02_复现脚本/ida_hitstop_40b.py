# -*- coding: utf-8 -*-
# 第40轮B: A: 动画核心区 mov [reg+60h], imm 扫描=条件位掩码 setter
# B: unk_9789A0 xref = [command] 键序存储/匹配器
import idaapi, idautils, idc, ida_funcs, ida_bytes, ida_hexrays

def log(s):
    with open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_40b.log", "a", encoding="utf-8") as f:
        f.write(s + "\n")

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_40b.log", "w").close()

def decompile_at(ea, tag, maxlines=220):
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

log("### A. mov [reg+60h], imm32 (C7 4x 60) in 0x490000-0x4A6000")
cands = set()
ea = 0x490000
while ea < 0x4A6000:
    if ida_bytes.get_byte(ea) == 0xC7:
        b1 = ida_bytes.get_byte(ea + 1)
        if 0x40 <= b1 <= 0x47 and b1 != 0x44 and ida_bytes.get_byte(ea + 2) == 0x60:
            f = ida_funcs.get_func(ea)
            if f:
                cands.add(f.start_ea)
            ea += 7
            continue
    ea += 1
log("functions: " + ", ".join("%08X" % c for c in sorted(cands)))
for fea in sorted(cands)[:4]:
    decompile_at(fea, "A. +60h writer sub_%X" % fea, 160)
log("")

log("### B. xrefs to unk_9789A0 ([command] 键序存储)")
for x in idautils.XrefsTo(0x9789A0):
    f = ida_funcs.get_func(x.frm)
    log("  %08X in %s" % (x.frm, ("%08X sz%d" % (f.start_ea, f.size())) if f else "data"))
log("")
log("done")
idc.qexit(0)
