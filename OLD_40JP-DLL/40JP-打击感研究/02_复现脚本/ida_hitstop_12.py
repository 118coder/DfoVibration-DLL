# -*- coding: utf-8 -*-
"""Round 12（收网轮）: 观察者创建 vt+1084 / 霸体 setter 调用者 / 本地扫掠调用者 /
分发器站点3 / 伤害反应动画解析器 / 动画冻结函数 / 攻击上下文
"""
import ida_auto, ida_funcs, ida_bytes, idautils, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

def dec(ea, tag):
    P("")
    P("### DECOMPILE %08X (%s)" % (ea, tag))
    P("=" * 60)
    try:
        cf = ida_hexrays.decompile(ea)
        P(str(cf))
    except Exception as e:
        P("  decompile failed: %r" % e)

def callers(ea, tag):
    P("")
    P("### callers of %08X (%s)" % (ea, tag))
    for x in idautils.XrefsTo(ea):
        f2 = ida_funcs.get_func(x.frm)
        P("    %08X in %s" % (x.frm, ('%08X' % f2.start_ea) if f2 else '?'))

VT = 0x6CC7CC

# ---------- 1. 观察者创建/兜底 ----------
P("### 1. vt 槽读取")
for off, tag in [(0x43C, 'vt+1084 观察者兜底/创建'), (0x408, 'vt+1032 职业/类id'), (0x1E0, 'vt+480 碰撞检测'),
                 (0x1F8, 'vt+504? no this is 480+24=vt+496? skip')][:3]:
    v = ida_bytes.get_dword(VT + off)
    P("  %s = %08X" % (tag, v))
    dec(v, tag + " 实现")

# ---------- 2. 霸体 setter 调用者 ----------
callers(0x4D5170, "霸体 setter sub_4D5170")
cnt = 0
for x in idautils.XrefsTo(0x4D5170):
    f2 = ida_funcs.get_func(x.frm)
    if f2 and f2.start_ea not in (0x4D5170,):
        dec(f2.start_ea, "霸体 setter 调用者")
        cnt += 1
        if cnt >= 3:
            break

# ---------- 3. 本地扫掠调用者 ----------
callers(0x4E82B0, "本地扫掠 sub_4E82B0")
cnt = 0
for x in idautils.XrefsTo(0x4E82B0):
    f2 = ida_funcs.get_func(x.frm)
    if f2:
        dec(f2.start_ea, "扫掠调用者")
        cnt += 1
        if cnt >= 2:
            break

# ---------- 4. 分发器站点3 直接反汇编 ----------
P("")
P("### 4. 0x499D4 直接反汇编窗口")
cur = 0x499D4 - 0x60
while cur < 0x499D4 + 0x20:
    P("  %08X  %s" % (cur, idc.generate_disasm_line(cur, 0) or ''))
    cur = idc.next_head(cur, 0x499D4 + 0x40)

# ---------- 5. 伤害反应动画解析器 ----------
P("")
P("### 5. [damage reaction] 字符串(0x6FC2E4)引用")
for x in idautils.XrefsTo(0x6FC2E4):
    f2 = ida_funcs.get_func(x.frm)
    P("    %08X in %s" % (x.frm, ('%08X' % f2.start_ea) if f2 else '?'))
    if f2:
        dec(f2.start_ea, "伤害反应解析器")

# ---------- 6. 动画冻结函数与攻击上下文 ----------
dec(0x4939E0, "冻结当前动画（sub_4939E0，被 49A320 调）")
dec(0x4E7440, "攻击上下文设置（4D4CE0 首调用）")
dec(0x4E5F70, "玩家受击特殊路径（4E82B0 内）")
dec(0x4E7EA0, "扫掠内判定（4E82B0 内）")

idc.qexit(0)
