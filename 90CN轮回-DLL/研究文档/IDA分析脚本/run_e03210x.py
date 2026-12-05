# -*- coding: utf-8 -*-
"""背击/破招: sub_E03210 调用者"""
import idaapi, idautils, idc, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_e03210x.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

n = 0
for x in idautils.XrefsTo(0xE03210, 0):
    fn = ida_funcs.get_func_name(x.frm)
    w(f"  @ 0x{x.frm:X} in {fn}: {idc.GetDisasm(x.frm)}")
    n += 1
    if n > 20:
        w("  ..."); break
w(f"  total={n}")

log.close()
print("DONE")
