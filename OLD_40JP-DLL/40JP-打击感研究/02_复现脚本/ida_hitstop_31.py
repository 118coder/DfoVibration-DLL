# -*- coding: utf-8 -*-
"""Round 31: 无敌帧/死亡系统
A. 无敌/不可命中字符串簇: invincib/UNBEATABLE/avoid/miss/dodge
B. 死亡字符串簇: die/Dead/Death/DEAD/die.ani
C. 死亡处理：HP 跨 0 的分支（VEV_TARGET_DIE 事件的产生者）
D. 起身无敌：受击恢复 tick（case 7）里的无敌窗口
"""
import ida_auto, ida_funcs, ida_bytes, idautils, idc
import ida_hexrays
ida_auto.auto_wait()
def P(s): print(s)

P("### A. 无敌/闪避字符串簇")
for kw in (b"invincib", b"UNBEATABLE", b"unbeatable", b"avoid", b"miss]", b"dodge"):
    ea = 0x6C1000
    n = 0
    while ea < 0x8F0000 and n < 10:
        found = ida_bytes.find_bytes(kw, ea, flags=0)
        if found == idc.BADADDR or found >= 0x8F0000:
            break
        s = idc.get_strlit_contents(found, -1, 0)
        if s:
            P("  %08X: %s" % (found, s[:60]))
            n += 1
        ea = found + 1

P("")
P("### B. 死亡字符串簇")
for kw in (b"die.ani", b"Die.ani", b"DIE.ani", b"Dead", b"[die]", b"death"):
    ea = 0x6C1000
    n = 0
    while ea < 0x8F0000 and n < 10:
        found = ida_bytes.find_bytes(kw, ea, flags=0)
        if found == idc.BADADDR or found >= 0x8F0000:
            break
        s = idc.get_strlit_contents(found, -1, 0)
        if s:
            P("  %08X: %s" % (found, s[:60]))
            n += 1
        ea = found + 1

ida_auto.auto_wait()
idc.qexit(0)
