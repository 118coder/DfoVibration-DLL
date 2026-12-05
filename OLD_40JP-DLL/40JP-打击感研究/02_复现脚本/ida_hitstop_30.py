# -*- coding: utf-8 -*-
"""Round 30: 输入响应层（攻击链/取消窗口/输入缓冲）
A. 键盘输入读取：GetKeyState/GetAsyncKeyState/DINPUT8 使用扫描（dinput8 = 输入）
B. [cancel]/[next action]/[attack cancel] 类标签字符串扫描
C. 技能定义里的连招标签：[combo]/[cancel] 等解析器定位
D. 攻击动作结束→下一动作衔接：动作完成回调（vt+940 一带?）扫"动作结束"处理
E. 输入缓冲：按键队列容器（按下去但角色忙→存起来稍后执行）
"""
import ida_auto, ida_funcs, ida_bytes, idautils, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

TEXT_LO, TEXT_HI = 0x401000, 0x6C1000

# A. 输入 API
P("### A. 输入相关导入")
for name in ("GetKeyState", "GetAsyncKeyState", "GetKeyboardState", "DirectInput8Create"):
    ea = idc.get_name_ea_simple(name)
    if ea != idc.BADADDR:
        P("  %s @ %08X" % (name, ea))
        n = 0
        for x in idautils.XrefsTo(ea):
            f = ida_funcs.get_func(x.frm)
            P("    xref %08X in %s" % (x.frm, ('%08X' % f.start_ea) if f else '?'))
            n += 1
            if n > 8:
                break

# B. 取消/连招标签
P("")
P("### B. cancel/next/combo 标签簇")
for kw in (b"cancel", b"CANCEL", b"next action", b"[combo]", b"attack key", b"command"):
    ea = 0x6C1000
    n = 0
    while ea < 0x8F0000 and n < 14:
        found = ida_bytes.find_bytes(kw, ea, flags=0)
        if found == idc.BADADDR or found >= 0x8F0000:
            break
        s = idc.get_strlit_contents(found, -1, 0)
        if s:
            P("  %08X: %s" % (found, s[:56]))
            n += 1
        ea = found + 1

# D. 动作衔接：搜 "[end]" / "next" 动画衔接标签
P("")
P("### D. 动作衔接标签")
for kw in (b"[end]", b"[next]", b"NEXT_ACT", b"[move cancel]"):
    ea = 0x6C1000
    n = 0
    while ea < 0x8F0000 and n < 8:
        found = ida_bytes.find_bytes(kw, ea, flags=0)
        if found == idc.BADADDR or found >= 0x8F0000:
            break
        s = idc.get_strlit_contents(found, -1, 0)
        if s:
            P("  %08X: %s" % (found, s[:56]))
            n += 1
        ea = found + 1

ida_auto.auto_wait()
idc.qexit(0)
