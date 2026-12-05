# -*- coding: utf-8 -*-
"""第二阶段: 评分基址完整 xrefs + 0x110 偏移访问模式 + 调用者反编译"""
import idaapi, idautils, idc, ida_hexrays

OUT = r"G:\BaiduNetdiskDownload\IDA Pro 9.4 260714\work\ida_score_130b.txt"
log = open(OUT, "w", encoding="utf-8", errors="replace")

def w(s=""):
    log.write(str(s) + "\n")
    print(s)

BASE_SCORE = 0x04189A88

w("=== 评分基址 0x4189A88 完整分析 ===")

# 1. 完整 xrefs (不截断)
w("-- 全部直接引用 --")
xrefs = list(idautils.XrefsTo(BASE_SCORE))
w(f"count: {len(xrefs)}")
for xr in xrefs:
    fn = idaapi.get_func(xr.frm)
    fname = idc.get_func_name(xr.frm) if fn else "?"
    w(f"  0x{xr.frm:08X} type={xr.type} func={fname}")

# 2. 访问 0x110 偏移的代码 (搜索从 BASE_SCORE+0x110 的引用)
w("")
w("-- 偏移 +0x110 (0x4189B98) 的引用 --")
p110 = BASE_SCORE + 0x110
x2 = list(idautils.XrefsTo(p110))
w(f"count: {len(x2)}")
for xr in x2:
    fn = idaapi.get_func(xr.frm)
    fname = idc.get_func_name(xr.frm) if fn else "?"
    w(f"  0x{xr.frm:08X} type={xr.type} func={fname}")

# 3. 搜索包含 [reg+110h] 且引用了基址的函数
w("")
w("-- 引用基址的函数中访问 +0x110 的指令 --")
visited = set()
for xr in xrefs:
    fn = idaapi.get_func(xr.frm)
    if not fn:
        continue
    if fn.start_ea in visited:
        continue
    visited.add(fn.start_ea)
    fname = idc.get_func_name(fn.start_ea)
    hits = []
    for seg in idautils.FuncItems(fn.start_ea):
        disasm = idc.GetDisasm(seg)
        if "110h" in disasm or "+0x110" in disasm or "+110" in disasm:
            hits.append(f"0x{seg:08X}: {disasm}")
    if hits:
        w(f"-- func {fname} @ 0x{fn.start_ea:X} --")
        for h in hits[:8]:
            w(f"    {h}")

# 4. 反编译引用评分基址的关键函数 (前 8 个)
w("")
w("-- 关键调用者反编译 --")
count = 0
for xr in xrefs:
    fn = idaapi.get_func(xr.frm)
    if not fn:
        continue
    if fn.start_ea in visited2 if 'visited2' in dir() else False:
        pass
    fname = idc.get_func_name(fn.start_ea)
    if count >= 8:
        break
    # 选择有意义的函数 (排除极小/无名称)
    try:
        cf = ida_hexrays.decompile(fn.start_ea)
        txt = str(cf)
        if len(txt) > 200:
            count += 1
            w(f"===== {fname} @ 0x{fn.start_ea:X} =====")
            # 只打印含 4189A88 或 score 相关行 + 上下文
            lines = txt.splitlines()
            for i, l in enumerate(lines):
                if "4189A88" in l or "dword_4189A88" in l or "0x110" in l or "+0x110" in l:
                    for j in range(max(0, i-2), min(len(lines), i+4)):
                        w(f"    {lines[j]}")
                    w("    ---")
    except Exception as e:
        pass

log.close()
print("DONE ->", OUT)
