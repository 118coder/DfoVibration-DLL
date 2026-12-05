# -*- coding: utf-8 -*-
"""确认 0x7884C0 (OnTargetDie) 调用者 + off_40F09BC 引用, 判断是否怪物死亡信号"""
import idaapi, idautils, idc, ida_funcs

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_ondie.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")
def w(s=""):
    log.write(str(s) + "\n")
    print(s)

def xrefs_to(addr, label, limit=40):
    w(f"===== {label} (0x{addr:X}) xref =====")
    n = 0
    for x in idautils.XrefsTo(addr, 0):
        fn = ida_funcs.get_func_name(x.frm)
        w(f"  @ 0x{x.frm:X} in {fn}: {idc.GetDisasm(x.frm)}")
        n += 1
        if n > limit:
            w("  ..."); break
    w(f"  total={n}")

xrefs_to(0x7884C0, "OnTargetDie 0x7884C0")

w("")
w("===== off_40F09BC (Lua 回调名) 值 =====")
v = idaapi.get_dword(0x40F09BC)
w(f"  off_40F09BC = 0x{v:08X}")

w("")
w("===== sub_1D1E9F0 内 ++n3[5747] 汇编 (定位写 0x59CC) =====")
# 搜 sub_1D1E9F0 里引用 0x59CC 的指令
f = ida_funcs.get_func(0x1D1E9F0)
if f:
    ea = f.start_ea
    while ea < f.end_ea:
        dis = idc.GetDisasm(ea)
        if dis and '59CC' in dis:
            w(f"  0x{ea:X}: {dis}")
        ea = idaapi.next_head(ea, f.end_ea)

log.close()
print("DONE")
