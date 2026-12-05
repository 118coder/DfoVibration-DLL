# -*- coding: utf-8 -*-
# 第33轮I: 枚举应用器sub_491530调用者=绘制路径。A: xref清单 B: 反编译调用者(确认帧+40来源+还原序列)
# C: 解析器加载器sub_494E40  D: dword_79C0A4(管理器全局)引用计数
import idaapi, idautils, idc, ida_funcs, ida_hexrays, ida_bytes, ida_xref

def log(s):
    with open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_33i.log", "a", encoding="utf-8") as f:
        f.write(s + "\n")

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_33i.log", "w").close()

def decompile_at(ea, tag, maxlines=320):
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

# ---------- A. sub_491530 调用者 ----------
log("### A. callers of sub_491530 (blend-mode applier)")
callers = set()
for x in idautils.XrefsTo(0x491530):
    f = ida_funcs.get_func(x.frm)
    if f:
        callers.add(f.start_ea)
        log("  call %08X in func %08X (size=%d)" % (x.frm, f.start_ea, f.size()))
    else:
        log("  call %08X (no func)" % x.frm)
log("")

# ---------- B. 反编译调用者 ----------
for fea in sorted(callers):
    f = ida_funcs.get_func(fea)
    if f and f.size() <= 20000:
        decompile_at(fea, "B. applier caller, size=%d" % f.size())

# ---------- C. 解析器加载器 sub_494E40 ----------
decompile_at(0x494E40, "C. .ani loader sub_494E40 (calls parser)", maxlines=120)

# ---------- D. dword_79C0A4 引用计数 ----------
log("### D. xrefs to dword_79C0A4 (manager global)")
cnt = 0
funcs = set()
for x in idautils.XrefsTo(0x79C0A4):
    cnt += 1
    f = ida_funcs.get_func(x.frm)
    if f:
        funcs.add(f.start_ea)
log("total refs: %d, in %d distinct functions" % (cnt, len(funcs)))
log("")

log("done")
idc.qexit(0)
