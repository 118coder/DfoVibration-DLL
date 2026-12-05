# -*- coding: utf-8 -*-
"""评分链路: sub_1DD4D60 / sub_1DD2100 / dword_4187B54 语义"""
import idaapi, idautils, idc, ida_hexrays

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_rank_chain.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== 评分链路分析 ===")
w("")

# 1. sub_1DD2100 (取评分值)
w("===== sub_1DD2100 =====")
try:
    cf = ida_hexrays.decompile(0x1DD2100)
    w(str(cf))
except Exception as e:
    w(f"ERR {e}")
w("")

# 2. sub_1DD4D60 (评分对象)
w("===== sub_1DD4D60 =====")
try:
    cf = ida_hexrays.decompile(0x1DD4D60)
    for l in str(cf).splitlines()[:60]:
        w(l)
except Exception as e:
    w(f"ERR {e}")
w("")

# 3. dword_4187B54 引用
w("===== dword_4187B54 xrefs =====")
cnt = 0
for xr in idautils.XrefsTo(0x4187B54):
    w(f"  0x{xr.frm:08X}: {idc.GetDisasm(xr.frm)} func={idc.get_func_name(xr.frm)}")
    cnt += 1
    if cnt > 25:
        w("  ...")
        break
w(f"total: {cnt}")

log.close()
print("DONE")
