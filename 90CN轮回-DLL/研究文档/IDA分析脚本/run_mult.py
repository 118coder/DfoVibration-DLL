# -*- coding: utf-8 -*-
"""伤害类型倍率表 + sub_1E26280 (特殊判定检查)"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs, ida_bytes

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_mult.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("##### dword_419F378 倍率表 (前 30 float) #####")
for i in range(30):
    v = ida_bytes.get_dword(0x419F378 + i * 4)
    import struct
    f = struct.unpack('<f', struct.pack('<I', v))[0]
    w(f"  [0x{0x419F378 + i*4:X}] = 0x{v:08X} = {f:.4f}")

w("")
w("##### sub_1E26280 反编译 #####")
try:
    f = ida_funcs.get_func(0x1E26280)
    if f:
        cf = ida_hexrays.decompile(f)
        w(str(cf) if cf else "  failed")
    else:
        w("  no func")
except Exception as e:
    w(f"  err {e}")

log.close()
print("DONE")
