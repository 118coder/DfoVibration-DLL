# -*- coding: utf-8 -*-
"""Round 14: 伤害/暴击公式
A. 基准虚表 0x6CC7CC 定点槽位：+528/+628/+644/+648/+732（命中表现流）→ 反编译目标
B. 飘字生成器 sub_4D7960 全文（case 0x14 出口：盒中心+50，伤害/暴击/敌我参数）
C. 暴击掷 hunt：sub_4E82B0（本地扫掠）中 attackinfo+72 (crit rate) 的读者；
   rand 调用点扫描（0x4D-0x4F 战斗区 + 全库 CRT rand 引用）
D. 伤害方差/倍率常量：.text 扫 float 1.25 (0x3FA00000) 引用点
E. vt+732（case 0x14 受击方向/击退入口）目标反编译
F. attackinfo+76 [stuck] 与 +80 [stuck prob increase] 读者（硬直概率掷）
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
    P("  +%d %-14s = %08X" % (off, tag, v))
    return v

# ---------- A. 表现流槽位 ----------
P("### A. 基准虚表 0x6CC7CC 槽位（命中表现流）")
t528 = slot(528, "case0x14标志")
t628 = slot(628, "伤害?")
t644 = slot(644, "表现壳分支")
t648 = slot(648, "表现壳入口")
t732 = slot(732, "受击方向/击退")

for ea, tag in ((t528, "vt+528"), (t628, "vt+628"), (t644, "vt+644"),
                (t648, "vt+648"), (t732, "vt+732")):
    if 0x401000 <= ea < 0x6C1000:
        dec(ea, tag)

# ---------- B. 飘字生成器 ----------
dec(0x4D7960, "飘字生成器（case 0x14 出口）", maxlen=7000)

# ---------- C. 暴击掷 hunt ----------
P("")
P("### C1. 战斗区 rand 调用点（0x4D0000-0x500000）")
cur = 0x4D0000
while cur < 0x500000:
    line = idc.generate_disasm_line(cur, 0) or ''
    if 'rand' in line.lower():
        f2 = ida_funcs.get_func(cur)
        P("  %08X in %s  %s" % (cur, ('%08X' % f2.start_ea) if f2 else '?', line.strip()))
    cur = idc.next_head(cur, 0x500000) if cur != idc.BADADDR else cur
    if cur == idc.BADADDR:
        break

P("")
P("### C2. 全库 CRT rand 导入引用（前 40 个）")
cnt = 0
for name in ("_rand", "_ srand", "rand", "srand"):
    ea = idc.get_name_ea_simple(name)
    if ea != idc.BADADDR:
        P("  import %s @ %08X" % (name, ea))
        for x in idautils.XrefsTo(ea):
            f2 = ida_funcs.get_func(x.frm)
            P("    %08X in %s" % (x.frm, ('%08X' % f2.start_ea) if f2 else '?'))
            cnt += 1
            if cnt > 40:
                break

# attackinfo+72 读者：在 0x4D-0x4F 区反编译缓存里搜 "+ 72" —— 直接反编译本地扫掠
dec(0x4E82B0, "本地扫掠（找 crit/stuck 本地掷）", maxlen=12000)

# ---------- D. 1.25f 常量引用 ----------
P("")
P("### D. float 1.25 (0x3FA00000) 在 .text 的引用点")
cnt = 0
cur = TEXT_LO
while cur < TEXT_HI and cnt < 60:
    if ida_bytes.get_dword(cur) == 0x3FA00000:
        f2 = ida_funcs.get_func(cur)
        ln = idc.generate_disasm_line(cur, 0) or ''
        if f2 and 0x401000 <= f2.start_ea < 0x6C1000:
            P("  %08X in %08X  %s" % (cur, f2.start_ea, ln.strip()))
            cnt += 1
    cur += 1
P("  共 %d 处" % cnt)

# ---------- E. attackinfo+76/+80 读者 hunt：0x503BA0 附近伤害/硬直计算 ----------
P("")
P("### E. sub_503BA0（attackinfo 解析器）调用者（谁在构建攻击信息）")
for x in idautils.XrefsTo(0x503BA0):
    f2 = ida_funcs.get_func(x.frm)
    if f2:
        P("  %08X in %08X" % (x.frm, f2.start_ea))

dec(0x4E5DC0, "表现壳全文（vt+644/648 流 + STUCK 音效选择）", maxlen=9000)

ida_auto.auto_wait()
idc.qexit(0)
