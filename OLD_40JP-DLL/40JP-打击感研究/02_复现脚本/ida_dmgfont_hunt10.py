# -*- coding: utf-8 -*-
"""40JP 伤害数字咽喉猎杀 第十轮：虚表定位弹出家族。

第九轮：0x4B9DB0 = 经验/金币弹出（角色类虚方法）。数据段搜其地址 → 所在虚表 →
dump 槽位邻居（±0x80），逐槽给出目标函数头部 12 条指令 → 识别伤害数字兄弟方法。
顺带搜 0x4D7960 的数据引用（上一轮只搜了 0x6C1000 之后的段，这次全段搜）。
"""
import struct
import ida_auto, ida_funcs, idautils, idc, ida_bytes

ida_auto.auto_wait()
LO, HI = 0x401000, 0x6C1000

def func_of(ea):
    f = ida_funcs.get_func(ea)
    return f.start_ea if f else None

def find_dword_refs(val):
    needle = struct.pack("<I", val)
    out = []
    for seg in idautils.Segments():
        seg_end = idc.get_segm_end(seg)
        data = ida_bytes.get_bytes(seg, seg_end - seg) or b""
        pos = 0
        while True:
            k = data.find(needle, pos)
            if k < 0:
                break
            pos = k + 1
            out.append(seg + k)
    return out

def head(ea, n=12):
    fs = func_of(ea)
    if fs is None:
        return "  (not func)"
    f = ida_funcs.get_func(fs)
    lines = []
    h, k = f.start_ea, 0
    while h < f.end_ea and k < n:
        lines.append(idc.generate_disasm_line(h, 0))
        h = idc.next_head(h, f.end_ea)
        k += 1
    return "\n      ".join(lines)

# ---- 0x4B9DB0 虚表 ----
print("##### 0x004B9DB0 数据引用")
refs = find_dword_refs(0x004B9DB0)
for r in refs:
    nm = idc.get_name(r)
    print("  @ %08X (%s)" % (r, nm or "unnamed"))

if refs:
    vt = refs[0]
    print("\n##### 虚表邻居 [%08X-0x80 .. +0x80] =====" % vt)
    for off in range(-0x80, 0x88, 4):
        ea = vt + off
        try:
            v = ida_bytes.get_dword(ea)
        except Exception:
            continue
        if not (LO <= v < HI):
            continue
        fs = func_of(v)
        mark = " <<< 本体" if v == 0x004B9DB0 else ""
        print("\n  slot %+d  [%08X] -> %08X func=%s%s" % (off, ea, v,
              ("%08X" % fs) if fs else "?", mark))
        print("      " + head(v, 10))

# ---- 0x4D7960 全段数据引用 ----
print("\n##### 0x004D7960 全段数据引用")
for r in find_dword_refs(0x004D7960):
    print("  @ %08X (%s)" % (r, idc.get_name(r) or "unnamed"))

print("\nDONE")
idc.qexit(0)
