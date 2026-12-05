# -*- coding: utf-8 -*-
"""第八阶段: 主对象 +0x110 语义 (评分对象确认)"""
import idaapi, idautils, idc, ida_hexrays

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_score_130h.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== 第八阶段: 主对象 +0x110 语义 ===")
w("")

# 1. sub_1E7F410 返回 *(this+21), 该值如何被用 (callers 传参)
w("-- sub_1E7F410 反编译 (完整) --")
try:
    cf = ida_hexrays.decompile(0x1E7F410)
    w(str(cf))
except Exception as e:
    w(f"ERR {e}")
w("")

# 2. sub_1E7F410 的调用者中, 返回值立即 +0x110 访问的 (mov eax, [eax+110h] 模式)
w("-- sub_1E7F410 调用者中返回后访问 +110h 的 --")
import re
visited = set()
for xr in idautils.XrefsTo(0x1E7F410):
    fn = idaapi.get_func(xr.frm)
    if not fn or fn.start_ea in visited:
        continue
    visited.add(fn.start_ea)
    # 在函数体内找 [reg+110h] 读取
    hits = []
    for seg in idautils.FuncItems(fn.start_ea):
        d = idc.GetDisasm(seg)
        m = re.match(r'\s*(mov|lea|cmp|add|sub)\s+(eax|ecx|edx|esi|edi|ebx),\s*\[(\w+)\+110h\]', d)
        if m:
            hits.append(f"0x{seg:08X}: {d}")
    if hits:
        w(f"-- {idc.get_func_name(fn.start_ea)} @0x{fn.start_ea:X} --")
        for h in hits[:8]:
            w(f"   {h}")
w("")

# 3. 关键: 反编译 sub_10547A0 与 sub_138D9A0 (130c 找到的 +110 访问者)
for ea in [0x10547A0, 0x138D9A0, 0x15C3EB0, 0x1EE29D0]:
    w(f"===== {idc.get_func_name(ea)} @ 0x{ea:X} =====")
    try:
        cf = ida_hexrays.decompile(ea)
        lines = str(cf).splitlines()
        for i, l in enumerate(lines):
            if "110" in l:
                for j in range(max(0, i-3), min(len(lines), i+4)):
                    w(f"    {lines[j]}")
                w("    ---")
    except Exception as e:
        w(f"ERR {e}")
    w("")

log.close()
print("DONE ->", OUT)
