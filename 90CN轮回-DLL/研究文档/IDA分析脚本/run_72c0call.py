# -*- coding: utf-8 -*-
"""sub_1C617E0 里 sub_1DD72C0 调用参数 (0x1C636F6 附近)"""
import idaapi, idautils, idc, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_72c0call.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

def dump_before(ea, count):
    cur = ea
    lst = []
    for _ in range(count):
        cur = idc.prev_head(cur, ea)
        if cur == idaapi.BADADDR:
            break
        lst.append(cur)
    for e in reversed(lst):
        w(f"  0x{e:X}: {idc.GetDisasm(e)}")
    w(f"  0x{ea:X}: {idc.GetDisasm(ea)}")

w("##### sub_1C617E0 里 sub_1DD72C0 调用 (0x1C636F6) #####")
dump_before(0x1C636F6, 14)

w("")
w("##### sub_1F439E0 里 sub_1DD72C0 调用 (0x1F442B8) #####")
dump_before(0x1F442B8, 14)

w("")
w("##### sub_1F47280 里 sub_1DD72C0 调用 (0x1F474F4) #####")
dump_before(0x1F474F4, 14)

log.close()
print("DONE")
