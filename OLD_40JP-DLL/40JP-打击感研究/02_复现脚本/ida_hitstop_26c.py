# -*- coding: utf-8 -*-
"""Round 26c: 速率设定器 vt+888 实体定位（扫 call [reg+370h] 调用点）
+ sub_4A0650（vt+980 落点）+ sub_42A5F0 的槽位语义
"""
import ida_auto, ida_funcs, ida_bytes, idautils, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

TEXT_LO, TEXT_HI = 0x401000, 0x6C1000

def dec(ea, tag, maxlen=6000):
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

P("### A. call [reg+370h]（vt+888）调用点扫描")
cur = TEXT_LO
while cur < TEXT_HI:
    ln = idc.generate_disasm_line(cur, 0) or ''
    s = ln.strip()
    if s.startswith('call') and '370h]' in s:
        f = ida_funcs.get_func(cur)
        P("  %08X in %s  %s" % (cur, ('%08X' % f.start_ea) if f else '?', s[:70]))
    cur = idc.next_head(cur, TEXT_HI)
    if cur == idc.BADADDR:
        break

dec(0x4A0650, "B. vt+980 落点 sub_4A0650")

ida_auto.auto_wait()
idc.qexit(0)
