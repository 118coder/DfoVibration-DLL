# -*- coding: utf-8 -*-
"""Round 30j: 声音队列打点器（P32 遗留闭案）+ 技能指令 vector 读者"""
import ida_auto, ida_funcs, idc
import ida_hexrays
ida_auto.auto_wait()
def P(s): print(s)

def dec(ea, tag, maxlen=6000):
    P("")
    P("### DECOMPILE %08X (%s)" % (ea, tag))
    P("=" * 60)
    try:
        P(str(ida_hexrays.decompile(ea))[:maxlen])
    except Exception as e:
        P("  failed: %r" % e)

dec(0x65FAF0, "A. sub_65FAF0 声音延迟队列打点器")

# B. 技能+200（指令 vector，元素 24B 含字符串）读者：扫 0x4A0000-0x530000
P("")
P("### B. 战斗区读 disp C8h 站点（前 20）")
cur = 0x4A0000
n = 0
while cur < 0x530000 and n < 20:
    ln = (idc.generate_disasm_line(cur, 0) or '').strip()
    if '+0C8h]' in ln and ln.split()[0] in ('mov', 'cmp', 'lea'):
        f = ida_funcs.get_func(cur)
        P("  %08X in %s  %s" % (cur, ('%08X' % f.start_ea) if f else '?', ln[:64]))
        n += 1
    cur = idc.next_head(cur, 0x530000)
    if cur == idc.BADADDR:
        break

ida_auto.auto_wait()
idc.qexit(0)
