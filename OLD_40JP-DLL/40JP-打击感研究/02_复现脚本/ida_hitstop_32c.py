# -*- coding: utf-8 -*-
"""Round 32c: 粒子工厂双函数 + [gravity] 解析器
A. sub_529D20 反编译（PARTICLE CREATE）
B. sub_4902F0 反编译（PARTICLE CREATER）
C. [gravity]@0x6FBF14 串头回溯 + xref → .ptl 解析器
"""
import ida_auto, ida_funcs, ida_bytes, idautils, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

def dec(ea, tag, maxlen=9000):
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

dec(0x529D20, "A. sub_529D20 粒子创建")
dec(0x4902F0, "B. sub_4902F0 粒子发射器创建")

P("")
P("### C. [gravity] 串头与 xref")
start = 0x6FBF14
while start > 0x6C1000:
    if ida_bytes.get_byte(start - 1) == 0:
        break
    start -= 1
P("  串头 %08X: %r" % (start, idc.get_strlit_contents(start, -1, 0)))
for x in idautils.XrefsTo(start):
    f = ida_funcs.get_func(x.frm)
    P("    xref %08X in %s" % (x.frm, ('%08X' % f.start_ea) if f else '?'))

ida_auto.auto_wait()
idc.qexit(0)
