# -*- coding: utf-8 -*-
"""评分系统更多判定: sub_1DD5050 完整 + 特殊判定触发链"""
import idaapi, idautils, idc, ida_hexrays

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_rank_more.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== 评分系统更多判定 ===")
w("")

# 1. sub_1DD5050 完整 (综合评分)
w("===== sub_1DD5050 完整反编译 =====")
try:
    cf = ida_hexrays.decompile(0x1DD5050)
    txt = str(cf)
    lines = txt.splitlines()
    w(f"(共 {len(lines)} 行)")
    for l in lines:
        w(l)
except Exception as e:
    w(f"ERR {e}")
w("")

log.close()
print("DONE")
