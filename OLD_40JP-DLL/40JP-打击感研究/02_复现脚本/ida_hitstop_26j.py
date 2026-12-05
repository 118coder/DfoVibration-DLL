# -*- coding: utf-8 -*-
"""Round 26j: 攻速数值从哪来 —— sub_4C576B 邻域（sub_4C5250 内 7 处 sub_493D00 调用点的传参来源）
+ sub_432640（另一调用者）
"""
import ida_auto, ida_funcs, idc
import ida_hexrays
ida_auto.auto_wait()
def P(s): print(s)

# sub_4C576B 前后 40 条指令的传参
P("### A. sub_4C5250 内 7 个速率调用点上下文（前 8 指令）")
for site in (0x4C576B, 0x4C59BB, 0x4C5F82, 0x4C61B2, 0x4C67C9, 0x4C754A, 0x4C7782):
    P("")
    P("--- 调用点 %08X ---" % site)
    cur = site - 40
    while cur < site:
        P("  %08X  %s" % (cur, (idc.generate_disasm_line(cur, 0) or '').strip()[:78]))
        cur = idc.next_head(cur, site)
        if cur == idc.BADADDR: break

def dec(ea, tag, maxlen=4500):
    P(""); P("### DECOMPILE %08X (%s)" % (ea, tag)); P("="*60)
    try: P(str(ida_hexrays.decompile(ea))[:maxlen])
    except Exception as e: P("  failed: %r" % e)
dec(0x432640, "B. sub_432640（速率外部调用者）")
ida_auto.auto_wait()
idc.qexit(0)
