# -*- coding: utf-8 -*-
"""Round 15b: 击退浮空物理 —— 逐帧积分器
A. vt+840（大状态 getter）、vt+248（剩余时间 getter）槽位 + 反编译
B. 反应状态邻域函数反编译：4E7200/4E75F0/4E77D0/4E7920/4E7BF0/4E7F30
C. sub_4ED3F0 / sub_5E5260（反应方向/动画参数）
D. this+616 反应状态读者：616/0x268 位移立即数扫描（找 per-frame tick）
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

P("### A. 槽位")
t840 = slot(840, "大状态getter")
t248 = slot(248, "剩余时间")
for ea, tag in ((t840, "vt+840"), (t248, "vt+248")):
    if 0x401000 <= ea < 0x6C1000:
        dec(ea, tag, maxlen=4000)

P("")
P("### B. 反应状态邻域（逐帧 tick 候选）")
for ea, tag in ((0x4E7200, "邻域 425B×9"), (0x4E75F0, "邻域 479B×5"),
                (0x4E77D0, "邻域 330B×25"), (0x4E7920, "邻域 346B×1"),
                (0x4E7BF0, "邻域 427B×1"), (0x4E7F30, "邻域 327B×18")):
    dec(ea, tag, maxlen=8000)

P("")
P("### C. 反应参数函数")
dec(0x4ED3F0, "方向/动画参数（vt+560 内 a3≠0）", maxlen=6000)
dec(0x5E5260, "默认参数（vt+560 内 a3==0）", maxlen=4000)

# ---------- D. this+616 读者扫描 ----------
P("")
P("### D. disp 268h（this+616 反应状态）访问站点")
cur = TEXT_LO
cnt = 0
while cur < TEXT_HI and cnt < 40:
    ln = idc.generate_disasm_line(cur, 0) or ''
    if '+268h' in ln or ' 268h]' in ln:
        f2 = ida_funcs.get_func(cur)
        if f2:
            P("  %08X in %08X  %s" % (cur, f2.start_ea, ln.strip()))
            cnt += 1
    cur = idc.next_head(cur, TEXT_HI)
    if cur == idc.BADADDR:
        break

ida_auto.auto_wait()
idc.qexit(0)
