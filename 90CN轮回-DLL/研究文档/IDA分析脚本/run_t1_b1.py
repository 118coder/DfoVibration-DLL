# -*- coding: utf-8 -*-
"""任务1-批次1: 击杀家族剩余方法 + vtable 槽位编号 + 死亡回调确认"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_t1_b1.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

def decompile(fn, addr):
    w(f"===== {fn} (0x{addr:X}) =====")
    try:
        f = ida_funcs.get_func(addr)
        if f is None:
            w("  (no function)")
            return
        cf = ida_hexrays.decompile(f)
        w(str(cf) if cf else "  (decompile failed)")
    except Exception as e:
        w(f"  (error {e})")

w("########## A. 击杀家族剩余方法 ##########")
w("")
for fn, addr in [("sub_1D37C50", 0x1D37C50), ("sub_1D3D110", 0x1D3D110),
                 ("sub_1D32C50", 0x1D32C50), ("sub_1D2E960", 0x1D2E960),
                 ("sub_1D3A060", 0x1D3A060), ("sub_1D2E9B0", 0x1D2E9B0),
                 ("sub_1D3D430", 0x1D3D430), ("sub_1D32C80", 0x1D32C80),
                 ("sub_1D32CA0", 0x1D32CA0), ("sub_1D2F9C0", 0x1D2F9C0)]:
    decompile(fn, addr)
    w("")

w("")
w("########## B. vtable 0x036519E0 槽位编号 (对象 vtable 起始?) ##########")
w("")
# 找 vtable 起始: 0x036519C0 前继续看 (vtable 通常从 RTTI 指针开始)
w("--- 0x03651980 - 0x03651A60 完整槽位 ---")
for ea in range(0x03651980, 0x03651A60, 4):
    v = idaapi.get_dword(ea)
    nm = idc.get_func_name(v) if v and v < 0x40000000 else ""
    w(f"  0x{ea:08X} -> 0x{v:08X} {nm}")

w("")
w("--- 引用 0x036519C0/0x036519E0 的位置 (确认 vtable 归属) ---")
for addr in [0x036519C0, 0x036519E0, 0x036519F8]:
    w(f"[0x{addr:X}]")
    for xr in idautils.XrefsTo(addr):
        w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

w("")
w("--- 谁用 vtable+某偏移取 sub_1D30270: 找 sub_1D30270 所有引用 ---")
w("[sub_1D30270 直接调用者]")
for xr in idautils.XrefsTo(0x1D30270):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

log.close()
print("DONE")
