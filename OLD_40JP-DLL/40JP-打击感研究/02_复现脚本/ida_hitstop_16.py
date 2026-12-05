# -*- coding: utf-8 -*-
"""Round 16: 慢动作触发 —— 16 时间域速率写者
A. dword_79D0C0..79D0FC（16 个域速率）的写者/读者扫描
B. dword_79D100（16 域 tick 基数）读者
C. 域切换函数 sub_4051A0/4052D0 的调用者（谁在换域）
D. 慢动作候选函数反编译（写者所在函数）
"""
import ida_auto, ida_funcs, ida_bytes, idautils, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

def dec(ea, tag, maxlen=None):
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

writers = {}
readers = {}
P("### A. 时间域速率/基数 全引用扫描")
for base, tag in ((0x79D0C0, "rate"), (0x79D100, "tick")):
    for i in range(16):
        ea = base + 4 * i
        for x in idautils.XrefsTo(ea):
            f2 = ida_funcs.get_func(x.frm)
            fs = ('%08X' % f2.start_ea) if f2 else '?'
            ln = idc.generate_disasm_line(x.frm, 0) or ''
            kind = 'W' if ('mov' in ln and '[%08X' % ea in ln.replace(' ', '') and ln.strip().split()[0] == 'mov' and idc.print_operand(x.frm, 0).strip() == 'dword_%08X' % ea if False else False) else '?'
            # 简单判读写：看目标操作数
            op0 = idc.print_operand(x.frm, 0)
            w = ('dword_%08X' % ea) in op0
            P("  %s[%d] %08X  %-2s %08X in %s  %s" % (tag, i, ea, 'W' if w else 'R', x.frm, fs, ln.strip()[:70]))
            if w:
                writers.setdefault(fs, []).append((ea, x.frm))
            else:
                readers.setdefault(fs, []).append(ea)

P("")
P("### B. 写者所在函数汇总")
for fs in sorted(writers):
    P("  %s  写 %d 处: %s" % (fs, len(writers[fs]), ', '.join('%08X→%08X' % (a, b) for a, b in writers[fs][:6])))

P("")
P("### C. sub_4051A0/sub_4052D0 调用者")
for target in (0x4051A0, 0x4052D0):
    P("  --- %08X 调用者 ---" % target)
    for x in idautils.XrefsTo(target):
        f2 = ida_funcs.get_func(x.frm)
        if f2:
            P("    %08X in %08X" % (x.frm, f2.start_ea))

P("")
P("### D. 写者函数反编译")
seen = set()
for fs in writers:
    try:
        ea = int(fs, 16)
    except ValueError:
        continue
    if ea in seen or not (0x401000 <= ea < 0x6C1000):
        continue
    seen.add(ea)
    if len(seen) <= 8:
        dec(ea, "域速率写者", maxlen=7000)

ida_auto.auto_wait()
idc.qexit(0)
