# -*- coding: utf-8 -*-
"""第三阶段: 解引用函数 sub_1E7F410 + town_hud 上下文 + 0x110 偏移语义"""
import idaapi, idautils, idc, ida_hexrays

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_score_130c.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")
    print(s)

BASE = 0x04189A88

w("=== 第三阶段 ===")
w("")

# 1. sub_1E7F410 反编译 (解引用函数)
w("-- sub_1E7F410 反编译 --")
try:
    cf = ida_hexrays.decompile(0x1E7F410)
    txt = str(cf)
    for l in txt.splitlines()[:60]:
        w(l)
except Exception as e:
    w(f"ERR {e}")
w("")

# 2. 谁写 dword_4189A88 (赋值/初始化)
w("-- dword_4189A88 的写引用 --")
for xr in idautils.XrefsTo(BASE):
    prev = idc.prev_head(xr.frm)
    dis = idc.GetDisasm(xr.frm)
    if "mov" in dis.lower() and "4189A88" in dis and "[" not in dis.replace("dword_4189A88",""):
        fn = idc.get_func_name(xr.frm)
        w(f"  0x{xr.frm:08X}: {dis}  func={fn}")
w("")

# 3. town_hud_refresh_channel_and_widgets 中如何用 0x110 (评分相关猜测)
w("-- town_hud 函数 +0x110 访问 --")
fn = idaapi.get_func(0x9C1DD0)
if fn:
    for seg in idautils.FuncItems(fn.start_ea):
        d = idc.GetDisasm(seg)
        if "110h" in d or "+0x110" in d or "0x110" in d:
            w(f"  0x{seg:08X}: {d}")

w("")
# 4. 已知评分相关: 之前文档 VEV_RATING (SSS/EXCELLENT/CRITICAL...) 来自 TextOutW
#    评分基址 +0x110 可能存评分数值/等级。搜该函数里对 dword_4189A88 解引用后 +110 的用法
w("-- sub_1E7F410 的调用者中带 110h 偏移的 --")
visited = set()
for xref in idautils.XrefsTo(0x1E7F410):
    fn = idaapi.get_func(xref.frm)
    if not fn or fn.start_ea in visited:
        continue
    visited.add(fn.start_ea)
    hits = []
    for seg in idautils.FuncItems(fn.start_ea):
        d = idc.GetDisasm(seg)
        if "110h" in d:
            hits.append(f"0x{seg:08X}: {d}")
    if hits and len(hits) < 20:
        w(f"-- {idc.get_func_name(fn.start_ea)} @0x{fn.start_ea:X} --")
        for h in hits[:6]:
            w(f"   {h}")
    elif hits:
        w(f"-- {idc.get_func_name(fn.start_ea)} @0x{fn.start_ea:X}: {len(hits)} hits (略)")

log.close()
print("DONE ->", OUT)
