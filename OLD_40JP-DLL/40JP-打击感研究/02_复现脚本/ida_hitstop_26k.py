# -*- coding: utf-8 -*-
"""Round 26k: 对象+0xA4 攻速域的写者（全文本扫 mov [reg+A4h], 且值来自计算）+ 读者语义封口
上轮误读：sub_432640 里 +A4 写的是*(this+0xA4)对象域非浮点。此轮：
A. 扫写 [reg+0A4h] 的浮点写法（fld/fstp 或 mov 后跟 fld）
B. sub_45EC70（命中枚举器）头部反编译 —— 看 victim 端速率怎么处理
"""
import ida_auto, ida_funcs, idc
import ida_hexrays
ida_auto.auto_wait()
def P(s): print(s)
TEXT_LO, TEXT_HI = 0x401000, 0x6C1000

P("### A. 全文本 fld/fstp 到 [reg+0A4h]（浮点写攻速域）")
cur = TEXT_LO
n = 0
while cur < TEXT_HI and n < 30:
    ln = (idc.generate_disasm_line(cur, 0) or '').strip()
    if ln.startswith('fstp') and '+0A4h]' in ln.split(',')[0]:
        f = ida_funcs.get_func(cur)
        P("  %08X in %s  %s" % (cur, ('%08X' % f.start_ea) if f else '?', ln[:75]))
        n += 1
    cur = idc.next_head(cur, TEXT_HI)
    if cur == idc.BADADDR: break
P("  共 %d" % n)

def dec(ea, tag, maxlen=6000):
    P(""); P("### DECOMPILE %08X (%s)" % (ea, tag)); P("="*60)
    try: P(str(ida_hexrays.decompile(ea))[:maxlen])
    except Exception as e: P("  failed: %r" % e)

# sub_4C5250 tick 里 esi+78 是什么：反编译 sub_4C46B0（返回动画对象的查询）
dec(0x4C46B0, "B. sub_4C46B0（tick 内动画查询）")
ida_auto.auto_wait()
idc.qexit(0)
