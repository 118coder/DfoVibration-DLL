# -*- coding: utf-8 -*-
"""sub_1DA0610 (动画事件震屏条件) + sub_1B91D00 (技能+0xCC) + sub_1E25540 全部调用点"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs, ida_xref

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_skl3.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

def decompile(fn, addr):
    w(f"===== {fn} (0x{addr:X}) =====")
    try:
        f = ida_funcs.get_func(addr)
        if f is None:
            w("  (no function)"); return
        cf = ida_hexrays.decompile(f)
        w(str(cf) if cf else "  (decompile failed)")
    except Exception as e:
        w(f"  (error {e})")

decompile("sub_1DA0610", 0x1DA0610)
w("")
decompile("sub_1B91D00", 0x1B91D00)

w("")
w("===== sub_1E25540 全部调用点 (xref) =====")
w("")
for x in idautils.XrefsTo(0x1E25540, 0):
    fn = ida_funcs.get_func_name(x.frm)
    w(f"  call @ 0x{x.frm:X}  in {fn}")
    w(f"      {idc.GetDisasm(x.frm)}")

log.close()
print("DONE")
