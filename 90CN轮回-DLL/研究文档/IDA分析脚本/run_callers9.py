# -*- coding: utf-8 -*-
import idaapi, idautils, idc

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_callers_9e20.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== sub_1DD9E20 / sub_1DD9B70 调用者 (确认 this=ecx 来源) ===")
for target in [0x1DD9E20, 0x1DD9B70]:
    w(f"===== callers of sub_{target:X} =====")
    for xr in idautils.XrefsTo(target):
        fn = idc.get_func_name(xr.frm)
        w(f"  0x{xr.frm:08X} func={fn}")
        # dump preceding 8 instructions to see ecx setup
        for ea in range(xr.frm - 12, xr.frm):
            w(f"    0x{ea:08X}: {idc.GetDisasm(ea)}")
        w("")

log.close()
print("DONE")
