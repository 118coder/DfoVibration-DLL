# -*- coding: utf-8 -*-
"""[shake screen] 词条判定: sub_1E21810 + sub_1CF64D0 触发条件"""
import idaapi, idautils, idc, ida_hexrays, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_shake_cond.txt"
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

w("########## A. sub_1E21810 (技能类型判定, [shake screen] 前置) ##########")
w("")
decompile("sub_1E21810", 0x1E21810)

w("")
w("########## B. sub_1CF64D0 里 sub_1E268F0 调用上下文 (汇编) ##########")
w("")
# sub_1E268F0 调用在 0x01CF6EB0, 看前 40 条指令
for ea in range(0x01CF6E70, 0x01CF6EC0):
    d = idc.GetDisasm(ea)
    if d:
        w(f"  0x{ea:08X}: {d}")

log.close()
print("DONE")
