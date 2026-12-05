# -*- coding: utf-8 -*-
"""Round 27: 遗留清账（6 项小目标）
A. sub_43B5A0 全文（加成表薄包装的正体）
B. vt+40 条件码全调用点（push imm 后 call [reg+28h]）→ 位语义映射
C. 密钥表 0x8F7808 dump（128 条 × 4 字节）
D. sub_4E5F70 全文重反编译（硬直掷——找受方 [stuck resistance] 扣除点）
E. [hit recovery] 对象读者：同函数内同时读 +18Ch/+190h 的函数定位
F. sub_475810 调用者（震动上下文）
"""
import ida_auto, ida_funcs, ida_bytes, idautils, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

TEXT_LO, TEXT_HI = 0x401000, 0x6C1000

def dec(ea, tag, maxlen=8000):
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

dec(0x43B5A0, "A. sub_43B5A0 加成表包装正体")

# B. 条件码调用点：call [reg+28h] 且前面 push imm
P("")
P("### B. vt+40 条件码全调用点（push imm → call [reg+28h]）")
cur = TEXT_LO
cond_hits = {}
while cur < TEXT_HI:
    ln = (idc.generate_disasm_line(cur, 0) or '').strip()
    if ln.startswith('call') and '+28h]' in ln:
        # 向上找最近的 push imm（3 条内）
        c2 = cur
        for _ in range(3):
            c2 = idc.prev_head(c2, TEXT_LO)
            if c2 == idc.BADADDR:
                break
            l2 = (idc.generate_disasm_line(c2, 0) or '').strip()
            if l2.startswith('push') and not l2.startswith('push    offset'):
                f = ida_funcs.get_func(cur)
                fn = ('%08X' % f.start_ea) if f else '?'
                P("  %08X in %s: %s ; %s" % (cur, fn, l2, ln[:44]))
                imm = l2.split(',')[0].replace('push', '').strip()
                cond_hits[imm] = cond_hits.get(imm, 0) + 1
                break
    cur = idc.next_head(cur, TEXT_HI)
    if cur == idc.BADADDR:
        break
P("  条件码统计: %s" % sorted(cond_hits.items(), key=lambda kv: -kv[1])[:20])

# C. 密钥表 dump
P("")
P("### C. 密钥表 0x8F7808（前 64 条 dword）")
for i in range(64):
    v = ida_bytes.get_dword(0x8F7808 + i * 4)
    P("  [%2d] %08X" % (i, v))

dec(0x4E5F70, "D. sub_4E5F70 硬直掷全文（找受方抗性扣除）", maxlen=10000)

# E. +18C/+190 成对读者
P("")
P("### E. 同函数读 +18Ch 与 +190h（[hit recovery] 对）")
cur = TEXT_LO
while cur < TEXT_HI:
    ln = (idc.generate_disasm_line(cur, 0) or '').strip()
    if ('+18Ch]' in ln or '+190h]' in ln) and ('mov' in ln or 'cmp' in ln):
        f = ida_funcs.get_func(cur)
        if f:
            # 检查该函数是否两者都读
            body_has_18c = body_has_190 = False
            c3 = f.start_ea
            while c3 < f.end_ea:
                l3 = (idc.generate_disasm_line(c3, 0) or '')
                if '+18Ch]' in l3:
                    body_has_18c = True
                if '+190h]' in l3:
                    body_has_190 = True
                c3 = idc.next_head(c3, f.end_ea)
                if c3 == idc.BADADDR:
                    break
            if body_has_18c and body_has_190:
                P("  函数 %08X（size %d）" % (f.start_ea, f.end_ea - f.start_ea))
    cur = idc.next_head(cur, TEXT_HI)
    if cur == idc.BADADDR:
        break

P("")
P("### F. sub_475810 调用者")
for x in idautils.XrefsTo(0x475810):
    if 0x401000 <= x.frm < 0x6C1000:
        f = ida_funcs.get_func(x.frm)
        P("  %08X in %s" % (x.frm, ('%08X' % f.start_ea) if f else '?'))

ida_auto.auto_wait()
idc.qexit(0)
