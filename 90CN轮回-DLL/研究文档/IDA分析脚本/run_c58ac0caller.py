# -*- coding: utf-8 -*-
"""反编译 sub_1CD6D30 (sub_1C58AC0 调用者), 确认 a2 传参"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_c58ac0_caller.txt"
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
        w(str(cf) if cf else "  failed")
    except Exception as e:
        w(f"  err {e}")

decompile("sub_1CD6D30", 0x1CD6D30)

w("")
w("===== 0x1CD6FCD 前 12 条指令 (call 传参) =====")
cur = 0x1CD6FCD
for _ in range(14):
    cur = idc.prev_head(cur, 0x1CD6FCD)
    if cur == idaapi.BADADDR:
        break
# 现在 cur 是 call 前 14 条的位置
for _ in range(16):
    d = idc.GetDisasm(cur)
    if d:
        w(f"  0x{cur:X}: {d}")
    cur = idaapi.next_head(cur, 0x1CD7000)

log.close()
print("DONE")
