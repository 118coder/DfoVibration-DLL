# -*- coding: utf-8 -*-
"""背击/破招: sub_E010E0 完整反编译 (飘字参数/字段模式)"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_e010e0_full.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

try:
    f = ida_funcs.get_func(0xE010E0)
    if f:
        cf = ida_hexrays.decompile(f)
        s = str(cf) if cf else "  failed"
        lines = s.split("\n")
        w(f"  (total {len(lines)} lines)")
        for l in lines[:120]:
            w(l)
    else:
        w("  no func")
except Exception as e:
    w(f"  err {e}")

w("")
w("##### sub_E010E0 调用者 (前 15) #####")
n = 0
for x in idautils.XrefsTo(0xE010E0, 0):
    fn = ida_funcs.get_func_name(x.frm)
    w(f"  @ 0x{x.frm:X} in {fn}: {idc.GetDisasm(x.frm)}")
    n += 1
    if n > 15:
        w("  ..."); break
w(f"  total={n}")

log.close()
print("DONE")
