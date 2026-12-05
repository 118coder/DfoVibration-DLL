# -*- coding: utf-8 -*-
"""Round 10: 攻方数据来源 / 豁免门与霸体门 / 尾部调用 vt+700 / 连击管理器 / 时钟域写者
A. 基准虚表 0x6CC7CC 多槽定点读取 + 反编译（+356/+360/+700/+724/+660/+124/+772/+684 等）
B. 定点反编译：sub_4684F0(技能专属表现)/4910C0(随机闪白)/4A0680(冻结编排邻)/53F720(冻结2协调)/
   49FFC0(预表现)/4ED3F0(setState参数)/426820(播报层)/5E1000+48C220+5DC780(hit recovery读者候选)
C. disp 0x208(this+520 攻方卡肉时长) 写者扫描 → 反编译 Top3
D. sub_4E4710 内 call sub_428050 前 ECX 装载反汇编
E. dword_6C38AC 连击阈值表 dump + xrefs
F. dword_79D100(全局tick数组) 写者 xrefs → 反编译
"""
import struct
import collections
import ida_auto, ida_funcs, ida_bytes, idautils, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

TEXT_LO, TEXT_HI = 0x401000, 0x6C1000

def dec(ea, tag):
    P("")
    P("### DECOMPILE %08X (%s)" % (ea, tag))
    P("=" * 60)
    try:
        cf = ida_hexrays.decompile(ea)
        P(str(cf))
    except Exception as e:
        P("  decompile failed: %r" % e)

# ---------- A. 虚表定点 ----------
P("### A. 基准虚表 0x6CC7CC 定点槽位")
VT = 0x6CC7CC
slots = [(0x7C, '+124'), (0x80, '+128(X?)'), (0x164, '+356 攻方自身特效'), (0x168, '+360 豁免门'),
         (0x224, '+548'), (0x21C, '+540 攻方收尾'), (0x22C, '+556'), (0x294, '+660'),
         (0x2AC, '+684 机械子对象'), (0x2BC, '+700 有血尾部'), (0x2D4, '+724 霸体门'),
         (0x304, '+772 取状态对象'), (0x134, '+308 存活门')]
targets = {}
for off, tag in slots:
    v = ida_bytes.get_dword(VT + off)
    targets[off] = v
    P("  %s = %08X" % (tag, v))

dec(targets[0x164], "vt+356 攻方自身命中特效")
dec(targets[0x168], "vt+360 豁免门（4E4710 冻结前置）")
dec(targets[0x2BC], "vt+700 有血尾部（case0x13 尾 + 0↔2 迁移）")
dec(targets[0x2D4], "vt+724 霸体/受击门（hit master 反应前置）")
dec(0x498F70, "vt+308 存活门")
dec(0x4D9F20, "vt+548（4D6D90 内 a4≠0 时）")
dec(0x4E5CE0, "vt+540 攻方收尾广播")
dec(0x4A0E40, "vt+556")
dec(targets[0x294], "vt+660")
dec(targets[0x304], "vt+772 取状态对象")
dec(targets[0x2AC], "vt+684 机械子对象")

# ---------- B. 定点反编译 ----------
dec(0x4684F0, "技能归属匹配特效（4E4710 内）")
dec(0x4910C0, "随机受击闪白色调")
dec(0x4A0680, "冻结编排邻函数（49A320 内调用）")
dec(0x53F720, "主状态2 冻结协调（49A320 内调用）")
dec(0x49FFC0, "预表现循环内调用（1,0）")
dec(0x4ED3F0, "setState 参数解包")
dec(0x426820, "播报层广播（音效标签解析）")
dec(0x5E1000, "hit recovery 读者候选1（disp0x18C×9）")
dec(0x48C220, "hit recovery 读者候选2（disp0x18C×4 byte）")
dec(0x5DC780, "hit recovery 读者候选3")

# ---------- C. disp 0x208 写者 ----------
P("")
P("### C. disp=0x208 (this+520 攻方卡肉时长) 写者扫描")
txt = ida_bytes.get_bytes(TEXT_LO, TEXT_HI - TEXT_LO) or b""
OPS = {0x89: 'mov rm,r', 0x8B: 'mov r,rm', 0x8D: 'lea', 0xC7: 'mov imm'}
pat = struct.pack('<I', 0x208)
hits = collections.defaultdict(list)
st = 0
while True:
    k = txt.find(pat, st)
    if k < 0:
        break
    st = k + 1
    if k < 3:
        continue
    opc, mr, site = None, None, None
    if (txt[k-1] & 0xC0) == 0x80 and (txt[k-1] & 7) != 4:
        opc, mr, site = txt[k-2], txt[k-1], TEXT_LO + k - 2
    elif (txt[k-2] & 0xC0) == 0x80 and (txt[k-2] & 7) == 4:
        opc, mr, site = txt[k-3], txt[k-2], TEXT_LO + k - 3
    if opc in OPS:
        f = ida_funcs.get_func(site)
        if f:
            hits[f.start_ea].append(site)
rows = sorted(hits.items(), key=lambda kv: -len(kv[1]))
P("  命中函数 %d 个，Top 20：" % len(rows))
for fs, sites in rows[:20]:
    P("    %08X  n=%-3d 首点 %s" % (fs, len(sites), ','.join('%08X' % x for x in sites[:3])))
cnt = 0
for fs, sites in rows:
    if fs in (0x4D71B0,):
        continue
    dec(fs, "0x208 写者/读者候选")
    cnt += 1
    if cnt >= 4:
        break

# ---------- D. call sub_428050 前的 ECX ----------
P("")
P("### D. sub_4E4710 内 call sub_428050 上下文（ECX 来源）")
f = ida_funcs.get_func(0x4E4710)
if f:
    ea = f.start_ea
    lines = []
    while ea < f.end_ea:
        lines.append((ea, idc.generate_disasm_line(ea, 0) or ''))
        ea = idc.next_head(ea, f.end_ea)
    for idx, (a, s) in enumerate(lines):
        if '428050' in s:
            for a2, s2 in lines[max(0, idx-25):idx+3]:
                P("  %08X  %s" % (a2, s2))
            P("  ---")

# ---------- E. 连击阈值表 ----------
P("")
P("### E. dword_6C38AC 连击阈值表 dump")
for i in range(16):
    P("  +%02d: %d (0x%X)" % (i*4, ida_bytes.get_dword(0x6C38AC + i*4), ida_bytes.get_dword(0x6C38AC + i*4)))
P("  xrefs:")
for x in idautils.XrefsTo(0x6C38AC):
    P("    from %08X" % x.frm)

# ---------- F. dword_79D100 写者 ----------
P("")
P("### F. dword_79D100 (全局 tick 数组) xrefs")
writers = []
for x in idautils.XrefsTo(0x79D100):
    f2 = ida_funcs.get_func(x.frm)
    P("    %08X in %s" % (x.frm, ('%08X' % f2.start_ea) if f2 else '?'))
    if f2:
        writers.append(f2.start_ea)
for fs in sorted(set(writers))[:4]:
    dec(fs, "tick 数组写者候选")

idc.qexit(0)
