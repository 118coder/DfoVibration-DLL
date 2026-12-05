# -*- coding: utf-8 -*-
"""Round 15: 击退浮空物理（受击反应状态机）
A. vt+560（反应状态入口 3/4/5）、vt+544、vt+664、vt+152 槽位 + 反编译
B. 大状态字段读者：this+6556 的 switch 站点扫描（找逐帧物理积分器）
C. 反应状态入口的调用者（确认命中主处理器外还有谁触发反应）
D. 重力/速度常量：反应状态函数族附近的浮点立即数扫描
"""
import ida_auto, ida_funcs, ida_bytes, idautils, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

TEXT_LO, TEXT_HI = 0x401000, 0x6C1000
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

def slot(off, tag):
    v = ida_bytes.get_dword(VT + off)
    P("  +%d %-10s = %08X" % (off, tag, v))
    return v

P("### A. 反应状态相关槽位")
t560 = slot(560, "反应状态入口")
t544 = slot(544, "命中收尾")
t664 = slot(664, "X/深度?")
t152 = slot(152, "朝向")

for ea, tag in ((t560, "vt+560 反应状态设置"), (t544, "vt+544"),
                (t664, "vt+664"), (t152, "vt+152")):
    if 0x401000 <= ea < 0x6C1000:
        dec(ea, tag, maxlen=9000)

# ---------- B. 大状态 switch 站点 ----------
P("")
P("### B. cmp [reg+6556] / 1992h 站点（大状态读者）")
cur = TEXT_LO
cnt = 0
while cur < TEXT_HI and cnt < 50:
    ln = idc.generate_disasm_line(cur, 0) or ''
    if '1992' in ln or '6556' in ln:
        f2 = ida_funcs.get_func(cur)
        if f2:
            P("  %08X in %08X  %s" % (cur, f2.start_ea, ln.strip()))
            cnt += 1
    cur = idc.next_head(cur, TEXT_HI)
    if cur == idc.BADADDR:
        break

# ---------- C. vt+560 调用者 ----------
P("")
P("### C. vt+560 目标函数的调用者")
if 0x401000 <= t560 < 0x6C1000:
    for x in idautils.XrefsTo(t560):
        f2 = ida_funcs.get_func(x.frm)
        if f2:
            P("  %08X in %08X" % (x.frm, f2.start_ea))

# ---------- D. 反应状态函数族的邻域扫描 ----------
if 0x401000 <= t560 < 0x6C1000:
    f2 = ida_funcs.get_func(t560)
    if f2:
        P("")
        P("### D. vt+560 实现体邻域（%08X-%08X）函数清单" % (f2.start_ea & ~0xFFF, (f2.end_ea + 0xFFF) & ~0xFFF))
        f3 = ida_funcs.get_next_func((f2.start_ea & ~0xFFF) - 1)
        while f3 and f3.start_ea < ((f2.end_ea + 0xFFF) & ~0xFFF):
            n = len([x for x in idautils.XrefsTo(f3.start_ea) if 0x401000 <= x.frm < 0x6C1000])
            P("  %08X  size=%-5d callers=%d" % (f3.start_ea, f3.end_ea - f3.start_ea, n))
            f3 = ida_funcs.get_next_func(f3.start_ea)

ida_auto.auto_wait()
idc.qexit(0)
