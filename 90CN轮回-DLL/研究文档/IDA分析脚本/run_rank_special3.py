# -*- coding: utf-8 -*-
"""评分特殊判定: sub_1DD3140 / sub_1DD3230 / sub_1DD39E0"""
import idaapi, idautils, idc, ida_hexrays

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_rank_special3.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== 评分特殊判定深层 ===")
w("")

for ea, tag in [(0x1DD3140, "1DD3140"), (0x1DD3230, "1DD3230"), (0x1DD39E0, "1DD39E0"), (0x1593BE0, "1593BE0"), (0x1593960, "1593960")]:
    w(f"===== sub_{tag} =====")
    try:
        cf = ida_hexrays.decompile(ea)
        w(str(cf))
    except Exception as e:
        w(f"ERR {e}")
    w("")

log.close()
print("DONE")
