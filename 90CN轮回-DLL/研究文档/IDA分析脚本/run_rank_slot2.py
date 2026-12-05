# -*- coding: utf-8 -*-
"""各槽号场景语义: 反编译 sub_1DD5050 / sub_1DD40E0 (槽6核心)"""
import idaapi, idautils, idc, ida_hexrays

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_rank_slot2.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== 槽号场景语义 ===")
w("")

for ea, tag in [(0x1DD5050, "1DD5050(槽6核心)"), (0x1DD40E0, "1DD40E0(槽6)"), (0x1DD4D60, "1DD4D60(槽8?)")]:
    w(f"===== sub_{tag} =====")
    try:
        cf = ida_hexrays.decompile(ea)
        w(str(cf))
    except Exception as e:
        w(f"ERR {e}")
    w("")

log.close()
print("DONE")
