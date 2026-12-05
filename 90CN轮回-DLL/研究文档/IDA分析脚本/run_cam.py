# -*- coding: utf-8 -*-
"""确认相机对象: sub_ACF600 / sub_ACF610 语义 + sub_1E25540 字段"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_cam.txt"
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

w("########## A. sub_ACF600 / sub_ACF610 (相机 getter) ##########")
w("")
decompile("sub_ACF600", 0xACF600)
w("")
decompile("sub_ACF610", 0xACF610)
w("")
w("--- xrefs of sub_ACF600 (前25) ---")
cnt = 0
for xr in idautils.XrefsTo(0xACF600):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")
    cnt += 1
    if cnt >= 25:
        break
w("")
w("--- xrefs of sub_ACF610 (前25) ---")
cnt = 0
for xr in idautils.XrefsTo(0xACF610):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")
    cnt += 1
    if cnt >= 25:
        break

w("")
w("########## B. sub_1E25540 字段写确认 (1952/1956/1988/2020) ##########")
w("")
decompile("sub_1E25540 (再确认)", 0x1E25540)

log.close()
print("DONE")
