# -*- coding: utf-8 -*-
"""背击/破招: sub_1DD9180 (评分点发送) 调用者"""
import idaapi, idautils, idc, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_dd9180.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

def xrefs_to(addr, label, limit=40):
    w(f"===== {label} (0x{addr:X}) xref =====")
    n = 0
    for x in idautils.XrefsTo(addr, 0):
        fn = ida_funcs.get_func_name(x.frm)
        w(f"  @ 0x{x.frm:X} in {fn}: {idc.GetDisasm(x.frm)}")
        n += 1
        if n > limit:
            w("  ..."); break
    w(f"  total={n}")

xrefs_to(0x1DD9180, "sub_1DD9180 (评分点发送)")

w("")
w("##### sub_1DD72C0 (评分事件发送) 调用者 #####")
xrefs_to(0x1DD72C0, "sub_1DD72C0")

log.close()
print("DONE")
