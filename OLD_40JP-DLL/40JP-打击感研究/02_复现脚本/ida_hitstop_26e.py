# -*- coding: utf-8 -*-
"""Round 26e: 攻速→动画速率链最后一环 —— 谁调 vt+888（即 [reg+370h] 或变体）
粗扫失败可能因调用形如 call dword ptr [eax+370h]（变长解码）或经中间层。
改扫：0x495310 的直接 call（E8 rel32）全文本模式 + 虚表基址 0x6CC7CC 的 mov esi/edi, offset 引用者
再者：搜 1164h（= 888 的 mov 形式 disp32）在调用指令附近的模式太散——
换策略：扫描所有 'call' 指令行含 '370h' 的变体（含 dword ptr [reg+370h]）在逐头循环中已做过（26c 零命中），
最后可能：调用通过子类虚表（0x6CD0EC 等），对象头放的是子类表——同样槽位 888，
但调用点形如 [eax+370h] 已扫过。故改扫 push 0x3E8（推 1000 千分速率）站点上下文。
"""
import ida_auto, ida_funcs, ida_bytes, idautils, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

TEXT_LO, TEXT_HI = 0x401000, 0x6C1000

# A. 汇编层面手写扫描：找 "call" 且操作数含 "370h" —— 用线性逐指令但匹配更宽松
P("### A. call *[+370h] 宽松扫描（含间接形式）")
cur = TEXT_LO
hits = 0
while cur < TEXT_HI and hits < 40:
    ln = idc.generate_disasm_line(cur, 0) or ''
    s = ln.strip()
    if s.startswith('call') and '370' in s:
        f = ida_funcs.get_func(cur)
        P("  %08X in %s  %s" % (cur, ('%08X' % f.start_ea) if f else '?', s[:80]))
        hits += 1
    cur = idc.next_head(cur, TEXT_HI)
    if cur == idc.BADADDR:
        break
P("  共 %d 处" % hits)

# B. 帧索引计算器：找读 anim+148 且在 anim 类函数区（0x491000-0x496000）的比较/写入函数
P("")
P("### B. anim 区（0x490000-0x496000）含 disp 94h 的指令")
cur = 0x490000
hits = 0
while cur < 0x496000 and hits < 40:
    ln = idc.generate_disasm_line(cur, 0) or ''
    if '94h' in ln:
        f = ida_funcs.get_func(cur)
        P("  %08X in %s  %s" % (cur, ('%08X' % f.start_ea) if f else '?', ln.strip()[:80]))
        hits += 1
    cur = idc.next_head(cur, 0x496000)
    if cur == idc.BADADDR:
        break
P("  共 %d 处" % hits)

ida_auto.auto_wait()
idc.qexit(0)
