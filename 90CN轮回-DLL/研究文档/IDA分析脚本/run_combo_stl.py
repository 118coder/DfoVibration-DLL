# -*- coding: utf-8 -*-
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_combo_stl.txt"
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

w("=== STL 访问器 (确定连击容器结构) ===")
for fn, addr in [
    ("sub_2C66980", 0x2C66980),   # 读容器值 (单)
    ("sub_2C66CA0", 0x2C66CA0),   # 读容器 pair (sub_1DD5050 连击用)
    ("sub_2C669F0", 0x2C669F0),
    ("sub_2C66A60", 0x2C66A60),
    ("sub_2C66AD0", 0x2C66AD0),
    ("sub_2C66C20", 0x2C66C20),
]:
    decompile(fn, addr)

w("")
w("=== sub_1DD5050 连击读取片段反汇编 (确认容器偏移) ===")
for ea in range(0x1DD5540, 0x1DD55C0):
    w(f"  0x{ea:08X}: {idc.GetDisasm(ea)}")

log.close()
print("DONE")
