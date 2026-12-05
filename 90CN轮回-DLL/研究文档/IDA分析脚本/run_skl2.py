# -*- coding: utf-8 -*-
"""查 flt_36B1D88 (全局震屏强度) 写入者 = SKL 词条解析处; 及 sub_1682990"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs, ida_xref

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_skl2.txt"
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

def write_dword(val):
    try:
        import struct
        return struct.unpack('<f', struct.pack('<I', val & 0xFFFFFFFF))[0]
    except:
        return None

w("##### A. flt_36B1D88 值 #####")
d = idaapi.get_dword(0x36B1D88)
w(f"  raw dword = 0x{d & 0xFFFFFFFF:08X}  float = {write_dword(d)}")

w("")
w("##### B. flt_36B1D88 写入者 (xref) #####")
for x in idautils.XrefsTo(0x36B1D88, 0):
    f = ida_funcs.get_func(x.frm)
    fn = ida_funcs.get_func_name(x.frm)
    w(f"  write @ 0x{x.frm:X} in {fn}")
    w(f"    {idc.GetDisasm(x.frm)}")

w("")
w("##### C. sub_1682990 (case3 条件) #####")
decompile("sub_1682990", 0x1682990)

w("")
w("##### D. sub_1682D50 (case3 前置) #####")
decompile("sub_1682D50", 0x1682D50)

log.close()
print("DONE")
