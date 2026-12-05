# -*- coding: utf-8 -*-
"""Round 32: 粒子系统
A. 粒子字符串簇: particle/Particle/PARTICLE/dust/Dust/emitter/scatter/frag
B. 粒子文件扩展名: .ptc/.prt/.emitter 等资源路径特征
C. 第 8 轮 .ani 解析器词汇表复核（粒子相关标签）
D. 特效对象构造器 sub_44B6C0(284B)/sub_42FCB0(228B) 定性
"""
import ida_auto, ida_funcs, ida_bytes, idautils, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

P("### A. 粒子字符串簇")
for kw in (b"article", b"ARTICLE", b"Dust", b"dust", b"scatter", b"Scatter", b"emitter", b"Emitter", b"frag"):
    ea = 0x6C1000
    n = 0
    while ea < 0x8F0000 and n < 14:
        found = ida_bytes.find_bytes(kw, ea, flags=0)
        if found == idc.BADADDR or found >= 0x8F0000:
            break
        s = idc.get_strlit_contents(found, -1, 0)
        if s:
            P("  %08X: %s" % (found, s[:64]))
            n += 1
        ea = found + 1

P("")
P("### B. 粒子文件扩展名扫描")
for kw in (b".ptc", b".prt", b".pcf", b".pat", b"Particle/", b"particle/"):
    ea = 0x6C1000
    n = 0
    while ea < 0x8F0000 and n < 14:
        found = ida_bytes.find_bytes(kw, ea, flags=0)
        if found == idc.BADADDR or found >= 0x8F0000:
            break
        s = idc.get_strlit_contents(found, -1, 0)
        if s:
            P("  %08X: %s" % (found, s[:64]))
            n += 1
        ea = found + 1

def dec(ea, tag, maxlen=5000):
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

dec(0x44B6C0, "D1. sub_44B6C0 284B 特效对象构造器")
dec(0x42FCB0, "D2. sub_42FCB0 228B 特效对象构造器")

ida_auto.auto_wait()
idc.qexit(0)
