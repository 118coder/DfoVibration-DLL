# -*- coding: utf-8 -*-
import idaapi, idautils, idc, ida_name

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_query_n2500.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== 查询关键符号 ===")
for name in ["n2500", "dword_4187B54", "dword_4189A98", "dword_4189AC0",
             "dword_4189720", "ui_manager_frame_owner_global"]:
    ea = idc.get_name_ea_simple(name)
    w(f"  {name} = 0x{ea:X}" if ea != idc.BADADDR else f"  {name} = NOT FOUND")

w("")
w("=== 0x4187B54 / 0x4294CE8 处自动名 ===")
for addr in [0x4187B54, 0x4294CE8, 0x4189A98, 0x4189AC0, 0x4189720]:
    nm = idc.get_name(addr)
    w(f"  0x{addr:08X} -> '{nm}'")

log.close()
print("DONE")
