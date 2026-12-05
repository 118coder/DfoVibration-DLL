# -*- coding: utf-8 -*-
"""Round 27c: 27 轮收尾
A. sub_41A630 反编译（密钥表 0x8F7808 运行时初始化者）
B. 0x4DD8F0 / 0x509C90 的 +18Ch/+190h 读点上下文（各打印读点前后 10 指令）+ 调用者
C. vt+672 槽位（stat 容器 getter）与容器布局核对：+466 [stuck resistance] / +690 系数 / +1264 强度项
"""
import ida_auto, ida_funcs, ida_bytes, idautils, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

TEXT_LO, TEXT_HI = 0x401000, 0x6C1000
VT = 0x6CC7CC

def dec(ea, tag, maxlen=6000):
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

dec(0x41A630, "A. sub_41A630 密钥表初始化", maxlen=5000)

# B. +18C 读点上下文
for fn_ea, tag in [(0x4DD8F0, "B1. 0x4DD8F0"), (0x509C90, "B2. 0x509C90")]:
    P("")
    P("### %s 的 +18Ch 读点上下文" % tag)
    cur = fn_ea
    end = fn_ea + 6000
    while cur < end:
        ln = (idc.generate_disasm_line(cur, 0) or '')
        if '+18Ch]' in ln or '+190h]' in ln:
            P("  --- %08X ---" % cur)
            c2 = cur - 40
            while c2 < cur + 24:
                P("    %08X  %s" % (c2, (idc.generate_disasm_line(c2, 0) or '').strip()[:72]))
                c2 = idc.next_head(c2, cur + 24)
                if c2 == idc.BADADDR:
                    break
        cur = idc.next_head(cur, end)
        if cur == idc.BADADDR:
            break
    P("")
    P("### %s 调用者" % tag)
    for x in idautils.XrefsTo(fn_ea):
        if 0x401000 <= x.frm < 0x6C1000:
            f = ida_funcs.get_func(x.frm)
            P("  %08X in %s" % (x.frm, ('%08X' % f.start_ea) if f else '?'))

# C. vt+672 槽位实现
t672 = ida_bytes.get_dword(VT + 672)
P("")
P("### C. vt+672 = %08X" % t672)
dec(t672, "vt+672 stat 容器 getter", maxlen=4000)

ida_auto.auto_wait()
idc.qexit(0)
