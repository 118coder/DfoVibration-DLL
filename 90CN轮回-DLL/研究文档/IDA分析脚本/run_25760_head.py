# -*- coding: utf-8 -*-
"""确认 sub_1E25760 首指令 + 参数布局"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs, ida_bytes

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_25760_head.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== sub_1E25760 首指令 ===")
for ea in range(0x1E25760, 0x1E25790):
    d = idc.GetDisasm(ea)
    if d:
        w(f"  0x{ea:08X}: {d}")
    else:
        break

log.close()
print("DONE")
