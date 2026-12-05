# -*- coding: utf-8 -*-
"""IDA 探针 11：伤害数字 ctor 位测试指纹 + 屏幕震动效果链。"""
import ida_auto, ida_funcs, ida_bytes, ida_hexrays, idc, idautils
from collections import Counter

ida_auto.auto_wait()
OUT = []
def P(*a):
    s = " ".join(str(x) for x in a); OUT.append(s); print(s)

lo, hi = 0x401000, 0x6C1000
TXT = ida_bytes.get_bytes(lo, hi - lo) or b""

def scan(pat):
    out = []
    st = 0
    while True:
        k = TXT.find(pat, st)
        if k < 0:
            break
        st = k + 1
        out.append(lo + k)
    return out

def tally(pats, values):
    hits = Counter(); detail = {}
    for p, v in zip(pats, values):
        for k in scan(p):
            f = ida_funcs.get_func(k)
            if f:
                hits[f.start_ea] += 1
                detail.setdefault(f.start_ea, set()).add(v)
    return hits, detail

P("### A. test al,imm8 指纹（伤害数字 ctor 位选择）")
vals = (0x01, 0x02, 0x04, 0x08, 0x10, 0x20)
h, d = tally([bytes([0xA8, v]) for v in vals], vals)
for fs, n in h.most_common(18):
    P("   func %08X tests=%d bits=%s entry=%s" % (
        fs, n, sorted("%02X" % b for b in d[fs]),
        (ida_bytes.get_bytes(fs, 12) or b'').hex(' ')))

P("")
P("### A2. test r/m8,imm8 (F6 C? XX)")
pats = [bytes([0xF6, m, v]) for v in vals for m in range(0xC0, 0xC8)]
tvals = [v for v in vals for m in range(0xC0, 0xC8)]
h2, d2 = tally(pats, tvals)
for fs, n in h2.most_common(12):
    P("   func %08X tests=%d bits=%s" % (fs, n, sorted("%02X" % b for b in d2[fs])))

P("")
P("### B. 屏幕震动效果 ctor 0x469DD0 的调用者")
for x in idautils.XrefsTo(0x469DD0):
    f = ida_funcs.get_func(x.frm)
    P("   call@%08X func=%s" % (x.frm, ("%08X" % f.start_ea) if f else "?"))

P("")
P("### C. CNWindShaker RTTI 0x793F2C / Camera 0x77F9B4 的引用")
for label, va in (("CNWindShaker", 0x793F2C), ("Camera", 0x77F9B4)):
    P("   -- %s @%08X" % (label, va))
    for x in idautils.XrefsTo(va, 0):
        f = ida_funcs.get_func(x.frm)
        P("      ref@%08X func=%s" % (x.frm, ("%08X" % f.start_ea) if f else "?"))

open(r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\ida_probe11.txt","w",encoding="utf-8").write("\n".join(OUT))
idc.qexit(0)
