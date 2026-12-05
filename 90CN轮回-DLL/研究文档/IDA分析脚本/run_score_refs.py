# -*- coding: utf-8 -*-
"""评分对象 dword_4187B54 的所有使用 (字段偏移)"""
import idaapi, idautils, idc, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_score_refs.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("##### dword_4187B54 引用 #####")
n = 0
for x in idautils.XrefsTo(0x4187B54, 0):
    fn = ida_funcs.get_func_name(x.frm)
    w(f"  @ 0x{x.frm:X} in {fn}: {idc.GetDisasm(x.frm)}")
    n += 1
    if n > 40:
        w("  ..."); break
w(f"  total={n}")

log.close()
print("DONE")
