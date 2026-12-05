# -*- coding: utf-8 -*-
"""sub_1DD3900 槽号分布 + 反编译"""
import idaapi, idautils, idc, ida_hexrays

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_rank_slot.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== sub_1DD3900 槽号分布 ===")
w("")

# 反编译
w("===== sub_1DD3900 =====")
try:
    cf = ida_hexrays.decompile(0x1DD3900)
    w(str(cf))
except Exception as e:
    w(f"ERR {e}")
w("")

# 调用者 + 槽号参数
w("===== sub_1DD3900 调用者 (含槽号 push) =====")
for xr in idautils.XrefsTo(0x1DD3900):
    fn = idc.get_func_name(xr.frm)
    w(f"-- 0x{xr.frm:08X} func={fn} --")
    # 往前找 push 槽号 (push imm)
    for ea in range(xr.frm - 20, xr.frm, 1):
        d = idc.GetDisasm(ea)
        if 'push' in d and any(c.isdigit() for c in d):
            w(f"   0x{ea:08X}: {d}")
            break

log.close()
print("DONE")
