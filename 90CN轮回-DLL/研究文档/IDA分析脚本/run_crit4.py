# -*- coding: utf-8 -*-
"""实时评分更新器 sub_1E2CE10 (特殊判定触发)"""
import idaapi, idautils, idc, ida_hexrays

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_crit4.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== sub_1E2CE10 实时评分更新器 ===")
w("")

w("===== sub_1E2CE10 完整反编译 =====")
try:
    cf = ida_hexrays.decompile(0x1E2CE10)
    w(str(cf))
except Exception as e:
    w(f"ERR {e}")
w("")

w("===== sub_1E2CE10 调用者 =====")
for xr in idautils.XrefsTo(0x1E2CE10):
    fn = idc.get_func_name(xr.frm)
    w(f"  0x{xr.frm:08X} func={fn} : {idc.GetDisasm(xr.frm)}")

log.close()
print("DONE")
