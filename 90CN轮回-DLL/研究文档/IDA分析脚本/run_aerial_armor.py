# -*- coding: utf-8 -*-
import idaapi, idautils, idc, ida_funcs, ida_hexrays

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_aerial_armor.txt"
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

w("=== sub_A9F120 (凌空追击, 槽10, v3文档) ===")
decompile("sub_A9F120", 0xA9F120)

w("")
w("=== sub_136CFC0 (破甲, 槽4/5, v3文档) ===")
decompile("sub_136CFC0", 0x136CFC0)

w("")
w("=== OnResetComboDamage 字符串描述符引用上下文 ===")
for ea in range(0x036BE000, 0x036BE300):
    d = idc.GetDisasm(ea)
    if d and 'dd ' in d:
        # 看数据引用
        pass

w("=== OnResetComboDamage (0x36BE024) xrefs 详细 ===")
for xr in idautils.XrefsTo(0x36BE024):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

log.close()
print("DONE")
