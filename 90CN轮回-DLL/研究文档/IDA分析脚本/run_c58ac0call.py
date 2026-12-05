# -*- coding: utf-8 -*-
"""查 sub_1C58AC0 调用点传参 (a2=剩余HP? edx:eax)"""
import idaapi, idautils, idc, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_c58ac0_call.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

def dump_around(ea, back, fwd):
    w(f"===== 0x{ea:X} 附近 {back}..+{fwd} =====")
    e = ea
    for _ in range(back):
        p = idc.prev_head(e, ea)
        if p == idaapi.BADADDR or p == e:
            break
        e = p
    cur = e
    for _ in range(back + fwd):
        d = idc.GetDisasm(cur)
        if d:
            w(f"  0x{cur:X}: {d}")
        nxt = idaapi.next_head(cur, cur + 0x30)
        if nxt == idaapi.BADADDR or nxt == cur:
            break
        cur = nxt

dump_around(0x1CD6FCD, 14, 4)
w("")
dump_around(0x1D74DE3, 14, 4)
w("")
w("===== vtable 0x3998810 槽号 (0x3998810 是哪个 vtable 的槽?) =====")
# 找引用 0x3998810 的 vtable 基址
n = 0
for x in idautils.XrefsTo(0x3998810, 0):
    w(f"  @ 0x{x.frm:X}: {idc.GetDisasm(x.frm)}")
    n += 1
    if n > 10: break

log.close()
print("DONE")
