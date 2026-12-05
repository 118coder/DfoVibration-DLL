# -*- coding: utf-8 -*-
"""Round 26l: this+0xA4 浮点攻速域写者全景（结构写全扫）+ sub_5F74E0 定性"""
import ida_auto, ida_funcs, idc
import ida_hexrays
ida_auto.auto_wait()
def P(s): print(s)
TEXT_LO, TEXT_HI = 0x401000, 0x6C1000

# 全扫：mov [reg+0A4h], reg —— 上下 5 指令内含 fld/fmul/fdiv 的（浮点上下文）
P("### A. mov [reg+0A4h] 写点（含上下文浮点指令）")
cur = TEXT_LO
n = 0
while cur < TEXT_HI and n < 40:
    ln = (idc.generate_disasm_line(cur, 0) or '').strip()
    if ln.startswith('mov') and '+0A4h]' in ln.split(',')[0] and ',' in ln:
        # 看前 6 条有无 fld/fmul/fdiv/fild
        c2 = cur; ctx = []
        for _ in range(6):
            c2 = idc.prev_head(c2, TEXT_LO)
            if c2 == idc.BADADDR: break
            l2 = (idc.generate_disasm_line(c2, 0) or '').strip()
            if l2.split()[0] if l2 else '' in ('fld','fmul','fdiv','fild','fldz'): ctx.append(l2)
        if ctx:
            f = ida_funcs.get_func(cur)
            P("  %08X in %s  %s   | fp-ctx: %s" % (cur, ('%08X' % f.start_ea) if f else '?', ln[:55], '; '.join(ctx[:2])[:60]))
            n += 1
    cur = idc.next_head(cur, TEXT_HI)
    if cur == idc.BADADDR: break
P("  共 %d" % n)

def dec(ea, tag, maxlen=7000):
    P(""); P("### DECOMPILE %08X (%s)" % (ea, tag)); P("="*60)
    try: P(str(ida_hexrays.decompile(ea))[:maxlen])
    except Exception as e: P("  failed: %r" % e)
dec(0x5F74E0, "B. sub_5F74E0（唯一 fstp +0A4 浮点写者）")
ida_auto.auto_wait()
idc.qexit(0)
