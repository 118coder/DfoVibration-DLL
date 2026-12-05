# -*- coding: utf-8 -*-
"""sub_1E3B7D0 里 sub_1E25760 调用上下文 (震屏时机)"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_25760_ctx.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("########## A. sub_1E3B7D0 @0x1E3BF36 调用上下文 (汇编) ##########")
w("")
for ea in range(0x1E3BEE0, 0x1E3BF50):
    d = idc.GetDisasm(ea)
    if d:
        w(f"  0x{ea:08X}: {d}")

w("")
w("########## B. sub_1E26930 @0x1E26979 调用上下文 (汇编) ##########")
w("")
for ea in range(0x1E26930, 0x1E26990):
    d = idc.GetDisasm(ea)
    if d:
        w(f"  0x{ea:08X}: {d}")

log.close()
print("DONE")
