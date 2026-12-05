# -*- coding: utf-8 -*-
"""第十阶段: 移动速度/攻速字段定位"""
import idaapi, idautils, idc, ida_hexrays

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_speed.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")
    print(s)

w("=== 移动速度/攻速字段定位 ===")
w("")

# 1. 搜索 speed 相关命名
w("-- speed/move/attack 相关命名全局 --")
for ea in range(0x401000, 0x5294000, 4):
    nm = idc.get_name(ea)
    if nm:
        ln = nm.lower()
        if ('speed' in ln or 'move' in ln or 'velocity' in ln) and len(nm) < 48:
            w(f"  0x{ea:08X}: {nm}")

w("")
# 2. 搜索速度相关字符串
w("-- 速度字符串 --")
for s in idautils.Strings():
    txt = str(s)
    if len(txt) < 40:
        lt = txt.lower()
        if 'speed' in lt or 'move_speed' in lt or 'attack_speed' in lt or 'atk_speed' in lt or 'move_speed' in lt:
            w(f"  0x{s.ea:08X}: {txt!r}")

w("")
# 3. sub_1F6C7E0 (移动/位移计算) 反编译
w("-- sub_1F6C7E0 反编译 (移动/位移) --")
try:
    cf = ida_hexrays.decompile(0x1F6C7E0)
    w(str(cf))
except Exception as e:
    w(f"ERR {e}")

w("")
# 4. n2500 引用者中读取 +110/+111 (byte) 的函数 (之前文档: this+110/111 位移)
w("-- n2500 引用者访问 +110h/+111h 的 --")
visited = set()
for xr in idautils.XrefsTo(0x04294CE8):
    fn = idaapi.get_func(xr.frm)
    if not fn or fn.start_ea in visited:
        continue
    visited.add(fn.start_ea)
    hits = []
    for seg in idautils.FuncItems(fn.start_ea):
        d = idc.GetDisasm(seg)
        if '110h' in d or '111h' in d:
            hits.append(f"0x{seg:08X}: {d}")
    if hits:
        w(f"-- {idc.get_func_name(fn.start_ea)} @0x{fn.start_ea:X} --")
        for h in hits[:6]:
            w(f"   {h}")

log.close()
print("DONE ->", OUT)
