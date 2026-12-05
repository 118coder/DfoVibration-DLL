# -*- coding: utf-8 -*-
"""Round 33b: 固定管线效果系统（[GRAPHIC EFFECT] 的渲染实现）
A. Direct3DCreate8 调用者 → 设备初始化链
B. D3D 渲染状态常量扫描：push 0x1B（ALPHABLENDENABLE）/19/20（SRC/DESTBLEND）
   → 混合模式设置点 = DODGE 等效果的实现处
C. 设备对象全局：渲染循环所在地
"""
import ida_auto, ida_funcs, idautils, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

TEXT_LO, TEXT_HI = 0x401000, 0x6C1000

def dec(ea, tag, maxlen=6000):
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

P("### A. Direct3DCreate8 @ 0x6C1468 调用者")
for x in idautils.XrefsTo(0x6C1468):
    if TEXT_LO <= x.frm < TEXT_HI:
        f = ida_funcs.get_func(x.frm)
        P("  %08X in %s" % (x.frm, ('%08X' % f.start_ea) if f else '?'))

P("")
P("### B. push 0x1B（D3DRS_ALPHABLENDENABLE=27）站点")
cur = TEXT_LO
n = 0
while cur < TEXT_HI and n < 20:
    ln = (idc.generate_disasm_line(cur, 0) or '').strip()
    if ln.startswith('push') and ('1Bh' in ln):
        f = ida_funcs.get_func(cur)
        P("  %08X in %s  %s" % (cur, ('%08X' % f.start_ea) if f else '?', ln[:50]))
        n += 1
    cur = idc.next_head(cur, TEXT_HI)
    if cur == idc.BADADDR:
        break

ida_auto.auto_wait()
idc.qexit(0)
