# -*- coding: utf-8 -*-
# 第35轮A: 过场演出清单 + 影子。
# A: "VISIBLE SHADOW" 0x6C90A4 xref -> 容器反编译
# B: sub_4C5250 字符串字面量清单(过场/技能名/演出音效)
# C: sub_4C5250 vt+876(移动锁)+固定速率 vt+888 联合上下文(过场 case 特征)
import idautils, idc, ida_funcs, ida_hexrays

def log(s):
    with open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_35a.log", "a", encoding="utf-8") as f:
        f.write(s + "\n")

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_35a.log", "w").close()

def decompile_at(ea, tag, maxlines=200):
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

log("### A. xrefs to 'VISIBLE SHADOW' 006C90A4")
for x in idautils.XrefsTo(0x6C90A4):
    f = ida_funcs.get_func(x.frm)
    log("  from %08X in func %s" % (x.frm, ("%08X sz%d" % (f.start_ea, f.size())) if f else "?"))
log("")

cf = ida_hexrays.decompile(0x4C5250)
txt = str(cf).split("\n")
log("### B. sub_4C5250 字符串字面量 (%d lines):" % len(txt))
import re
seen = set()
for i, l in enumerate(txt):
    for m in re.finditer(r'"([^"]{3,60})"', l):
        s = m.group(1)
        if s not in seen:
            seen.add(s)
            log("  %5d: %s" % (i, s))
log("")

log("### C. sub_4C5250 vt+876 上下文 (移动锁/过场特征):")
hits = [i for i, l in enumerate(txt) if "+ 876)" in l]
shown = set()
for i in hits:
    for j in range(max(0, i - 6), min(len(txt), i + 8)):
        if j not in shown:
            shown.add(j)
            log("%5d: %s" % (j, txt[j]))
    log("   ---")
log("")

log("done")
idc.qexit(0)
