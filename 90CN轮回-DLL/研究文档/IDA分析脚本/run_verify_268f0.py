# -*- coding: utf-8 -*-
"""验证 sub_1E268F0 / sub_1E25540 首指令"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs, ida_bytes

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_verify_268f0.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

for addr, name in [(0x1E268F0, "sub_1E268F0"), (0x1E25540, "sub_1E25540"), (0x00E010E0, "sub_E010E0")]:
    w(f"===== {name} (0x{addr:X}) 前 24 字节 =====")
    b = ida_bytes.get_bytes(addr, 24)
    w("  " + (b.hex(" ") if b else "N/A"))
    w("  disasm:")
    for ea in range(addr, min(addr + 24, addr + 32)):
        d = idc.GetDisasm(ea)
        if d:
            w(f"    0x{ea:08X}: {d}")
        else:
            break
    w("")

log.close()
print("DONE")
