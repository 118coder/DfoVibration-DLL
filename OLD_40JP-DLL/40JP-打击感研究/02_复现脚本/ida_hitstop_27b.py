# -*- coding: utf-8 -*-
"""Round 27b: 27 轮线索收口
A. vt+704 实现（受方抗性扣除点 = [stuck resistance] 定案）
B. 密钥表 0x8F7808 运行时初始化写者
C. 条件位写者：写 disp 60h（this+96 条件位掩码）的站点 → 位语义
D. 0x4DD8F0 / 0x509C90 定性（[hit recovery] 战斗读点候选）
E. sub_444C60 / sub_454740 / sub_489800（sub_475810 震动上下文三个调用者）定性
"""
import ida_auto, ida_funcs, ida_bytes, idautils, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

TEXT_LO, TEXT_HI = 0x401000, 0x6C1000
VT = 0x6CC7CC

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

# A. vt+704 实现
t704 = ida_bytes.get_dword(VT + 704)
P("### A. vt+704 = %08X" % t704)
dec(t704, "vt+704 强度/抗性公式")

# B. 密钥表写者
P("")
P("### B. 0x8F7808 引用（初始化写者）")
for x in idautils.XrefsTo(0x8F7808):
    f = ida_funcs.get_func(x.frm)
    P("  %08X in %s (type %d)" % (x.frm, ('%08X' % f.start_ea) if f else '?', x.type))

# C. 写 [reg+60h] 的站点（条件位设置器）
P("")
P("### C. 写 disp 60h 站点（前 25 处）")
cur = TEXT_LO
n = 0
while cur < TEXT_HI and n < 25:
    ln = (idc.generate_disasm_line(cur, 0) or '').strip()
    if ln.startswith('mov') and '+60h]' in ln.split(',')[0] and ',' in ln:
        f = ida_funcs.get_func(cur)
        P("  %08X in %s  %s" % (cur, ('%08X' % f.start_ea) if f else '?', ln[:70]))
        n += 1
    cur = idc.next_head(cur, TEXT_HI)
    if cur == idc.BADADDR:
        break

dec(0x4DD8F0, "D1. 0x4DD8F0（战斗区大函数）", maxlen=3500)
dec(0x509C90, "D2. 0x509C90（4772 字节巨型函数头部）", maxlen=3500)

dec(0x444C60, "E1. sub_444C60（震动上下文调用者1）", maxlen=3000)
dec(0x454740, "E2. sub_454740（调用者2）", maxlen=3000)
dec(0x489800, "E3. sub_489800（调用者3）", maxlen=3000)

ida_auto.auto_wait()
idc.qexit(0)
