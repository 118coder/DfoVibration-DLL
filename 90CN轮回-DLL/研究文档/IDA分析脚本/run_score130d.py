# -*- coding: utf-8 -*-
"""第四阶段: 0x4294CE8(n2500) 周边 + main obj cache 结构 + 0x110 偏移"""
import idaapi, idautils, idc, ida_hexrays

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_score_130d.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== 第四阶段 ===")
w("")

# 1. 0x4294CE8 周边内存布局 (0x4294CE0-0x4294F20)
w("-- 0x4294CE8 (n2500) 周边 0x60 字节 --")
for off in range(0, 0x60, 4):
    ea = 0x4294CE8 + off - 0x20
    v = idc.get_wide_dword(ea)
    nm = idc.get_name(ea)
    tag = f"  [{nm}]" if nm else ""
    w(f"  0x{ea:08X}: 0x{v:08X}{tag}")

w("")
# 2. sub_1E7F0F0 (cache lookup 返回什么)
w("-- sub_1E7F0F0 --")
try:
    cf = ida_hexrays.decompile(0x1E7F0F0)
    for l in str(cf).splitlines()[:50]:
        w(l)
except Exception as e:
    w(f"ERR {e}")

w("")
# 3. n2500 的写点 (谁给 0x4294CE8 赋值)
w("-- 0x4294CE8 写引用 --")
wn = 0
for xr in idautils.XrefsTo(0x4294CE8):
    d = idc.GetDisasm(xr.frm)
    if "mov" in d.lower() and "4294CE8" in d:
        fn = idc.get_func_name(xr.frm)
        w(f"  0x{xr.frm:08X}: {d}  func={fn}")
        wn += 1
        if wn > 25:
            w("  ...")
            break
w(f"write xrefs shown: {wn}")

w("")
# 4. 0x110 语义: 搜索 n2500 解引用后 +0x110 (评分字段假设)
w("-- 含 'n2500' 且访问 +0x110 的函数 --")
visited = set()
for xr in idautils.XrefsTo(0x4294CE8):
    fn = idaapi.get_func(xr.frm)
    if not fn or fn.start_ea in visited:
        continue
    visited.add(fn.start_ea)
    hits = []
    for seg in idautils.FuncItems(fn.start_ea):
        d = idc.GetDisasm(seg)
        if "110h" in d and ("[ecx" in d or "[eax" in d or "[edx" in d or "[esi" in d or "[edi" in d or "[ebp" in d or "[esp" in d):
            hits.append(f"0x{seg:08X}: {d}")
    if hits:
        w(f"-- {idc.get_func_name(fn.start_ea)} @0x{fn.start_ea:X}: {len(hits)} hits --")
        for h in hits[:5]:
            w(f"   {h}")

log.close()
print("DONE ->", OUT)
