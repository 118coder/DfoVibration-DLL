# 22f_sa_font_src6.py - 第六轮: 伤害数字生成器 sub_470ED0 的调用者=伤害显示决策点 + 数字图集装载
import idaapi, idautils, ida_bytes, ida_funcs, ida_hexrays, idc, ida_name

OUT = r"E:\LX\DfoVibration_OLD\数据分析结果\sa_font_src6_result.txt"
f = open(OUT, 'w', encoding='utf-8', errors='replace')

def W(*a):
    f.write(' '.join(str(x) for x in a) + '\n')

def dec(ea, cap=0):
    try:
        t = str(ida_hexrays.decompile(ea))
        if cap and len(t) > cap:
            t = t[:cap] + '\n...(截断)'
        return t
    except Exception as e:
        return 'DECOMPILE FAIL: %s' % e

def funcname(ea):
    n = ida_name.get_name(ea)
    if n: return n
    fu = ida_funcs.get_func(ea)
    return ('sub_%X' % fu.start_ea) if fu else ('loc_%X' % ea)

def func_start(ea):
    fu = ida_funcs.get_func(ea)
    return fu.start_ea if fu else None

def prev(ea, n=6):
    out = []
    look = ea
    for _ in range(n):
        p = idc.prev_head(look)
        if p == idc.BADADDR: break
        out.insert(0, '0x%08X: %s' % (p, idc.GetDisasm(p)))
        look = p
    return out

SEP = '=' * 90

# ---------- [F6] sub_470ED0 调用者 = 伤害数字显示决策 ----------
W(SEP); W('[F6] sub_470ED0 (伤害数字生成) 调用者' )
callers = {}
for x in idautils.XrefsTo(0x470ED0):
    fs = func_start(x.frm)
    callers.setdefault(fs, []).append(x.frm)
for fs, xs in sorted((k, v) for k, v in callers.items() if k):
    for a in xs:
        W('  call @0x%X func=%s  prev: %s' % (a, funcname(fs) if fs else 'NONE', ' | '.join(prev(a, 6))))
W('')
for fs in sorted(k for k in callers if k):
    foo = ida_funcs.get_func(fs)
    if foo and (foo.end_ea - foo.start_ea) <= 0x2000:
        W('-' * 70)
        W('[F6-2] caller 反编译: %s @ 0x%X size=%X' % (funcname(fs), fs, foo.end_ea - foo.start_ea))
        W(dec(fs))
        W('')

# ---------- [G6] sub_470AE0: 数字图集装载 ----------
W(SEP); W('[G6] sub_470AE0 反编译 (数字图集装载, a=5?)' )
W(dec(0x470AE0, 1600))
W('')
# 引用它的字符串常量 (反汇编中带 offset)
W('[G6-2] sub_470AE0 反汇编前 40 条:')
import ida_ua
foo = ida_funcs.get_func(0x470AE0)
if foo:
    ea = foo.start_ea
    n = 0
    while ea < foo.end_ea and n < 40:
        W('  0x%08X: %s' % (ea, idc.GetDisasm(ea)))
        ea = idc.next_head(ea, foo.end_ea)
        n += 1

W(SEP); W('[Z] DONE')
f.close()
print('OUT_WRITTEN:', OUT)
idc.qexit(0)