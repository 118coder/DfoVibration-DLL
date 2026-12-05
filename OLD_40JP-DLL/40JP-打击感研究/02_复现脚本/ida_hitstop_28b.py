# -*- coding: utf-8 -*-
"""Round 28b: 声音引擎正体
A. sub_65FE10 反编译（播音分发器——含音量/变调参数 a3/a4/a5/v7 的语义）
B. [sound]@0x6FC4E0 与 [hit wav]@0x6FC29x 解析器 xref
C. szPassword 字符串内容与语义（播音槽的神秘短路分支）
D. 声音引擎区（0x65F000-0x670000）函数清单概览
E. 变调扫描：sub_65FE10 下游的频率/音高操作（SetFrequency/DirectSound 特征）
"""
import ida_auto, ida_funcs, ida_bytes, idautils, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

def dec(ea, tag, maxlen=8000):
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

dec(0x65FE10, "A. sub_65FE10 声音引擎分发器", maxlen=9000)

P("")
P("### B. [sound]/[hit wav] 解析器 xref")
for ea in (0x6FC4E0, 0x6FC290):
    P("  字符串 @ %08X: %s" % (ea, idc.get_strlit_contents(ea, -1, 0)))
    for x in idautils.XrefsTo(ea):
        f = ida_funcs.get_func(x.frm)
        P("    xref %08X in %s" % (x.frm, ('%08X' % f.start_ea) if f else '?'))

P("")
P("### C. szPassword 内容")
pw = idc.get_name_ea_simple("szPassword")
if pw != idc.BADADDR:
    P("  szPassword @ %08X: %r" % (pw, idc.get_strlit_contents(pw, -1, 0)))
    for x in idautils.XrefsTo(pw):
        f = ida_funcs.get_func(x.frm)
        P("    xref %08X in %s" % (x.frm, ('%08X' % f.start_ea) if f else '?'))

P("")
P("### D. 声音引擎区函数清单（0x65F000-0x664000）")
f = ida_funcs.get_next_func(0x65EFFF)
while f and f.start_ea < 0x664000:
    n = len([x for x in idautils.XrefsTo(f.start_ea) if 0x401000 <= x.frm < 0x6C1000])
    P("  %08X  size=%-5d callers=%d" % (f.start_ea, f.end_ea - f.start_ea, n))
    f = ida_funcs.get_next_func(f.start_ea)

P("")
P("### E. DirectSound / 频率 API 导入表扫描")
for name in ("DirectSoundCreate", "waveOutOpen", "PlaySound", "mciSendCommand"):
    ea = idc.get_name_ea_simple(name)
    P("  %s: %s" % (name, ('%08X' % ea) if ea != idc.BADADDR else '未找到'))

ida_auto.auto_wait()
idc.qexit(0)
