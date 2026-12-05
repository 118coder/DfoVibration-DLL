# -*- coding: utf-8 -*-
"""查 sub_1CA9360 (sub_1CF64D0 调用者) 语义 + 触发场景"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_1ca9360.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("##### 1. sub_1CA9360 反编译 #####")
try:
    f = ida_funcs.get_func(0x1CA9360)
    if f:
        cf = ida_hexrays.decompile(f)
        w(str(cf) if cf else "  failed")
    else:
        w("  no func")
except Exception as e:
    w(f"  err {e}")

w("")
w("##### 2. sub_1CA9360 调用者 #####")
n = 0
for x in idautils.XrefsTo(0x1CA9360, 0):
    fn = ida_funcs.get_func_name(x.frm)
    w(f"  @ 0x{x.frm:X} in {fn}: {idc.GetDisasm(x.frm)}")
    n += 1
    if n > 20:
        w("  ..."); break
w(f"  total={n}")

log.close()
print("DONE")
