# -*- coding: utf-8 -*-
"""Round 32b: ARTICLE（粒子）工厂与 .ptl 解析器
A. "ARTICLE CREATE FAIL"@0x703BC9 与 "ARTICLE CREATER CREATE FAIL"@0x6CAEDD 引用者
B. 引用者反编译 → 粒子创建函数
C. .ptl 解析器定位：搜 "[life]"/"[gravity]"/"[velocity]" 类粒子标签
"""
import ida_auto, ida_funcs, idautils, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

def dec(ea, tag, maxlen=7000):
    P("")
    P("### DECOMPILE %08X (%s)" % (ea, tag))
    P("=" * 60)
    try:
        cf = ida_hexrays.decompile(ea)
        s = str(cf)
        if maxlen and len(s) > maxlen:
            s = s[:maxlen] + "\n... [截断 %d 字符]" % (len(s) - maxlen)
        P(s)
    except Exception as e:
        P("  decompile failed: %r" % e)

import ida_bytes
P("### A. ARTICLE FAIL 串引用者")
for s_ea in (0x703BC9, 0x6CAEDD):
    # 串头回溯
    start = s_ea
    while start > 0x6C1000:
        if ida_bytes.get_byte(start - 1) == 0:
            break
        start -= 1
    P("  串头 %08X: %r" % (start, idc.get_strlit_contents(start, -1, 0)))
    for x in idautils.XrefsTo(start):
        f = ida_funcs.get_func(x.frm)
        P("    xref %08X in %s" % (x.frm, ('%08X' % f.start_ea) if f else '?'))

P("")
P("### C. 粒子标签簇扫描")
for kw in (b"[life]", b"[gravity]", b"[velocity]", b"[speed]", b"[scatter]", b"[count]", b"[article]", b"[particle]", b"[wind]", b"[fade]"):
    ea = 0x6C1000
    n = 0
    while ea < 0x8F0000 and n < 6:
        found = ida_bytes.find_bytes(kw, ea, flags=0)
        if found == idc.BADADDR or found >= 0x8F0000:
            break
        s = idc.get_strlit_contents(found, -1, 0)
        if s:
            P("  %08X: %s" % (found, s[:56]))
            n += 1
        ea = found + 1

ida_auto.auto_wait()
idc.qexit(0)
