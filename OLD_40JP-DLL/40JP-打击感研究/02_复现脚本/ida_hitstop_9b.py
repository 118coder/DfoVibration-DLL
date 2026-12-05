# -*- coding: utf-8 -*-
"""Round 9b: 攻方表现载荷 sub_4E4710 / 受方轻量 sub_4E48D0 / plain setter sub_4A1030 /
观察者注册 sub_4D46C0 / 预表现 sub_4D6CA0 / get-obs sub_4A0F70"""
import ida_auto, ida_funcs, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

def dec(ea, tag):
    P("")
    P("### DECOMPILE %08X (%s)" % (ea, tag))
    P("=" * 60)
    try:
        cf = ida_hexrays.decompile(ea)
        P(str(cf))
    except Exception as e:
        P("  decompile failed: %r" % e)

dec(0x4E4710, "攻方表现载荷（攻vt+500 尾调用，攻方卡肉判定）")
dec(0x4E48D0, "受方轻量表现（受vt+516 尾调用）")
dec(0x4A1030, "vt+848 plain master-state setter")
dec(0x4D46C0, "观察者数组写者（注册点）")
dec(0x4D6CA0, "50% 预表现（hit/attack 回调共用首调用）")
dec(0x4A0F70, "vt+792 get-observer")

# sub_4D46C0 的调用者（谁注册观察者）
P("")
P("### sub_4D46C0 callers:")
import idautils
try:
    for x in idautils.XrefsTo(0x4D46C0):
        P("  from %08X" % x.frm)
except Exception as e:
    P("  xref fail %r" % e)

idc.qexit(0)
