# -*- coding: utf-8 -*-
"""暴击/破招/背击 独立判定精确定位"""
import idaapi, idautils, idc, ida_hexrays

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_crit_break_back.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== 暴击/破招/背击 独立判定 ===")
w("")

# 1. sub_1FCC580 (特殊攻击: 暴击/破招/背击 候选)
w("===== sub_1FCC580 (特殊攻击判定) =====")
try:
    cf = ida_hexrays.decompile(0x1FCC580)
    w(str(cf))
except Exception as e:
    w(f"ERR {e}")
w("")

# 2. sub_2547110 (特殊攻击 case 0/4/8/12)
w("===== sub_2547110 (特殊攻击判定2) =====")
try:
    cf = ida_hexrays.decompile(0x2547110)
    w(str(cf))
except Exception as e:
    w(f"ERR {e}")
w("")

log.close()
print("DONE")
