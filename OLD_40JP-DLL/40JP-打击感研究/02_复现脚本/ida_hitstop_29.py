# -*- coding: utf-8 -*-
"""Round 29: 特效层（命中火花/血溅/生命周期）
A. vt+640 实现（命中火花触发器——表现壳播音前调用）
B. 火花名字选择：BLADE/BLUNT/MAGIC × Large/Small 字符串簇全扫 + 引用
C. 暴击火花 ×1.5（sub_4920E0 的调用者语境复核）
D. 血溅系统字符串（Blood/blood/bleed）扫描与解析
E. 特效对象生命周期：特效容器 add/remove（vt+212 之外的演播层）
"""
import ida_auto, ida_funcs, ida_bytes, idautils, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

VT = 0x6CC7CC

def dec(ea, tag, maxlen=7000):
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

t640 = ida_bytes.get_dword(VT + 640)
P("### A. vt+640 = %08X" % t640)
dec(t640, "A. vt+640 命中火花触发器", maxlen=8000)

# B. 火花字符串簇
P("")
P("### B. 火花字符串簇（Spark/BLADE/BLUNT/MAGIC）")
for kw in (b"Spark", b"SPARK"):
    ea = 0x6C1000
    n = 0
    while ea < 0x8F0000 and n < 40:
        found = ida_bytes.find_bytes(kw, ea, flags=0)
        if found == idc.BADADDR or found >= 0x8F0000:
            break
        s = idc.get_strlit_contents(found, -1, 0)
        if s:
            P("  %08X: %s" % (found, s[:56]))
            n += 1
        ea = found + 1

# D. 血溅
P("")
P("### D. 血字符串簇")
for kw in (b"blood", b"Blood", b"BLOOD", b"bleed"):
    ea = 0x6C1000
    n = 0
    while ea < 0x8F0000 and n < 10:
        found = ida_bytes.find_bytes(kw, ea, flags=0)
        if found == idc.BADADDR or found >= 0x8F0000:
            break
        s = idc.get_strlit_contents(found, -1, 0)
        if s:
            P("  %08X: %s" % (found, s[:56]))
            n += 1
        ea = found + 1

ida_auto.auto_wait()
idc.qexit(0)
