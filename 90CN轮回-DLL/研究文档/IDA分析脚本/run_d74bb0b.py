# -*- coding: utf-8 -*-
"""反编译 sub_1D74BB0 确认传参"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_d74bb0b.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

try:
    f = ida_funcs.get_func(0x1D74BB0)
    if f:
        cf = ida_hexrays.decompile(f)
        w(str(cf) if cf else "failed")
    else:
        w("no func")
except Exception as e:
    w(f"err {e}")

log.close()
print("DONE")
