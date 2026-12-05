# -*- coding: utf-8 -*-
"""Round 27d: [hit recovery] 读点第二轮 + 飘字层0 +40/+44
A. 战斗区（0x4A0000-0x510000）所有读 disp 18Ch/190h 的指令上下文（每处前 6 后 4 指令）
B. 飘字 sub_4D7960 中 +40/+44 的使用点（层0 升起参数语义）——先定位 sub_4D7960 内对生成对象
   的 +40/+44 写入，再找这些域的帧更新器
"""
import ida_auto, ida_funcs, idautils, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

# A. 战斗区 18Ch/190h 读点
P("### A. 战斗区读 +18Ch/+190h 上下文")
cur = 0x4A0000
while cur < 0x510000:
    ln = (idc.generate_disasm_line(cur, 0) or '').strip()
    if ('+18Ch]' in ln or '+190h]' in ln) and ln.split()[0] in ('mov', 'cmp', 'fld', 'fild', 'push', 'add'):
        f = ida_funcs.get_func(cur)
        P("")
        P("--- %08X in %s ---" % (cur, ('%08X' % f.start_ea) if f else '?'))
        c2 = cur
        for _ in range(5):
            c2 = idc.prev_head(c2, 0x4A0000)
            if c2 == idc.BADADDR:
                break
        while c2 <= cur:
            P("    %08X  %s" % (c2, (idc.generate_disasm_line(c2, 0) or '').strip()[:72]))
            c2 = idc.next_head(c2, cur + 1)
            if c2 == idc.BADADDR:
                break
    cur = idc.next_head(cur, 0x510000)
    if cur == idc.BADADDR:
        break

ida_auto.auto_wait()
idc.qexit(0)
