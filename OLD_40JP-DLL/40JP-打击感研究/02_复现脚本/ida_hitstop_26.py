# -*- coding: utf-8 -*-
"""Round 26: 动画帧时间系统收尾
A. disp A4h（anim+164 播放速率）写者扫描 → 攻速联动
B. disp 94h（anim+148 帧索引）写者扫描 → 反编译帧索引计算器
C. 时钟辅助: sub_4926A0 / sub_4910E0 / sub_4910A0 / sub_4931A0（盒入队）
D. vt+888 槽位（恢复 tick 里 1000,1000 的速率设置器）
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

def scan_store(disp, tag, limit=20):
    P("")
    P("### %s（写 disp %s）" % (tag, disp))
    cur = TEXT_LO
    cnt = 0
    while cur < TEXT_HI and cnt < limit:
        ln = idc.generate_disasm_line(cur, 0) or ''
        ops = ln.split(',')
        if ln.strip().startswith('mov') and ops and (disp + 'h]' in ops[0]) and ('[' in ops[0]):
            f2 = ida_funcs.get_func(cur)
            if f2:
                P("  %08X in %08X  %s" % (cur, f2.start_ea, ln.strip()[:75]))
                cnt += 1
        cur = idc.next_head(cur, TEXT_HI)
        if cur == idc.BADADDR:
            break
    P("  共 %d 处" % cnt)

scan_store('A4', "A. anim+164 速率写者")
scan_store('94', "B. anim+148 帧索引写者")

dec(0x4926A0, "C1. 时钟复位（帧推进首调）", maxlen=4000)
dec(0x4910E0, "C2. 恢复辅助", maxlen=4000)
dec(0x4910A0, "C3. 冻结时刻读", maxlen=3000)
dec(0x4931A0, "C4. 盒入队", maxlen=4000)

t888 = ida_bytes.get_dword(VT + 888)
P("")
P("### D. vt+888 = %08X" % t888)
if 0x401000 <= t888 < 0x6C1000:
    dec(t888, "vt+888 速率设置器（1000,1000 千分制）", maxlen=5000)

ida_auto.auto_wait()
idc.qexit(0)
