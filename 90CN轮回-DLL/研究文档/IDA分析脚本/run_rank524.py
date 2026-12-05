# -*- coding: utf-8 -*-
"""评分系统: 定位 mov [ebx+0x524], esi 所在函数并反编译"""
import idaapi, idautils, idc, ida_hexrays, ida_search, ida_bytes, sys

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_rank_524.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== 评分系统: 0x524 写入点定位 ===")
w("")

# 手动字节扫描
def find_bytes(pat, start=0x401000, end=0x5294000):
    p = bytes(pat)
    ea = start
    while ea < end:
        data = idc.get_bytes(ea, len(p))
        if data == p:
            return ea
        ea += 1
        if ea % 0x100000 == 0:
            idaapi.qexit if False else None
    return idc.BADADDR

pattern = bytes.fromhex("89B3240500008D48018BF883FE08750683E902")
ea = find_bytes(pattern)
if ea == idc.BADADDR:
    w("pattern not found, try shorter")
    ea = find_bytes(bytes.fromhex("89B324050000"))
    if ea == idc.BADADDR:
        w("NOT FOUND")
        log.close()
        sys.exit(0)

w(f"FOUND @ 0x{ea:X}")
fn = idaapi.get_func(ea)
if fn:
    fname = idc.get_func_name(fn.start_ea)
    w(f"func: {fname} @ 0x{fn.start_ea:X} size={fn.size()}")
    # 上下文指令
    for seg in idautils.FuncItems(fn.start_ea):
        if seg >= ea - 40 and seg <= ea + 60:
            w(f"  0x{seg:08X}: {idc.GetDisasm(seg)}")
else:
    w("no func")

w("")
# 反编译
w("===== 反编译 =====")
try:
    cf = ida_hexrays.decompile(fn.start_ea)
    txt = str(cf)
    lines = txt.splitlines()
    for i, l in enumerate(lines):
        if "0x524" in l or "524" in l or "esi" in l.lower() or "rank" in l.lower():
            for j in range(max(0, i-4), min(len(lines), i+6)):
                w(f"    {lines[j]}")
            w("    ---")
except Exception as e:
    w(f"ERR {e}")

w("")
# 全函数首 120 行
w("===== 函数开头 =====")
try:
    cf = ida_hexrays.decompile(fn.start_ea)
    for l in str(cf).splitlines()[:120]:
        w(l)
except Exception as e:
    w(f"ERR {e}")

log.close()
print("DONE")
