# -*- coding: utf-8 -*-
"""Round 32j: 0x6C3908/0x6C3AA8 邻域结构 + 0x74E4C4 定性"""
import ida_auto, ida_bytes, idc
ida_auto.auto_wait()
def P(s): print(s)

for base in (0x6C3908, 0x6C3AA8):
    P("")
    P("### %08X 邻域（前 8 后 8 dword）" % base)
    for off in range(-8, 9):
        v = ida_bytes.get_dword(base + off * 4)
        tag = ""
        if 0x6C1000 <= v < 0x8F0000:
            s = idc.get_strlit_contents(v, -1, 0)
            if s:
                tag = " → %r" % s[:40]
        P("  %+3d: %08X%s" % (off * 4, v, tag))

# 0x74E4C4 是什么
P("")
P("### 0x74E4C4 / 0x74E554 处内容（字符串?）")
for ea in (0x74E4C4, 0x74E554):
    s = idc.get_strlit_contents(ea, -1, 0)
    P("  %08X: %r" % (ea, s))
    P("    前 16 字节: %s" % " ".join("%02X" % ida_bytes.get_byte(ea + i) for i in range(16)))
ida_auto.auto_wait()
idc.qexit(0)
