# -*- coding: utf-8 -*-
"""确认 sub_1D74BB0 调 sub_1C58AC0 的传参"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_d74bb0.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("===== 0x1D74DE3 (sub_1D74BB0 内) 前 18 条指令 =====")
cur = 0x1D74DE3
lst = []
for _ in range(20):
    cur = idc.prev_head(cur, 0x1D74DE3)
    if cur == idaapi.BADADDR:
        break
    lst.append(cur)
for ea in reversed(lst):
    w(f"  0x{ea:X}: {idc.GetDisasm(ea)}")
w(f"  0x{0x1D74DE3:X}: {idc.GetDisasm(0x1D74DE3)}")

log.close()
print("DONE")
