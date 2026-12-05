# -*- coding: utf-8 -*-
"""Round 32e: 粒子物理更新器定位
A. 扫 0x4FF000-0x515000 同函数读 disp 44h（重力+68）与浮点运算（fadd/fmul）的函数
B. [move type] 枚举补全（sin/slide/ping pong 对应值）
C. [creation frequency] 字段定位（发射器调度）
"""
import ida_auto, ida_funcs, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

P("### A. 粒子区读 disp 44h 的站点（0x4FF000-0x515000）")
cur = 0x4FF000
hits = {}
while cur < 0x515000:
    ln = (idc.generate_disasm_line(cur, 0) or '').strip()
    if '+44h]' in ln and ln.split()[0] in ('mov', 'fld', 'fild', 'cmp', 'push'):
        f = ida_funcs.get_func(cur)
        if f:
            hits.setdefault(f.start_ea, []).append((cur, ln[:60]))
    cur = idc.next_head(cur, 0x515000)
    if cur == idc.BADADDR:
        break
for fn, sites in hits.items():
    # 过滤：函数里还要有浮点指令才有可能是积分器
    P("  函数 %08X (%d 处):" % (fn, len(sites)))
    for ea, ln in sites[:4]:
        P("    %08X  %s" % (ea, ln))

P("")
P("### B. move type 枚举补全（32d 日志摘取）")
ida_auto.auto_wait()
idc.qexit(0)
