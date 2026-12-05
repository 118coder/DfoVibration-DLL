# -*- coding: utf-8 -*-
"""伤害类型产生: sub_1CA9190 调用者"""
import idaapi, idautils, idc, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_1ca9190x.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

n = 0
for x in idautils.XrefsTo(0x1CA9190, 0):
    fn = ida_funcs.get_func_name(x.frm)
    w(f"  @ 0x{x.frm:X} in {fn}: {idc.GetDisasm(x.frm)}")
    n += 1
    if n > 30:
        w("  ..."); break
w(f"  total={n}")

log.close()
print("DONE")
