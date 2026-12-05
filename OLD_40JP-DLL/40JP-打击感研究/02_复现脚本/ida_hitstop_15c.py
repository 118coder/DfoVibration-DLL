# -*- coding: utf-8 -*-
"""Round 15c: 反应状态机消费者（0x4C 区）+ 段位/连击 getter
A. sub_4A0E50/4A0E60（反应状态 get/set 对）
B. sub_4C2C70 / sub_4C3400 / sub_4C5250（反应状态读者，疑似逐帧 tick）
C. 写者: sub_42B7E0 / sub_42F250 / sub_450340 / sub_4504F0
D. vt+632（连击数）/vt+636（宿主比对）槽位 + 反编译
E. vt+704（攻方硬直强度贡献）槽位 + 反编译
"""
import ida_auto, ida_funcs, ida_bytes, idautils, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

VT = 0x6CC7CC

def dec(ea, tag, maxlen=None):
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

def slot(off, tag):
    v = ida_bytes.get_dword(VT + off)
    P("  +%d %-10s = %08X" % (off, tag, v))
    return v

P("### A/B/C. 反应状态访问对 + 消费者")
for ea, tag in ((0x4A0E50, "反应状态 getter"), (0x4A0E60, "反应状态复位-1"),
                (0x4C2C70, "读者1"), (0x4C3400, "读者2"), (0x4C5250, "读者3")):
    dec(ea, tag, maxlen=10000)

P("")
P("### D/E. 槽位")
for off, tag in ((632, "连击数"), (636, "宿主比对"), (704, "攻方硬直强度"),
                 (624, "?"), (640, "受击动画切换"), (212, "播报/音效")):
    slot(off, tag)

t632 = ida_bytes.get_dword(VT + 632)
t636 = ida_bytes.get_dword(VT + 636)
t704 = ida_bytes.get_dword(VT + 704)
for ea, tag in ((t632, "vt+632 连击数"), (t636, "vt+636"), (t704, "vt+704 硬直强度")):
    if 0x401000 <= ea < 0x6C1000:
        dec(ea, tag, maxlen=5000)

ida_auto.auto_wait()
idc.qexit(0)
