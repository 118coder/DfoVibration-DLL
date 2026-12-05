# -*- coding: utf-8 -*-
"""伤害类型 a4 来源: sub_1CF5F30 调用者"""
import idaapi, idautils, idc, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_cf5f30.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("##### sub_1CF5F30 调用者 #####")
n = 0
for x in idautils.XrefsTo(0x1CF5F30, 0):
    fn = ida_funcs.get_func_name(x.frm)
    w(f"  @ 0x{x.frm:X} in {fn}: {idc.GetDisasm(x.frm)}")
    n += 1
    if n > 30:
        w("  ..."); break
w(f"  total={n}")

w("")
w("##### sub_1C617E0 调用者 #####")
n = 0
for x in idautils.XrefsTo(0x1C617E0, 0):
    fn = ida_funcs.get_func_name(x.frm)
    w(f"  @ 0x{x.frm:X} in {fn}: {idc.GetDisasm(x.frm)}")
    n += 1
    if n > 30:
        w("  ..."); break
w(f"  total={n}")

log.close()
print("DONE")
