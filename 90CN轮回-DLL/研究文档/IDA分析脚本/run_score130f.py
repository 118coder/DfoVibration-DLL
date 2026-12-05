# -*- coding: utf-8 -*-
"""第六阶段(简化): 枚举字符串找评分关键词 + xrefs"""
import idaapi, idautils, idc

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_score_130f.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== 第六阶段: 评分字符串定位 (全库字符串枚举) ===")
w("")

keys = ["SSS", "EXCELLENT", "GREAT", "RATING", "PERFECT", "BREAK", "GUARD",
        "CRIT", "BACK", "AIR", "FINAL", "COMBO", "DODGE", "EVADE", "ARMOR"]
found = {}
for ea in idautils.Strings():
    s = str(ea)
    for k in keys:
        if k in s.upper() and len(s) < 60:
            found.setdefault(k, []).append((ea.ea, s.strip()))
            break

for k in keys:
    hits = found.get(k, [])
    w(f"'{k}': {len(hits)}")
    for ea, s in hits[:8]:
        w(f"   0x{ea:08X}: {s!r}")
w("")

# 字符串引用者
w("-- 评分关键词字符串的引用者 --")
shown = 0
for k in keys:
    for ea, s in found.get(k, [])[:3]:
        xrefs = list(idautils.XrefsTo(ea))
        if xrefs:
            w(f"'{s}' @0x{ea:X}:")
            for xr in xrefs[:6]:
                fn = idc.get_func_name(xr.frm)
                w(f"   0x{xr.frm:08X} func={fn}")
            shown += 1
        if shown >= 25:
            break
    if shown >= 25:
        break

log.close()
print("DONE ->", OUT)
