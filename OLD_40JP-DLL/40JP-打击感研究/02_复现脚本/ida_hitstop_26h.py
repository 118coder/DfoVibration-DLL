# -*- coding: utf-8 -*-
"""Round 26h: 帧事件分发器的时间侧调用者 —— 谁每帧调 sub_4C23A0/sub_4C2530？
+ 攻速→速率：sub_493400 用 *(float*)(anim+164)，找写它的 anim 类方法（0x493BD0 里见 1120403456=100.0f）
  → 扫 anim 区（0x490000-0x499000）写 disp A4h 的 mov 指令
"""
import ida_auto, ida_funcs, idautils, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

# A. sub_4C23A0 / sub_4C2530 调用者
for target, tag in [(0x4C23A0, "帧事件分发A（武器音效）"), (0x4C2530, "帧事件分发B（武器表现）")]:
    P("")
    P("### %s %08X 调用者" % (tag, target))
    for x in idautils.XrefsTo(target):
        if 0x401000 <= x.frm < 0x6C1000:
            f = ida_funcs.get_func(x.frm)
            P("  %08X in %s" % (x.frm, ('%08X' % f.start_ea) if f else '?'))

# B. anim 区写 [reg+A4h]（速率 float）
P("")
P("### B. anim 区（0x490000-0x499000）写 disp A4h")
cur = 0x490000
while cur < 0x499000:
    ln = idc.generate_disasm_line(cur, 0) or ''
    s = ln.strip()
    if s.startswith('mov') and 'A4h]' in s.split(',')[0] if ',' in s else False:
        pass
    cur = idc.next_head(cur, 0x499000)
    if cur == idc.BADADDR:
        break
# 用更稳的匹配
cur = 0x490000
while cur < 0x499000:
    ln = idc.generate_disasm_line(cur, 0) or ''
    s = ln.strip()
    if s.startswith('mov') and 'A4h]' in s and ',' in s:
        left = s.split(',')[0]
        if '[' in left and 'A4h]' in left:
            f = ida_funcs.get_func(cur)
            P("  %08X in %s  %s" % (cur, ('%08X' % f.start_ea) if f else '?', s[:75]))
    cur = idc.next_head(cur, 0x499000)
    if cur == idc.BADADDR:
        break

ida_auto.auto_wait()
idc.qexit(0)
