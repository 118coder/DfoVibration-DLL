# 22d_sa_font_src4.py - 第四轮: 暴击特效 / Damage.ani / B75A14 写入者 / 手雷渲染上游
import idaapi, idautils, ida_bytes, ida_funcs, ida_hexrays, idc, ida_name

OUT = r"E:\LX\DfoVibration_OLD\数据分析结果\sa_font_src4_result.txt"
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

def prev(ea, n=5):
    out = []
    look = ea
    for _ in range(n):
        p = idc.prev_head(look)
        if p == idc.BADADDR: break
        out.insert(0, '0x%08X: %s' % (p, idc.GetDisasm(p)))
        look = p
    return out

SEP = '=' * 90

# ---------- [A4] CriticalHit.ani / %sDamage.ani / 'Damage' 引用 ----------
for ea, label in [(0x99D1E8, 'CriticalHit.ani'), (0x9ADCC8, '%sDamage.ani'), (0x9AD2F8, "'Damage'"), (0x99E13C, "'on damage'")]:
    W(SEP); W('[A4] %s @ 0x%X 引用' % (label, ea))
    for x in idautils.XrefsTo(ea):
        fs = func_start(x.frm)
        W('  ref @0x%X func=%s  :: %s' % (x.frm, funcname(fs) if fs else 'NONE', idc.GetDisasm(x.frm)))
        W('     prev: %s' % ' | '.join(prev(x.frm, 4)))
    W('')

# ---------- [A5] 暴击: sub_46DEA0 内 %s/OptionalDamageRateHuman.ani 的位标志分支 ----------
# 已在上一轮 [U] 证实; A5: 找 CriticalHit 动画的装载函数
W(SEP); W('[A5] CriticalHit.ani 使用者反编译')
for x in idautils.XrefsTo(0x99D1E8):
    fs = func_start(x.frm)
    if fs:
        foo = ida_funcs.get_func(fs)
        if foo and (foo.end_ea - foo.start_ea) <= 0x1200:
            W('-' * 70)
            W('func %s @ 0x%X size=%X' % (funcname(fs), fs, foo.end_ea - foo.start_ea))
            W(dec(fs))
            W('')

# ---------- [B4] sub_4FD300 / sub_4FD880 (B75A14 写入者) ----------
for ea, nm in [(0x4FD300, 'sub_4FD300'), (0x4FD880, 'sub_4FD880')]:
    W(SEP); W('[B4] %s (B75A14 写入者) 反编译' % nm)
    W(dec(ea))
    W('')
    W('[B4-2] %s 的调用者:' % nm)
    for x in idautils.XrefsTo(ea):
        fs = func_start(x.frm)
        W('  ref @0x%X func=%s  :: %s | prev: %s' % (x.frm, funcname(fs) if fs else 'NONE', idc.GetDisasm(x.frm), ' | '.join(prev(x.frm, 3))))
    W('')

# ---------- [C4] sub_5F33C0 (手雷数字渲染) 调用者 ----------
W(SEP); W('[C4] sub_5F33C0 调用者 (手雷数字渲染上游)')
for x in idautils.XrefsTo(0x5F33C0):
    fs = func_start(x.frm)
    W('  ref @0x%X func=%s  :: %s | prev: %s' % (x.frm, funcname(fs) if fs else 'NONE', idc.GetDisasm(x.frm), ' | '.join(prev(x.frm, 4))))
    if fs:
        foo = ida_funcs.get_func(fs)
        if foo and (foo.end_ea - foo.start_ea) <= 0x800:
            W('-' * 70)
            W('func %s @ 0x%X size=%X' % (funcname(fs), fs, foo.end_ea - foo.start_ea))
            W(dec(fs))
            W('')

# ---------- [D4] sub_4668F0 / sub_466B50 (B5ED24/B5ED28 读取/重置) ----------
for ea, nm in [(0x4668F0, 'sub_4668F0 (读被击统计)'), (0x466B50, 'sub_466B50 (重置被击统计)')]:
    W(SEP); W('[D4] %s 反编译' % nm)
    W(dec(ea))
    W('')

# ---------- [E4] sub_5F6130 / sub_643720 / sub_60DEA0 (sub_4A1B50 上游: 被击判定) ----------
for ea, nm in [(0x5F6130, 'sub_5F6130'), (0x643720, 'sub_643720'), (0x60DEA0, 'sub_60DEA0')]:
    W(SEP); W('[E4] %s (受击上游) 反编译开头' % nm)
    t = dec(ea, 2600)
    W(t)
    W('')

W(SEP); W('[Z] DONE')
f.close()
print('OUT_WRITTEN:', OUT)
idc.qexit(0)