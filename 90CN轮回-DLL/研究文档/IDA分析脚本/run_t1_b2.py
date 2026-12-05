# -*- coding: utf-8 -*-
"""任务1-批次2: sub_1E58D70 槽映射 + sub_1D1E9F0 vtable归属 + 1CB9xxx 状态判定"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_t1_b2.txt"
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

def xrefs(addr, name):
    w(f"--- xrefs of {name} ---")
    for xr in idautils.XrefsTo(addr):
        w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

w("########## A. sub_1E58D70 (槽8/7/15→0/1/2) ##########")
w("")
decompile("sub_1E58D70", 0x1E58D70)
w("")
xrefs(0x1E58D70, "sub_1E58D70")

w("")
w("########## B. sub_1D1E9F0 vtable 归属 (0x399D8A0) ##########")
w("")
w("--- 0x399D800 前 64 槽 (找 vtable 起始 RTTI) ---")
for ea in range(0x399D800, 0x399D8A0, 4):
    v = idaapi.get_dword(ea)
    nm = idc.get_func_name(v) if v and v < 0x40000000 else ("RTTI?" if v == 0 else "")
    w(f"  0x{ea:08X} -> 0x{v:08X} {nm}")
w("--- 0x399D8A0 之后 40 槽 ---")
for ea in range(0x399D8A0, 0x399D8A0 + 160, 4):
    v = idaapi.get_dword(ea)
    nm = idc.get_func_name(v) if v and v < 0x40000000 else ""
    w(f"  0x{ea:08X} -> 0x{v:08X} {nm}")

w("")
w("--- 引用 0x399D800 的区域 (vtable 写入者) ---")
for xr in idautils.XrefsTo(0x399D800):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

w("")
w("########## C. 1CB9xxx 战斗状态判定家族 ##########")
w("")
for fn, addr in [("sub_1CB96F0", 0x1CB96F0), ("sub_1CB96A0", 0x1CB96A0),
                 ("sub_1CB9610", 0x1CB9610), ("sub_1CB9870", 0x1CB9870),
                 ("sub_1CB53C0", 0x1CB53C0), ("sub_1CB6760", 0x1CB6760)]:
    decompile(fn, addr)
    w("")

w("")
w("########## D. sub_1D3D430 完整 (复活状态机?) ##########")
w("")
decompile("sub_1D3D430", 0x1D3D430)
w("")
xrefs(0x1D3D430, "sub_1D3D430")

log.close()
print("DONE")
