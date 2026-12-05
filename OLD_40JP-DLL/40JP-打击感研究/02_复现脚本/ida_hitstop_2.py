# -*- coding: utf-8 -*-
"""hit stop 课题第二轮：
1) 反编译：sub_424AB0(暴击触发) sub_4D6810(延时伤) sub_4D6CA0(命中prologue)
   sub_4D49E0(ATTACKED回调) sub_4E85E0(CRITHIT) sub_4E8770(UNIONHIT) sub_4E88A0(HITEFF)
2) 角色类虚表发现：找 0x4D4D40(HP setter/DMGAPPLY vt+728) 所在槽 → 推虚表基址
   → dump 命中主处理器用到的全部槽位函数地址
3) STUCK 系字符串 xref
"""
import struct
import ida_auto, idautils, ida_funcs, ida_bytes, ida_segment, idc
import ida_hexrays

ida_auto.auto_wait()

def hdr(s):
    print("")
    print("=" * 78)
    print("### " + s)
    print("=" * 78)

def dec(ea, label):
    hdr("DECOMPILE %08X (%s)" % (ea, label))
    try:
        cf = ida_hexrays.decompile(ea)
        print(str(cf) if cf else "(None)")
    except Exception as e:
        print("  DECOMP_FAIL: %s" % e)

for ea, lb in [
    (0x424AB0, "暴击时被调 (500,50)"),
    (0x4D6810, "延时伤害对象创建"),
    (0x4D6CA0, "命中主处理器 prologue"),
    (0x4D49E0, "ATTACKED 被击回调(state 273)"),
    (0x4E85E0, "CRITHIT CriticalHit.ani"),
    (0x4E8770, "UNIONHIT"),
    (0x4E88A0, "HITEFF 通用命中特效"),
]:
    dec(ea, lb)

# ---- 角色虚表发现 ----
hdr("vtable discovery: slots containing 0x4D4D40 (HP setter, vt byte+728)")
seg_text_lo, seg_text_hi = 0x401000, 0x6C1000
found_slots = []
for seg in idautils.Segments():
    s = ida_segment.getseg(seg)
    if s.perm & ida_segment.SEGPERM_WRITE or (s.perm & ida_segment.SEGPERM_READ):
        pass
    nm = ida_segment.get_segm_name(s)
    if nm not in (".rdata", ".data"):
        continue
    buf = ida_bytes.get_bytes(s.start_ea, s.end_ea - s.start_ea) or b""
    for off in range(0, len(buf) - 4, 4):
        v = struct.unpack_from("<I", buf, off)[0]
        if v == 0x4D4D40:
            va = s.start_ea + off
            found_slots.append(va)
            print("  slot @ %08X -> 0x4D4D40 (vtable base candidate %08X)" % (va, va - 728))
print("  total slots: %d" % len(found_slots))

SLOT_OFFS = [40, 120, 128, 140, 212, 228, 248, 308, 348, 436, 544, 552, 560,
             628, 640, 644, 648, 660, 724, 728, 736, 776, 840, 936, 964, 1020]
hdr("character vtable slot dump (offsets used by hit master)")
bases = sorted(set(sl - 728 for sl in found_slots))
for B in bases:
    # sanity: [B-4] should be a plausible RTTI locator pointer into image
    rtti_ptr = ida_bytes.get_dword(B - 4) if B >= 4 else 0
    ok = 0x400000 <= rtti_ptr < 0xC00000
    print("")
    print("-- vtable base %08X (RTTI@-4=%08X %s)" % (B, rtti_ptr, "ok" if ok else "?"))
    if not ok:
        continue
    for d in SLOT_OFFS:
        fn = ida_bytes.get_dword(B + d)
        mark = ""
        if fn == 0x4D4D40: mark = " <-- HP setter"
        if fn == 0x4D71B0: mark = " <-- hit master"
        if seg_text_lo <= fn < seg_text_hi:
            print("  +%4d  %08X%s" % (d, fn, mark))
        else:
            print("  +%4d  %08X (non-code)%s" % (d, fn, mark))

# ---- 找 hit master 0x4D71B0 的虚表槽 ----
hdr("slots containing 0x4D71B0 (hit master)")
for seg in idautils.Segments():
    s = ida_segment.getseg(seg)
    nm = ida_segment.get_segm_name(s)
    if nm not in (".rdata", ".data"):
        continue
    buf = ida_bytes.get_bytes(s.start_ea, s.end_ea - s.start_ea) or b""
    for off in range(0, len(buf) - 4, 4):
        v = struct.unpack_from("<I", buf, off)[0]
        if v == 0x4D71B0:
            print("  slot @ %08X" % (s.start_ea + off))

# ---- STUCK 字符串 xref ----
hdr("xrefs to STUCK strings")
for va, lb in [(0x6F9AC4, "STUCK_BLUNT"), (0x6F9AD0, "STUCK_BLADE"), (0x6F9F20, "STUCK(stat)"),
               (0x7391ED, "STUCK@7391ED"), (0x73A6FC, "STUCK@73A6FC"), (0x73ACBD, "STUCK@73ACBD"),
               (0x73A324, "CRITICAL_UP")]:
    print("-- %s @ %08X" % (lb, va))
    for xr in idautils.XrefsTo(va):
        f = ida_funcs.get_func(xr.frm)
        print("   ref %08X in func %s" % (xr.frm, ("%08X" % f.start_ea) if f else "(none)"))

print("")
print("ALL_DONE")
idc.qexit(0)
