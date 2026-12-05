# -*- coding: utf-8 -*-
"""Round 17: 收尾两块拼图
A. sub_41A5E0 / sub_433F60（stat 读取器）反编译 —— P14 stat 词汇表
B. tick[1]/tick[2]（0x79D104/79D108）读者 —— 震动积分的消费端（渲染/镜头更新）
C. dword_79D0F0..0x79D13C 小数累积器区确认（sub_4052D0 反汇编 20 行）
"""
import ida_auto, ida_funcs, ida_bytes, idautils, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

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

dec(0x41A5E0, "stats 偏移读取器", maxlen=3000)
dec(0x433F60, "stat getter（P14 用的 3/4/5/6/7/8/9/10）", maxlen=5000)

P("")
P("### B. tick[1]/tick[2]（震动积分通道）读者")
for ea, tag in ((0x79D104, "tick[1]"), (0x79D108, "tick[2]")):
    P("  --- %s @ %08X ---" % (tag, ea))
    for x in idautils.XrefsTo(ea):
        f2 = ida_funcs.get_func(x.frm)
        ln = idc.generate_disasm_line(x.frm, 0) or ''
        P("    %08X in %s  %s" % (x.frm, ('%08X' % f2.start_ea) if f2 else '?', ln.strip()[:70]))

P("")
P("### C. sub_4052D0 反汇编（小数累积器地址确认）")
cur = 0x4052D0
for _ in range(28):
    P("  %08X  %s" % (cur, idc.generate_disasm_line(cur, 0) or ''))
    cur = idc.next_head(cur, 0x4052D0 + 0x100)

ida_auto.auto_wait()
idc.qexit(0)
