# -*- coding: utf-8 -*-
"""伤害类型标志: sub_1825E60 / 1825E30 / 1825E50"""
import idaapi, idautils, idc, ida_hexrays

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_crit6.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== 伤害类型标志函数 ===")
w("")

for ea, tag in [(0x1825E60, "1825E60 主判定"), (0x1825E30, "1825E30 子判定A"), (0x1825E50, "1825E50 子判定B")]:
    w(f"===== sub_{tag} =====")
    try:
        cf = ida_hexrays.decompile(ea)
        w(str(cf))
    except Exception as e:
        w(f"ERR {e}")
    w("")

# 这三个的调用者
w("===== sub_1825E60 调用者 =====")
for xr in idautils.XrefsTo(0x1825E60):
    fn = idc.get_func_name(xr.frm)
    w(f"  0x{xr.frm:08X} func={fn} : {idc.GetDisasm(xr.frm)}")

log.close()
print("DONE")
