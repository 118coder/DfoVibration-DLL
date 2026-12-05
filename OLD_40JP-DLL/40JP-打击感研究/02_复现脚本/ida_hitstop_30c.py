# -*- coding: utf-8 -*-
"""Round 30c: 指令系统正体
A. [command] 尾巴回溯到串头 → 真 xref → 解析器
B. 键序匹配器：找逐帧推进"指令进度索引"的函数（技能指令 →→+X 的状态机）
C. 攻击链衔接：X 键连按窗口（基础攻击连段）
"""
import ida_auto, ida_funcs, ida_bytes, idautils, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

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

# A. 串头回溯
P("### A. [command] 簇串头回溯")
for tail in (0x6CB8B9, 0x6CB9DB, 0x6CB9E5, 0x6FC0AD):
    start = tail
    while start > 0x6C1000:
        if ida_bytes.get_byte(start - 1) == 0:
            break
        start -= 1
    s = idc.get_strlit_contents(start, -1, 0)
    P("  串头 %08X: %r" % (start, s))
    for x in idautils.XrefsTo(start):
        f = ida_funcs.get_func(x.frm)
        P("    xref %08X in %s" % (x.frm, ('%08X' % f.start_ea) if f else '?'))

# B. 键序匹配器：搜含 "skill command" 或读取连续键码数组的函数特征
P("")
P("### B. 输入序列相关字符串补充扫描")
for kw in (b"skill command", b"input", b"key down", b"key up", b"pressed"):
    ea = 0x6C1000
    n = 0
    while ea < 0x8F0000 and n < 8:
        found = ida_bytes.find_bytes(kw, ea, flags=0)
        if found == idc.BADADDR or found >= 0x8F0000:
            break
        s = idc.get_strlit_contents(found, -1, 0)
        if s and b'[' in s or b':' in s:
            P("  %08X: %s" % (found, s[:56]))
            n += 1
        ea = found + 1

ida_auto.auto_wait()
idc.qexit(0)
