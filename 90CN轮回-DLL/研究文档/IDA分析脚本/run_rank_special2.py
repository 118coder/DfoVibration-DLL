# -*- coding: utf-8 -*-
"""评分特殊判定调用者: 破招/闪避/暴击场景"""
import idaapi, idautils, idc, ida_hexrays

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_rank_special2.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== 评分特殊判定: sub_1DD2100 调用者反编译 ===")
w("")

for ea, tag in [(0x1593CC0, "caller1"), (0x1593D40, "caller2"), (0x1593DC0, "caller3"), (0x1DD3320, "caller4")]:
    w(f"===== sub_{ea:X} ({tag}) =====")
    try:
        cf = ida_hexrays.decompile(ea)
        w(str(cf))
    except Exception as e:
        w(f"ERR {e}")
    w("")

# sub_1DD2100 的调用上下文 (参数含义)
w("===== 调用点上下文 (sub_1DD2100 各调用处指令) =====")
for xr in idautils.XrefsTo(0x1DD2100):
    w(f"-- call @ 0x{xr.frm:08X} in {idc.get_func_name(xr.frm)} --")
    for ea in range(xr.frm - 30, xr.frm + 10, 4):
        if idaapi.is_loaded(ea):
            w(f"  0x{ea:08X}: {idc.GetDisasm(ea)}")

log.close()
print("DONE")
