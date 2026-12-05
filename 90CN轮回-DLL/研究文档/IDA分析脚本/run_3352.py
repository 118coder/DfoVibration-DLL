# -*- coding: utf-8 -*-
"""查 sub_1CF64D0 的 vtable+3352 调用目标 + sub_218D5B0 反编译"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs, ida_bytes

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_3352.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("##### 1. sub_1CF64D0 里 0D18h (3352) 相关指令 #####")
f = ida_funcs.get_func(0x1CF64D0)
if f:
    ea = f.start_ea
    while ea < f.end_ea:
        d = idc.GetDisasm(ea)
        if d and ('0D18h' in d or '3352' in d):
            w(f"  0x{ea:X}: {d}")
        ea = idaapi.next_head(ea, f.end_ea)

w("")
w("##### 2. sub_218D5B0 反编译 (另一个 [shake screen] 触发点) #####")
try:
    f = ida_funcs.get_func(0x218D5B0)
    if f:
        cf = ida_hexrays.decompile(f)
        w(str(cf) if cf else "  failed")
    else:
        w("  no func")
except Exception as e:
    w(f"  err {e}")

log.close()
print("DONE")
