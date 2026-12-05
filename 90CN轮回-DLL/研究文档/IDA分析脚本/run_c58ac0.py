# -*- coding: utf-8 -*-
"""验证 sub_1C58AC0 调用者 + 参数语义 (a2=剩余HP?)"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_c58ac0.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("##### sub_1C58AC0 调用者 #####")
n = 0
for x in idautils.XrefsTo(0x1C58AC0, 0):
    fn = ida_funcs.get_func_name(x.frm)
    w(f"  @ 0x{x.frm:X} in {fn}: {idc.GetDisasm(x.frm)}")
    n += 1
    if n > 25:
        w("  ..."); break
w(f"  total={n}")

w("")
w("##### sub_1C58AC0 首 20 条指令 (确认参数取用) #####")
ea = 0x1C58AC0
for i in range(20):
    d = idc.GetDisasm(ea)
    if not d:
        break
    w(f"  0x{ea:X}: {d}")
    ea = idaapi.next_head(ea, ea + 0x30)

log.close()
print("DONE")
