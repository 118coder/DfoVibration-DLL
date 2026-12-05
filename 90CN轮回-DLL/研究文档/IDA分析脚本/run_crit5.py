# -*- coding: utf-8 -*-
"""成对判定函数: 暴击/破招/背击 语义"""
import idaapi, idautils, idc, ida_hexrays

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_crit5.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== 成对判定函数语义 ===")
w("")

for ea, tag in [(0x1DD3DC0, "1DD3DC0 A-攻?"), (0x1DD3D20, "1DD3D20 A-防?"),
                (0x1DD3F00, "1DD3F00 B-攻?"), (0x1DD3E60, "1DD3E60 B-防?"),
                (0x1DD40E0, "1DD40E0 槽6")]:
    w(f"===== sub_{tag} =====")
    try:
        cf = ida_hexrays.decompile(ea)
        w(str(cf))
    except Exception as e:
        w(f"ERR {e}")
    w("")

# sub_1E2CE10 中 225 行附近上下文 (v17 = sub_1593DC0(v16) + 1 的完整逻辑)
w("===== sub_1E2CE10 215-270 行 (判定顺序) =====")
try:
    cf = ida_hexrays.decompile(0x1E2CE10)
    lines = str(cf).splitlines()
    for i in range(215, min(270, len(lines))):
        w(f"{i}: {lines[i]}")
except Exception as e:
    w(f"ERR {e}")

log.close()
print("DONE")
