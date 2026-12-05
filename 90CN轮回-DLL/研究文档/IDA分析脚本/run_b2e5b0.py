# -*- coding: utf-8 -*-
"""确认 sub_2B2E5B0 调用链 + sub_1E26F00/sub_1E26930 首指令"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_b2e5b0.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

def xrefs_to(addr, label, limit=20):
    w(f"===== {label} (0x{addr:X}) xref =====")
    n = 0
    for x in idautils.XrefsTo(addr, 0):
        fn = ida_funcs.get_func_name(x.frm)
        w(f"  @ 0x{x.frm:X} in {fn}: {idc.GetDisasm(x.frm)}")
        n += 1
        if n > limit:
            w("  ..."); break
    w(f"  total={n}")

w("##### 1. sub_2B2E5B0 调用者 #####")
xrefs_to(0x2B2E5B0, "sub_2B2E5B0")

w("")
w("##### 2. sub_1E26F00 首 10 指令 #####")
ea = 0x1E26F00
for i in range(10):
    d = idc.GetDisasm(ea)
    if not d: break
    w(f"  0x{ea:X}: {d}")
    ea = idaapi.next_head(ea, ea + 0x40)

w("")
w("##### 3. sub_1E26930 首 10 指令 #####")
ea = 0x1E26930
for i in range(10):
    d = idc.GetDisasm(ea)
    if not d: break
    w(f"  0x{ea:X}: {d}")
    ea = idaapi.next_head(ea, ea + 0x40)

w("")
w("##### 4. sub_2B2E5B0 后半段 (sub_1E26F00 调用上下文) #####")
ea = 0x2B2E94D - 0x20
for i in range(30):
    d = idc.GetDisasm(ea)
    if d: w(f"  0x{ea:X}: {d}")
    ea = idaapi.next_head(ea, ea + 0x40)

log.close()
print("DONE")
