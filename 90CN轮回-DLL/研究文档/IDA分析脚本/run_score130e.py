# -*- coding: utf-8 -*-
"""第五阶段: E010E0 飘字函数链对 4189A88/n2500 的引用 + 主对象类型"""
import idaapi, idautils, idc, ida_hexrays

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_score_130e.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== 第五阶段: 飘字链关联 ===")
w("")

# 1. E010E0 是否引用 4189A88 或 n2500
w("-- E010E0 (0xE010E0) 引用 --")
for ea in [0x04189A88, 0x04294CE8]:
    hits = []
    fn = idaapi.get_func(0xE010E0)
    if fn:
        for seg in idautils.FuncItems(fn.start_ea):
            d = idc.GetDisasm(seg)
            if hex(ea) in d or idc.get_name(ea) in d:
                hits.append(f"0x{seg:08X}: {d}")
    w(f"0x{ea:X} ({idc.get_name(ea)}): {len(hits)} hits in E010E0")
    for h in hits[:10]:
        w(f"   {h}")
w("")

# 2. E010E0 完整反编译中引用主对象的行
w("-- E010E0 反编译 (前 200 行) --")
try:
    cf = ida_hexrays.decompile(0xE010E0)
    lines = str(cf).splitlines()
    for i, l in enumerate(lines[:200]):
        w(l)
except Exception as e:
    w(f"ERR {e}")
w("")

# 3. n2500 的全部引用者中, 谁同时引用 4189A88 (主对象关联)
w("-- n2500 引用者同时引用 4189A88 的函数 --")
n2500_fns = set()
for xr in idautils.XrefsTo(0x04294CE8):
    fn = idaapi.get_func(xr.frm)
    if fn:
        n2500_fns.add(fn.start_ea)
main_fns = set()
for xr in idautils.XrefsTo(0x04189A88):
    fn = idaapi.get_func(xr.frm)
    if fn:
        main_fns.add(fn.start_ea)
both = n2500_fns & main_fns
w(f"n2500 funcs: {len(n2500_fns)}, main funcs: {len(main_fns)}, both: {len(both)}")
for ea in sorted(both)[:15]:
    w(f"   0x{ea:08X} {idc.get_func_name(ea)}")

log.close()
print("DONE ->", OUT)
