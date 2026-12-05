# -*- coding: utf-8 -*-
"""Round 26b: 速率链收口
A. sub_498EC0 (vt+976: 千分值→内部值换算)
B. sub_498EF0 (vt+980: 动画速率写者之一)
C. sub_42A5F0 (vt+984: 第二速率槽写者)
D. 0x495310 调用者全景（谁在改播放速率——技能/攻速）
"""
import ida_auto, ida_funcs, ida_bytes, idautils, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

def dec(ea, tag, maxlen=5000):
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

dec(0x498EC0, "A. vt+976 千分值换算")
dec(0x498EF0, "B. vt+980 动画速率写者")
dec(0x42A5F0, "C. vt+984 第二速率槽写者")

P("")
P("### D. sub_495310 调用者全景")
for x in idautils.XrefsTo(0x495310):
    if 0x401000 <= x.frm < 0x6C1000:
        f = ida_funcs.get_func(x.frm)
        P("  调用点 %08X in %s" % (x.frm, ('%08X' % f.start_ea) if f else '?'))

ida_auto.auto_wait()
idc.qexit(0)
