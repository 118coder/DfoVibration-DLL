# -*- coding: utf-8 -*-
import idaapi, idautils, idc, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_enctable.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== dword_42D43E0 (加密表基址) 确认 ===")
for name in ["dword_42D43E0", "dword_42D4420", "dword_42D43E8"]:
    ea = idc.get_name_ea_simple(name)
    w(f"  {name} = 0x{ea:X}" if ea != idc.BADADDR else f"  {name} = NOT FOUND")

w("")
w("=== dword_42D43E0 定义处 (dd 还是指针?) ===")
for ea in range(0x42D43E0, 0x42D4400, 4):
    w(f"  0x{ea:08X}: {idc.GetDisasm(ea)}")

w("")
w("=== 连击 getter vtable+1580 (0x62C) 引用确认 ===")
w("(已在 sub_1DD5050 确认: mov edx,[eax+62Ch]; call edx)")

log.close()
print("DONE")
