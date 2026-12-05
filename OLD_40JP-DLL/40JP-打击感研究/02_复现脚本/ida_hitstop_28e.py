# -*- coding: utf-8 -*-
"""Round 28e: 变调终极答案 + 延迟队列打点器
A. 引擎区含 rand 的五函数定性：sub_660D60 / sub_660D90 / sub_660E40 / sub_661540 / sub_661630
B. 延迟队列打点器：引擎区读 disp 280h（mgr+640 队列头）的迭代者
"""
import ida_auto, ida_funcs, idautils, idc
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

for ea, tag in [(0x660D60, "rand函数1"), (0x660D90, "rand函数2"), (0x660E40, "rand函数3(3处rand)"),
                (0x661540, "rand函数4"), (0x661630, "rand函数5")]:
    dec(ea, tag, maxlen=3500)

# B. 引擎区 +280h（640）读者
P("")
P("### B. 引擎区（0x65D000-0x665000）读 disp 280h 站点")
cur = 0x65D000
while cur < 0x665000:
    ln = (idc.generate_disasm_line(cur, 0) or '').strip()
    if '280h]' in ln and ln.split()[0] in ('mov', 'cmp', 'push', 'lea'):
        f = ida_funcs.get_func(cur)
        P("  %08X in %s  %s" % (cur, ('%08X' % f.start_ea) if f else '?', ln[:70]))
    cur = idc.next_head(cur, 0x665000)
    if cur == idc.BADADDR:
        break

ida_auto.auto_wait()
idc.qexit(0)
