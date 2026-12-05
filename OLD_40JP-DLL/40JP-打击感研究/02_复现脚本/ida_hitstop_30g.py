# -*- coding: utf-8 -*-
"""Round 30g: 指令序列容器 + 匹配器
A. sub_435850（技能+200 指令序列容器构造）
B. sub_431230（键名→键码字典）
C. 技能+232 触发模式读者 → 指令匹配器主体
D. 序列超时（150/300/1000）的使用点
"""
import ida_auto, ida_funcs, idautils, idc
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

dec(0x435850, "A. sub_435850 指令序列容器构造")
dec(0x431230, "B. sub_431230 键名→键码")

# C. 技能+232（触发模式）读者：扫 disp E8h 读点在战斗/技能区
P("")
P("### C. 读 disp E8h（+232 触发模式）站点")
cur = 0x401000
n = 0
while cur < 0x6C1000 and n < 20:
    ln = (idc.generate_disasm_line(cur, 0) or '').strip()
    if '+0E8h]' in ln and ln.split()[0] in ('mov', 'cmp'):
        f = ida_funcs.get_func(cur)
        P("  %08X in %s  %s" % (cur, ('%08X' % f.start_ea) if f else '?', ln[:66]))
        n += 1
    cur = idc.next_head(cur, 0x6C1000)
    if cur == idc.BADADDR:
        break

ida_auto.auto_wait()
idc.qexit(0)
