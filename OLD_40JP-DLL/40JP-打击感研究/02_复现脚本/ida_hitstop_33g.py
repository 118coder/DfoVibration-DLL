# -*- coding: utf-8 -*-
# 第33轮G: A: 枚举4名字(0x6CAF88)与周边字符串 B: 40A130调用者=管理器全局
# C: 含00494680的虚表=动画类虚表, 列全槽位, 反编译大槽位(绘制/效果应用器)
import idaapi, idautils, idc, ida_funcs, ida_bytes, ida_hexrays

def log(s):
    with open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_33g.log", "a", encoding="utf-8") as f:
        f.write(s + "\n")

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_33g.log", "w").close()

def decompile_at(ea, tag, maxlines=200):
    log("### DECOMPILE %08X (%s)" % (ea, tag))
    log("=" * 60)
    try:
        cf = ida_hexrays.decompile(ea)
        if cf:
            txt = str(cf).split("\n")
            log("\n".join(txt[:maxlines]))
            if len(txt) > maxlines:
                log("(... truncated, %d lines total)" % len(txt))
        else:
            log("(decompile failed)")
    except Exception as e:
        log("(exception: %s)" % e)
    log("")

# ---------- A. 0x6CAF50-0x6CAFD0 字符串区 dump ----------
log("### A. strings 0x6CAF50-0x6CAFD0")
ea = 0x6CAF50
while ea < 0x6CAFD0:
    s = idc.get_strlit_contents(ea, -1, idc.STRTYPE_C)
    if s:
        log("  %08X: %s" % (ea, s.decode("utf-8", "replace")))
        ea += len(s) + 1
    else:
        ea += 1
log("")

# ---------- B. sub_40A130 调用者(管理器全局定位) ----------
log("### B. callers of sub_40A130")
for x in idautils.XrefsTo(0x40A130):
    f = ida_funcs.get_func(x.frm)
    log("  from %08X in func %s" % (x.frm, ("%08X" % f.start_ea) if f else "?"))
log("")

# ---------- C. 含 0x494680 的虚表 ----------
log("### C. vtable containing 00494680")
hits = []
seg = idaapi.get_segm_by_name(".rdata")
start, end = (seg.start_ea, seg.end_ea) if seg else (0x680000, 0x6E0000)
ea = start
while ea < end - 4:
    if ida_bytes.get_dword(ea) == 0x494680:
        hits.append(ea)
    ea += 4
log("slots holding 00494680: " + ", ".join("%08X" % h for h in hits))
for h in hits:
    vt = h
    while vt - 4 >= start:
        d = ida_bytes.get_dword(vt - 4)
        if 0x401000 <= d < 0x680000 and ida_funcs.get_func(d):
            vt -= 4
        else:
            break
    idx = (h - vt) // 4
    log("vtable start: %08X, parser 00494680 at index %d" % (vt, idx))
    # 列全槽位
    slot = 0
    while vt + slot * 4 < end:
        d = ida_bytes.get_dword(vt + slot * 4)
        if not (0x401000 <= d < 0x680000 and ida_funcs.get_func(d)):
            break
        f = ida_funcs.get_func(d)
        nm = ida_name if False else None
        log("  slot %2d (+%3d): %08X  size=%d" % (slot, slot * 4, d, f.size() if f else -1))
        slot += 1
    log("")
    # 反编译中等大小的槽位(绘制/更新/析构之外的逻辑槽)
    slot = 0
    while vt + slot * 4 < end:
        d = ida_bytes.get_dword(vt + slot * 4)
        f = ida_funcs.get_func(d)
        if not (0x401000 <= d < 0x680000 and f):
            break
        if 200 <= f.size() <= 6000 and d not in (0x494680,):
            decompile_at(d, "C. anim vtable slot %d (+%d), size=%d" % (slot, slot * 4, f.size()), maxlines=260)
        slot += 1

log("done")
idc.qexit(0)
