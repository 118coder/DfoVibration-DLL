# -*- coding: utf-8 -*-
"""Round 26m: this+0xA4 写点 0x45D953 上下文全景 —— sub_45D890 定性（疑似攻速聚合器）
+ 全虚表扫描：哪些虚表 +0xA4 槽（25 槽 = +100）——不对，+0xA4 是域不是虚槽。
改：反编译 sub_45D890 + 看它读写 this 的哪些域（+0xA4 写、+0x164 读）
"""
import ida_auto, ida_hexrays, idautils, ida_funcs, idc
ida_auto.auto_wait()
def P(s): print(s)
def dec(ea, tag, maxlen=9000):
    P(""); P("### DECOMPILE %08X (%s)" % (ea, tag)); P("="*60)
    try: P(str(ida_hexrays.decompile(ea))[:maxlen])
    except Exception as e: P("  failed: %r" % e)
dec(0x45D890, "sub_45D890 攻速聚合器候选")
P("")
P("### 调用者")
for x in idautils.XrefsTo(0x45D890):
    if 0x401000 <= x.frm < 0x6C1000:
        f = ida_funcs.get_func(x.frm)
        P("  %08X in %s" % (x.frm, ('%08X' % f.start_ea) if f else '?'))
ida_auto.auto_wait()
idc.qexit(0)
