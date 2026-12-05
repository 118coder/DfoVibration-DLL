# 22e_sa_font_src5.py - 第五轮: CNRDNumberObject 创建者(伤害数字飘字生成) + 渲染循环
import idaapi, idautils, ida_bytes, ida_funcs, ida_hexrays, idc, ida_name

OUT = r"E:\LX\DfoVibration_OLD\数据分析结果\sa_font_src5_result.txt"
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

# ---------- [F5] CNRDNumberObject 创建者 ----------
W(SEP); W('[F5] sub_470B90 (CNRDNumberObject 构造) 调用者 = 伤害数字生成点')
callers = {}
for x in idautils.XrefsTo(0x470B90):
    fs = func_start(x.frm)
    callers.setdefault(fs, []).append(x.frm)
for fs, xs in sorted(callers.items()):
    W('  call @%s func=%s' % (', '.join('0x%X' % a for a in xs), funcname(fs) if fs else 'NONE'))
    for a in xs[:3]:
        W('     prev: %s' % ' | '.join(prev(a, 5)))
W('')
for fs in sorted(k for k in callers if k):
    foo = ida_funcs.get_func(fs)
    if foo and (foo.end_ea - foo.start_ea) <= 0x1000:
        W('-' * 70)
        W('[F5-2] caller 反编译: %s @ 0x%X size=%X' % (funcname(fs), fs, foo.end_ea - foo.start_ea))
        W(dec(fs))
        W('')

# ---------- [G5] 数字缓存 dword_B5EF50 系使用者 ----------
W(SEP); W('[G5] dword_B5EF50 / B5EFE4 / B5EFE8 / B5EFEC 引用 (数字图集缓存)')
for ea, nm in [(0xB5EF50, 'dword_B5EF50'), (0xB5EFE4, 'dword_B5EFE4'), (0xB5EFE8, 'dword_B5EFE8'), (0xB5EFEC, 'dword_B5EFEC')]:
    W('-- %s @ 0x%X --' % (nm, ea))
    seen = {}
    for x in idautils.XrefsTo(ea):
        fs = func_start(x.frm)
        seen.setdefault(fs if fs else 0, []).append(x.frm)
    for fs, xs in list(seen.items())[:20]:
        W('  func=%s  refs=%s' % (funcname(fs) if fs else 'NONE', ', '.join('0x%X' % a for a in xs[:4])))

# ---------- [H5] sub_470A40 / sub_46DDE0 (伤害率文本对象?) ----------
for ea, nm in [(0x470A40, 'sub_470A40 (伤害率文字对象?)'), (0x46DDE0, 'sub_46DDE0 (hit ani 装载)')]:
    W(SEP); W('[H5] %s 反编译' % nm)
    W(dec(ea, 1500))
    W('')

# ---------- [I5] 伤害数字渲染循环 ----------
W(SEP); W('[I5] CNRDNumberObject vftable 位置与 vtable 引用 (渲染/更新入点)')
# find vftable of CNRDNumberObject: written in sub_470B90 *this = &CNRDNumberObject::`vftable'
W('[I5-1] D 段搜字符串 CNRDNumberObject (RTTI) 与 xref:')
for s in idautils.Strings():
    ss = str(s)
    if 'CNRDNumberObject' in ss or 'NumberObject' in ss:
        W('  str@0x%X %r xrefs=%d' % (s.ea, ss, len(list(idautils.XrefsTo(s.ea)))))
# vtable addr = the "&CNRDNumberObject::`vftable'" - locate DWORD in code referencing it
W('[I5-2] sub_470B90 开头指令 (找 vftable 地址):')
for l in prev(0x470B90, 12):
    W('   %s' % l)
W('   0x00470B90: %s' % idc.GetDisasm(0x470B90))

W(SEP); W('[Z] DONE')
f.close()
print('OUT_WRITTEN:', OUT)
idc.qexit(0)