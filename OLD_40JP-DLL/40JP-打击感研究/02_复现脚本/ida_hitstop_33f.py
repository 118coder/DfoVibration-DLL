# -*- coding: utf-8 -*-
# 第33轮F: Shader系统=固定管线。A: GRAPHIC EFFECT字符串解析器反查(枚举名->值->字段)
# B: 管理器虚表定位+vt+28/vt+36槽位实现反编译  C: sub_67BA58
import idaapi, idautils, idc, ida_funcs, ida_bytes, ida_name, ida_hexrays

def log(s):
    with open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_33f.log", "a", encoding="utf-8") as f:
        f.write(s + "\n")

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_hitstop_33f.log", "w").close()

def decompile_at(ea, tag):
    log("### DECOMPILE %08X (%s)" % (ea, tag))
    log("=" * 60)
    try:
        cf = ida_hexrays.decompile(ea)
        if cf:
            log(str(cf))
        else:
            log("(decompile failed)")
    except Exception as e:
        log("(exception: %s)" % e)
    log("")

def xrefs_to(ea):
    return [x.frm for x in idautils.XrefsTo(ea)]

# ---------- A. 字符串 xref 反查 ----------
targets = {
    "MONOCHROME": 0x6CAF7C,
    "DODGE": 0x6CAF9A,
    "'GRAPHIC EFFECT]'": 0x6CAFB1,
}
for name, sea in targets.items():
    log("### A. xrefs to %s @ %08X" % (name, sea))
    refs = xrefs_to(sea)
    log("refs: " + ", ".join("%08X" % r for r in refs))
    log("")

# 反编译引用这些字符串的函数(去重)
funcs = set()
for name, sea in targets.items():
    for r in xrefs_to(sea):
        f = ida_funcs.get_func(r)
        if f:
            funcs.add(f.start_ea)
for fea in sorted(funcs):
    f = ida_funcs.get_func(fea)
    if f and f.size() <= 20000:
        decompile_at(fea, "A. GRAPHIC EFFECT parser, size=%d" % f.size())

# ---------- B. 找包含 sub_40A130 的虚表 ----------
log("### B. vtable containing 0040A130")
hits = []
seg = idaapi.get_segm_by_name(".rdata")
start, end = (seg.start_ea, seg.end_ea) if seg else (0x680000, 0x6E0000)
ea = start
while ea < end - 4:
    if ida_bytes.get_dword(ea) == 0x40A130:
        hits.append(ea)
    ea += 4
log("slots holding 0040A130: " + ", ".join("%08X" % h for h in hits))
for h in hits:
    # 向上回溯找虚表起点(连续函数指针)
    vt = h
    while vt - 4 >= start:
        d = ida_bytes.get_dword(vt - 4)
        if 0x401000 <= d < 0x680000 and ida_funcs.get_func(d):
            vt -= 4
        else:
            break
    idx = (h - vt) // 4
    log("vtable start guess: %08X, 0040A130 at index %d" % (vt, idx))
    # 反编译 vt+28(idx7) 与 vt+36(idx9) 槽位
    for off, slot_name in ((28, "vt+28 渲染状态设置"), (36, "vt+36 纹理阶段状态设置")):
        fea = ida_bytes.get_dword(vt + off)
        if ida_funcs.get_func(fea):
            decompile_at(fea, "B. %s vtable slot @%08X" % (slot_name, vt))
        else:
            log("vt+%d -> %08X not a function" % (off, fea))
log("")

# ---------- C. sub_67BA58 (设备相关薄函数) ----------
decompile_at(0x67BA58, "C. sub_67BA58 (设备薄函数, 40A130尾用)")

log("done")
idc.qexit(0)
