# -*- coding: utf-8 -*-
"""槽场景函数: sub_1DD40E0 / sub_1DD4040 + 场景索引来源"""
import idaapi, idautils, idc, ida_hexrays

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_rank_slot3.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== 槽场景函数 ===")
w("")

for ea, tag in [(0x1DD40E0, "1DD40E0 槽6场景"), (0x1DD4040, "1DD4040 综合值"), (0x1DD4D60, "1DD4D60 取伤害")]:
    w(f"===== sub_{tag} =====")
    try:
        cf = ida_hexrays.decompile(ea)
        w(str(cf))
    except Exception as e:
        w(f"ERR {e}")
    w("")

# n2500 vtable+3028 = 场景索引/槽号来源
w("===== n2500 vtable+3028 函数 (场景索引) =====")
# 找到该虚函数: 从 sub_1DD4D60 调用点反推 vtable 偏移 3028
# vtable+3028 => 3028/4 = 757 槽
w("(3028/4 = 槽 757, 即 n2500 vtable[757])")

log.close()
print("DONE")
