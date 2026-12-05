# -*- coding: utf-8 -*-
"""hit stop 课题第六轮（收口）：
1) ★ 全库冻结点清单：XrefsTo sub_699030(冻结)/sub_698FE0(解冻)/sub_698F90(设倒计时)
   → 每个调用点 + 所在函数 + 函数大小（分类用）
2) 硬直施加器调用点：.text 扫 call [reg+0xE4]（vt+228 槽位）→ 所在函数
3) sub_4E48D0（受击后结算）反编译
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

def func_of(ea):
    f = ida_funcs.get_func(ea)
    if not f:
        return None, 0
    return f.start_ea, f.end_ea - f.start_ea

hdr("freeze inventory: XrefsTo sub_699030 (FREEZE clock)")
for xr in idautils.XrefsTo(0x699030):
    if not (0x401000 <= xr.frm < 0x6C1000):
        continue
    fs, sz = func_of(xr.frm)
    print("  call %08X  in func %s (size %d)" % (xr.frm, ("%08X" % fs) if fs else "(none)", sz))

hdr("unfreeze inventory: XrefsTo sub_698FE0 (RESUME clock)")
for xr in idautils.XrefsTo(0x698FE0):
    if not (0x401000 <= xr.frm < 0x6C1000):
        continue
    fs, sz = func_of(xr.frm)
    print("  call %08X  in func %s (size %d)" % (xr.frm, ("%08X" % fs) if fs else "(none)", sz))

hdr("countdown inventory: XrefsTo sub_698F90 (set countdown)")
n = 0
for xr in idautils.XrefsTo(0x698F90):
    if not (0x401000 <= xr.frm < 0x6C1000):
        continue
    fs, sz = func_of(xr.frm)
    print("  call %08X  in func %s (size %d)" % (xr.frm, ("%08X" % fs) if fs else "(none)", sz))
    n += 1
print("  total: %d" % n)

# ---- vt+228 (0xE4) 调用点扫描 ----
hdr("call sites: call [reg+0E4h] (stuck setter vt+228) in .text")
seg = ida_segment.get_segm_by_name(".text")
buf = ida_bytes.get_bytes(seg.start_ea, seg.end_ea - seg.start_ea) or b""
regs = ["eax", "ecx", "edx", "ebx", "esp", "ebp", "esi", "edi"]
cnt = 0
for off in range(0, len(buf) - 6):
    if buf[off] == 0xFF and 0x90 <= buf[off+1] <= 0x97 and buf[off+2:off+6] == b"\xE4\x00\x00\x00":
        va = seg.start_ea + off
        f = ida_funcs.get_func(va)
        print("  call %08X via [%s+0E4h] in func %s" % (va, regs[buf[off+1]&7], ("%08X" % f.start_ea) if f else "(none)"))
        cnt += 1
print("  total: %d" % cnt)

def dec(ea, label):
    hdr("DECOMPILE %08X (%s)" % (ea, label))
    try:
        cf = ida_hexrays.decompile(ea)
        print(str(cf) if cf else "(None)")
    except Exception as e:
        print("  DECOMP_FAIL: %s" % e)

dec(0x4E48D0, "受击后结算（vt+516 尾部静态调用）")

print("")
print("ALL_DONE")
idc.qexit(0)
