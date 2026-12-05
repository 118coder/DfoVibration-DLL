# -*- coding: utf-8 -*-
"""hit stop 课题第四轮：
1) ★ 战斗调度器 sub_4471E0 全文反编译（命中登记唯一调用点，飘字 ret 归因处）
2) 参数归属核实：sub_4D71B0 入口反汇编 + sub_4E5DC0 调用处反汇编
3) HITEFF/CRITHIT/守备特效的调用者（xrefs）
4) 定时器族 sub_699000/698F90/699030/698FE0 反编译
5) 角色虚表 +240/+244 槽（剩余硬直的读数对）
"""
import ida_auto, idautils, ida_funcs, ida_bytes, idc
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

def dis(ea, n, label):
    hdr("DISASM %08X (%s)" % (ea, label))
    cur = ea
    for _ in range(n):
        print("  %08X  %s" % (cur, idc.generate_disasm_line(cur, 0)))
        cur = idc.next_head(cur)

dec(0x4471E0, "战斗调度器（唯一调用 hit master 的函数）")
dis(0x4D71B0, 30, "hit master 入口（参数装载）")

# sub_4E5DC0 调用点：master 内 call sub_4E5DC0 的位置
hdr("locate call sub_4E5DC0 inside sub_4D71B0")
for xr in idautils.XrefsTo(0x4E5DC0):
    print("  xref from %08X" % xr.frm)
    if 0x4D71B0 <= xr.frm < 0x4D7968:
        dis(xr.frm - 40, 22, "context before call sub_4E5DC0")

hdr("xrefs to HITEFF 0x4E88A0 / CRITHIT 0x4E85E0 / GUARD 0x4E9760")
for tgt in (0x4E88A0, 0x4E85E0, 0x4E9760):
    print("-- target %08X" % tgt)
    for xr in idautils.XrefsTo(tgt):
        f = ida_funcs.get_func(xr.frm)
        print("   ref %08X in func %s" % (xr.frm, ("%08X" % f.start_ea) if f else "(none)"))

for ea, lb in [
    (0x699000, "timer: get now"),
    (0x698F90, "timer: set countdown"),
    (0x699030, "timer: start/resume"),
    (0x698FE0, "timer: stop/pause"),
]:
    dec(ea, lb)

hdr("character vtable slots +240/+244 (remaining-stuck read pair)")
for d in (240, 244):
    fn = ida_bytes.get_dword(0x6CC7CC + d)
    print("  +%d -> %08X" % (d, fn))
    try:
        cf = ida_hexrays.decompile(fn)
        print(str(cf) if cf else "(None)")
    except Exception as e:
        print("  DECOMP_FAIL: %s" % e)

print("")
print("ALL_DONE")
idc.qexit(0)
