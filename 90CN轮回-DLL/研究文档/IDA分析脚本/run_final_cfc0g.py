# -*- coding: utf-8 -*-
"""第七轮: nkpi_key_decrypt_string 算法 + 加密表导出"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs, ida_bytes

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_final_cfc0g.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("########## nkpi_key_decrypt_string ##########")
w("")
for nm in ["nkpi_key_decrypt_string", "sub_2C653E0", "sub_2C65390"]:
    ea = idc.get_name_ea_simple(nm)
    w(f"{nm} = 0x{ea:X}")
    try:
        f = ida_funcs.get_func(ea)
        if f:
            cf = ida_hexrays.decompile(f)
            w(str(cf) if cf else "  (decompile failed)")
    except Exception as e:
        w(f"  (error {e})")
    w("")

w("")
w("--- sub_2C65430 (nkpi_key_unwrap) 调用 sub_2C65400 系列 xrefs ---")
for xr in idautils.XrefsTo(0x2C65430):
    w(f"  0x{xr.frm:08X} func={idc.get_func_name(xr.frm)} : {idc.GetDisasm(xr.frm)}")

log.close()
print("DONE")
