# -*- coding: utf-8 -*-
"""Round 25: 命中判定收尾
A. sub_491130 —— 盒相交数学 + 命中点输出
B. vt+476 扫掠调用点扫描: call [reg+1DCh] —— 候选枚举上下文
C. vt+600 / vt+608 双门槽位 + 反编译
D. 动画对象+116（攻击盒数组, disp 74h）/ +132（84h）写者扫描 —— 帧盒提取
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

dec(0x491130, "A. 盒相交数学（4E62B0 核心调用）", maxlen=8000)

P("")
P("### B. vt+476 扫掠调用点（call [reg+1DCh]）")
cur = TEXT_LO
cnt = 0
while cur < TEXT_HI and cnt < 20:
    ln = idc.generate_disasm_line(cur, 0) or ''
    if 'call' in ln and '+1DCh]' in ln:
        f2 = ida_funcs.get_func(cur)
        if f2:
            P("  %08X in %08X  %s" % (cur, f2.start_ea, ln.strip()[:70]))
            cnt += 1
    cur = idc.next_head(cur, TEXT_HI)
    if cur == idc.BADADDR:
        break
P("  共 %d 处" % cnt)

P("")
P("### C. 双门槽位")
for off, tag in ((600, "攻方可命中门"), (608, "目标可被打门")):
    v = ida_bytes.get_dword(VT + off)
    P("  +%d %s = %08X" % (off, tag, v))
    if 0x401000 <= v < 0x6C1000:
        dec(v, "vt+%d" % off, maxlen=4000)

P("")
P("### D. 动画+116/+132 盒数组写者（disp 74h/84h 存储）")
cur = TEXT_LO
cnt = 0
while cur < TEXT_HI and cnt < 15:
    ln = idc.generate_disasm_line(cur, 0) or ''
    if ('mov' in ln and ('+74h],' in ln.split(',')[0] or '+84h],' in ln.split(',')[0])):
        f2 = ida_funcs.get_func(cur)
        if f2:
            P("  %08X in %08X  %s" % (cur, f2.start_ea, ln.strip()[:70]))
            cnt += 1
    cur = idc.next_head(cur, TEXT_HI)
    if cur == idc.BADADDR:
        break
P("  共 %d 处" % cnt)

ida_auto.auto_wait()
idc.qexit(0)
