# -*- coding: utf-8 -*-
import idaapi, idautils, idc

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_encdisasm.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== sub_2C66980 完整反汇编 (确认 dword_42D43E0 是指针还是数组) ===")
for ea in range(0x2C66980, 0x2C669B0):
    w(f"  0x{ea:08X}: {idc.GetDisasm(ea)}")

w("")
w("=== dword_42D43E0 的所有引用 (看谁初始化它) ===")
for xr in idautils.XrefsTo(0x42D43E0):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

log.close()
print("DONE")
