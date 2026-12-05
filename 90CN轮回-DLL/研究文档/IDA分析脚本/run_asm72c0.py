# -*- coding: utf-8 -*-
"""反汇编 0x1C63500~0x1C63710 (sub_1C617E0 里 sub_1DD72C0 调用前)"""
import idaapi, idautils, idc

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_asm72c0.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

ea = 0x1C63500
end = 0x1C63710
while ea < end:
    d = idc.GetDisasm(ea)
    if d:
        w(f"  0x{ea:X}: {d}")
    nxt = idaapi.next_head(ea, end)
    if nxt == idaapi.BADADDR or nxt <= ea:
        break
    ea = nxt

log.close()
print("DONE")
