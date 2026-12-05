# -*- coding: utf-8 -*-
"""查 vtable 0x3998810 归属 + sub_F20BF0 首指令 + sub_F20BF0 调用上下文"""
import idaapi, idautils, idc, ida_funcs, ida_bytes

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_f20bf0b.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("##### 1. vtable 0x3998810 归属 (找 vtable 基址) #####")
# 0x3998810 是 vtable 槽, 往前找 vtable 起始 (连续指针区)
base = 0x3998810
for off in range(0x10, 0x2000, 4):
    cand = base - off
    n = 0
    for x in idautils.XrefsTo(cand, 0):
        n += 1
        if n == 1:
            fn = ida_funcs.get_func_name(x.frm)
            w(f"  vtable 基址候选 0x{cand:X} <- @ 0x{x.frm:X} in {fn}: {idc.GetDisasm(x.frm)}")
    if n > 0:
        break

w("")
w("##### 2. sub_F20BF0 首 12 指令 #####")
ea = 0xF20BF0
for i in range(12):
    d = idc.GetDisasm(ea)
    if not d: break
    w(f"  0x{ea:X}: {d}")
    ea = idaapi.next_head(ea, ea + 0x40)

w("")
w("##### 3. sub_1C58AC0 内 sub_F20BF0 调用上下文 #####")
ea = 0x1C58FB6
lst = []
for _ in range(18):
    ea = idc.prev_head(ea, 0x1C58FB6)
    if ea == idaapi.BADADDR:
        break
    lst.append(ea)
for e in reversed(lst):
    w(f"  0x{e:X}: {idc.GetDisasm(e)}")
w(f"  0x{0x1C58FB6:X}: {idc.GetDisasm(0x1C58FB6)}")

log.close()
print("DONE")
