# -*- coding: utf-8 -*-
"""Round 26i: 攻速→动画速率最后两环
- sub_493D00（anim+164 速率写者主体）
- sub_498B70（第二写者）
- 两者的调用者（谁传入攻速千分值）
"""
import ida_auto, ida_funcs, idautils, idc
import ida_hexrays
ida_auto.auto_wait()
def P(s): print(s)
def dec(ea, tag, maxlen=5000):
    P(""); P("### DECOMPILE %08X (%s)" % (ea, tag)); P("="*60)
    try:
        P(str(ida_hexrays.decompile(ea))[:maxlen])
    except Exception as e:
        P("  failed: %r" % e)
dec(0x493D00, "速率写者1 sub_493D00")
dec(0x498B70, "速率写者2 sub_498B70")
for t in (0x493D00, 0x498B70):
    P(""); P("### %08X 调用者" % t)
    for x in idautils.XrefsTo(t):
        if 0x401000 <= x.frm < 0x6C1000:
            f = ida_funcs.get_func(x.frm)
            P("  %08X in %s" % (x.frm, ('%08X' % f.start_ea) if f else '?'))
ida_auto.auto_wait()
idc.qexit(0)
