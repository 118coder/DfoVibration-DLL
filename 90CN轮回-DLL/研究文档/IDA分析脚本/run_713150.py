# -*- coding: utf-8 -*-
"""查 sub_713150 (sub_7120D0 调用者) 是否分发器 + 它的调用链"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_713150.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("##### 1. sub_713150 反编译 #####")
try:
    f = ida_funcs.get_func(0x713150)
    if f:
        cf = ida_hexrays.decompile(f)
        w(str(cf) if cf else "  failed")
    else:
        w("  no func")
except Exception as e:
    w(f"  err {e}")

w("")
w("##### 2. sub_713150 调用者 #####")
n = 0
for x in idautils.XrefsTo(0x713150, 0):
    fn = ida_funcs.get_func_name(x.frm)
    w(f"  @ 0x{x.frm:X} in {fn}: {idc.GetDisasm(x.frm)}")
    n += 1
    if n > 30:
        w("  ..."); break
w(f"  total={n}")

log.close()
print("DONE")
