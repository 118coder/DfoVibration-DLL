# -*- coding: utf-8 -*-
"""Round 28: 音效层（打击感三大件的听觉侧）
A. vt+212 实现（字符串播音槽 —— STUCK_BLADE/BLUNT/[hit wav] 的落点）
B. 该实现的下游：声音对象/通道/播放 API（DirectSound? 自研混音?）
C. 音效随机化/变调扫描：播音路径附近的 rand 调用（DNF 命中音是否变调）
D. 全库字符串 "STUCK_BLADE"/"STUCK_BLUNT" 引用面（还有谁在播）
E. 音量/音效系统全局：sound 相关字符串簇扫描（.wav/.ogg/音量标签）
"""
import ida_auto, ida_funcs, ida_bytes, idautils, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

TEXT_LO, TEXT_HI = 0x401000, 0x6C1000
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

t212 = ida_bytes.get_dword(VT + 212)
P("### A. vt+212 = %08X" % t212)
dec(t212, "A. vt+212 字符串播音槽")

# C. STUCK_BLADE 字符串引用
P("")
P("### D. STUCK_BLADE / STUCK_BLUNT / hit wav 字符串引用")
for s_ea, tag in [(0x6FC800, "STUCK_BLADE?")]:  # 占位——先搜字符串
    pass
# 扫 .rdata 找字符串
for target in ("STUCK_BLADE", "STUCK_BLUNT"):
    ea = 0x6C1000
    while ea < 0x8F0000:
        found = ida_bytes.find_bytes(target.encode(), ea, flags=0)
        if found == idc.BADADDR or found >= 0x8F0000:
            break
        P("  字符串 %s @ %08X" % (target, found))
        for x in idautils.XrefsTo(found):
            f = ida_funcs.get_func(x.frm)
            P("    xref %08X in %s" % (x.frm, ('%08X' % f.start_ea) if f else '?'))
        ea = found + 1

# E. wav/声音标签簇
P("")
P("### E. 声音标签簇扫描（hit wav / sound / volume 相关字符串）")
keywords = [b"hit wav", b"[sound", b"volume", b".wav\x00", b"BGM"]
for kw in keywords[:4]:
    ea = 0x6C1000
    n = 0
    while ea < 0x8F0000 and n < 12:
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
