# -*- coding: utf-8 -*-
"""Round 19: [hit recovery] 生效点定位
A. vt+1032（技能参数容器 getter）槽位 + 反编译
B. 容器 getter 的调用者（战斗区 0x4D-0x4F 优先）→ 反编译并找 +396/+400 读者
C. sub_4D2D60（解析宿主）反编译 —— 容器身份
"""
import ida_auto, ida_funcs, ida_bytes, idautils, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

VT = 0x6CC7CC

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

t1032 = ida_bytes.get_dword(VT + 1032)
P("### A. vt+1032 = %08X" % t1032)
if 0x401000 <= t1032 < 0x6C1000:
    dec(t1032, "vt+1032 容器 getter", maxlen=3000)

P("")
P("### B. 容器 getter 调用者")
callers = []
if 0x401000 <= t1032 < 0x6C1000:
    for x in idautils.XrefsTo(t1032):
        f2 = ida_funcs.get_func(x.frm)
        if f2 and 0x401000 <= f2.start_ea < 0x6C1000:
            callers.append(f2.start_ea)
callers = sorted(set(callers))
P("  %d 个调用者: %s" % (len(callers), ' '.join('%08X' % c for c in callers[:20])))

# 反编译战斗区调用者，找 +396/+400
for c in callers:
    if 0x4D0000 <= c < 0x500000:
        dec(c, "战斗区容器调用者", maxlen=6000)

P("")
dec(0x4D2D60, "解析宿主（容器身份）", maxlen=8000)

ida_auto.auto_wait()
idc.qexit(0)
