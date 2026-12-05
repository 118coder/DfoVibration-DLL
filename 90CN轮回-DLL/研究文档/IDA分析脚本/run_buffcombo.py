# -*- coding: utf-8 -*-
import idaapi, idautils, idc, ida_funcs, ida_hexrays

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_buffcombo.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

def decompile(fn, addr):
    w(f"===== {fn} (0x{addr:X}) =====")
    try:
        f = ida_funcs.get_func(addr)
        if f is None:
            w("  (no function)")
            return
        cf = ida_hexrays.decompile(f)
        w(str(cf) if cf else "  (decompile failed)")
    except Exception as e:
        w(f"  (error {e})")

w("=== getBuffCount 实现 sub_CBD470 (增益数量) ===")
decompile("sub_CBD470", 0xCBD470)

w("")
w("=== getAirComboHpRate 实现 sub_CBD6E0 (凌空连击 HP 率) ===")
decompile("sub_CBD6E0", 0xCBD6E0)

w("")
w("=== isBuff 实现 sub_CBD3F0 (是否有增益) ===")
decompile("sub_CBD3F0", 0xCBD3F0)

log.close()
print("DONE")
