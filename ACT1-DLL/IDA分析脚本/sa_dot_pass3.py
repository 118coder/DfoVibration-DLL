# sa_dot_pass3.py - Pass3: 上游调度 sub_4D10F0 + 3 call-sites 寄存器上下文 + hook 入口独占性
import idaapi, idautils, ida_bytes, ida_funcs, ida_hexrays, ida_lines, idc, ida_name, re

OUT = r"E:\LX\DfoVibration_OLD\数据分析结果\sa_dot_pass3_result.txt"
f = open(OUT, 'w', encoding='utf-8', errors='replace')
def W(*a):
    f.write(' '.join(str(x) for x in a) + '\n')
def dline(ea):
    try:
        return str(ida_lines.generate_disasm_line(ea, 0)).strip()
    except Exception:
        return ''
def hexbytes(ea, n):
    return ' '.join('%02X' % b for b in ida_bytes.get_bytes(ea, n))
def funcname(ea):
    if not ea: return '?'
    n = ida_name.get_name(ea) if ida_name else None
    if n: return n
    fu = ida_funcs.get_func(ea)
    return 'sub_%X' % fu.start_ea if fu else 'loc_%X' % ea
def fstart(ea):
    fu = ida_funcs.get_func(ea)
    return fu.start_ea if fu else None
def decompile(ea, maxlines=300):
    try:
        fu = ida_funcs.get_func(ea)
        cf = ida_hexrays.decompile(fu)
        txt = str(cf)
        L = txt.split('\n')
        if len(L) > maxlines:
            return '\n'.join(L[:maxlines]) + '\n  ...(%d more)' % (len(L)-maxlines)
        return txt
    except Exception as e:
        return 'ERR %s' % e

SEP = '=' * 92
W(SEP); W('sa_dot_pass3 - 上游 sub_4D10F0 (3 sibling 唯一调用者)'); W(SEP)

# [0] 先 dump 三个候选的精确 构建标志 区段 (OR 20h 及周围)
W('')
W('[0] 三候选 构建标志/B75A14 区段 (raw disasm):')
for ea, tag in [(0x4CF1E0,'CF1E0'),(0x4CF6B0,'CF6B0'),(0x4D0960,'D0960')]:
    fu = ida_funcs.get_func(ea)
    W('  -- %s @0x%X..0x%X --' % (tag, fu.start_ea, fu.end_ea))
    e = fu.start_ea
    while e < fu.end_ea:
        ds = dline(e)
        if 'B75A14' in ds or ', 20h' in ds or '3E4' in ds or (', 2]' in ds and 'or' in ds.lower()) or 'setn' in ds or 'setg' in ds or '0 20h' in ds:
            W('    @0x%08X  %s' % (e, ds))
        e = idc.next_head(e, fu.end_ea)
        if e == idaapi.BADADDR or e == 0: break

# [1] sub_4D10F0 完整反编译 + 头字节
W('')
W('[1] sub_4D10F0 @0x4D10F0:')
fu = ida_funcs.get_func(0x4D10F0)
W('  range 0x%X..0x%X  flags=0x%X' % (fu.start_ea, fu.end_ea, fu.flags))
W('  bytes head(12): %s' % hexbytes(0x4D10F0, 12))
W('  CALLERS of 4D10F0:')
for x in idautils.XrefsTo(0x4D10F0, 0):
    W('    0x%08X in %s  %s' % (x.frm, funcname(fstart(x.frm)), dline(x.frm)))
W('')
W('  DECOMPILE:')
W(decompile(0x4D10F0))

# [2] 三个 call-site 上下文 (call 前寄存器: 谁在 ecx/ebx/edi)
W('')
W('[2] 3 call-sites 上下文 (寄存器):')
for cst in [0x4D1139, 0x4D115D, 0x4D1169]:
    W('  -- call site 0x%08X  %s' % (cst, dline(cst)))
    ctx = []
    p = cst
    for i in range(18):
        p = idc.prev_head(p, 0x400000)
        if p <= 0x400000: break
        ctx.insert(0, dline(p))
    for x in ctx:
        W('      %s' % x)

# [3] 判断 a1@ecx 在 4D10F0 是什么 (谁调用, 全局?)
W('')
W('[3] 是否每场景每tick调用一次 / 对玩家唯一? sub_4D10F0 调用者全链 (最多列出)')
seen = set()
def walk(ea, depth):
    if depth > 4: return
    for x in idautils.XrefsTo(ea, 0):
        fs = fstart(x.frm)
        key = fs if fs else x.frm
        if key in seen: continue
        seen.add(key)
        W('    %s0x%08X in %s  %s' % ('  '*depth, x.frm, funcname(fs), dline(x.frm)))
        if fs: walk(fs, depth+1)
walk(0x4D10F0, 0)

# [4] B75A14 与 +3E4 归属判定复核 (玩家对象?)
W('')
W('[4] 复核 B75A14: 玩家场景/CNUser 判定 (from prior summary: *(obj+3E4)==B75A14)')
W('    B75A14 只读引用总数: %d' % len(list(idautils.XrefsTo(0xB75A14, 0))))
W('    各候选入口是否可直接判定: 入口需要 a1@ecx, +30h 即 a1[12] 场景. 见结论。')

W('')
W(SEP); W('[Z] DONE'); f.close()
print('OUT_WRITTEN:', OUT)
idc.qexit(0)
