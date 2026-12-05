# sa_dot_pass2.py - Pass2: decompile & pin 3 DOT candidates
#   sub_4CF1E0@0x4CF1E0 / sub_4CF6B0@0x4CF6B0 / sub_4D0960@0x4D0960
# Run: idat.exe -A -S"<this>" -L"<log>" <copy.i64>
import idaapi, idautils, ida_bytes, ida_funcs, ida_hexrays, ida_lines, idc, ida_name, re

OUT = r"E:\LX\DfoVibration_OLD\数据分析结果\sa_dot_pass2_anchor_result.txt"
f = open(OUT, 'w', encoding='utf-8', errors='replace')
def W(*a):
    f.write(' '.join(str(x) for x in a) + '\n')

def funcname(ea):
    fu = ida_funcs.get_func(ea)
    n = ida_name.get_name(ea) if ida_name else None
    if not n and fu:
        n = 'sub_%X' % fu.start_ea
    return n or '?'

def dline(ea):
    try:
        return str(ida_lines.generate_disasm_line(ea, 0)).strip()
    except Exception:
        return ''

def hexbytes(ea, n):
    return ' '.join('%02X' % b for b in ida_bytes.get_bytes(ea, n))

def fstart(ea):
    fu = ida_funcs.get_func(ea)
    return fu.start_ea if fu else None

def decompile(ea, maxlines=None):
    try:
        fu = ida_funcs.get_func(ea)
        if not fu: return None
        cf = ida_hexrays.decompile(fu)
        if not cf: return None
        txt = str(cf)
        if maxlines:
            L = txt.split('\n')
            if len(L) > maxlines:
                return '\n'.join(L[:maxlines]) + '\n  ...(%d more lines)' % (len(L)-maxlines)
        return txt
    except Exception as e:
        return 'DECOMPILE ERR %s' % e

def full_disasm(ea, maxlines=400):
    fu = ida_funcs.get_func(ea)
    if not fu: return ''
    out = []
    e = fu.start_ea
    while e < fu.end_ea:
        ds = dline(e)
        if ds:
            out.append('0x%08X  %s' % (e, ds))
            if len(out) >= maxlines: break
        e = idc.next_head(e, fu.end_ea)
        if e == idaapi.BADADDR or e == 0: break
    return '\n'.join(out)

# Locate "构建标志" instructions: lines containing ", 20h" OR+ and B75A14 compare & 3E4h
def find_pattern_lines(disasm_text, patterns):
    hits = []
    for ln in disasm_text.split('\n'):
        if not ln: continue
        ea_s = ln.split('  ')[0]
        ea = int(ea_s, 16)
        body = ln
        for p in patterns:
            if p in body:
                hits.append((ea, body))
                break
    return hits

CAND = [0x4CF1E0, 0x4CF6B0, 0x4D0960]
SEP = '=' * 92
W(SEP); W('sa_dot_pass2_anchor_result - DOT 3 candidates decompile & hook 判定'); W(SEP)

for ea in CAND:
    W('')
    W(SEP)
    W('#### CANDIDATE 0x%X %s' % (ea, funcname(ea)))
    W(SEP)
    fu = ida_funcs.get_func(ea)
    W('[0] func range: 0x%X .. 0x%X  flags=0x%X' % (fu.start_ea, fu.end_ea, fu.flags if fu else -1))
    W('[0] bytes head (12): %s' % hexbytes(ea, 12))
    W('')
    W('[1] CALLERS (XrefsTo):')
    for x in idautils.XrefsTo(ea, 0):
        frm = x.frm
        fs = fstart(frm)
        W('  0x%08X type=%d in %s  (%s)' % (frm, x.type, funcname(fs) if fs else '?', dline(frm)))
    W('')
    W('[2] FULL DECOMPILE:')
    W(decompile(ea) or 'NONE')
    W('')
    W('[3] FULL DISASM (@offset, 关键行):')
    dis = full_disasm(ea)
    # print only lines with markers + all branch targets context
    marks = ['3E4', 'B75A14', '20h', '1828', 'call', 'jmp', 'cmp', 'test', 'or ', '| 2', ' 2]']
    all_lines = dis.split('\n')
    for ln in all_lines:
        if any(m in ln for m in marks):
            W('  ' + ln)
    W('')
    W('[4] 构建标志/归属 特征行扫描:')
    hits = find_pattern_lines(dis, ['B75A14', ', 20h', 'or ', '1828', '3E4'])
    for ea2, body in hits:
        W('  0x%08X  %s' % (ea2, body))
    W('')
    W('[5] 建筑/可破坏物/环境引用 (poison/burn 常含 poison-floor 环境对象):')
    dec = decompile(ea) or ''
    for ln in dec.split('\n'):
        if re.search(r'Poison|Floor|Activ|trap|Trap|bld|Bld|destruct|Destruct|build|Build|Mine|mine|Spout', ln):
            W('  | %s' % ln.strip())
    W('')

W('')
W(SEP)
W('#### CONTEXT: sub_4748D0 family & sub_78EE00 关系 (上游/兄弟)')
W(SEP)
# Xrefs to the two "brothers" we already know from summary
for tgt, label in [(0x470ED0, 'sub_470ED0 攻击飘字(所有攻击必经)'),
                   (0x4748D0, 'sub_4748D0 家族入口'),
                   (0x78EE00, 'sub_78EE00 事件级汇总'),
                   (0x4CF1E0, 'sub_4CF1E0'),
                   (0x4CF6B0, 'sub_4CF6B0'),
                   (0x4D0960, 'sub_4D0960')]:
    xs = list(idautils.XrefsTo(tgt, 0))
    W('')
    W('[callers of 0x%X %s] n=%d' % (tgt, label, len(xs)))
    for x in xs[:30]:
        fs = fstart(x.frm)
        W('  0x%08X in %s  %s' % (x.frm, funcname(fs) if fs else '?', dline(x.frm)))

# Cross-check: 3 candidates each reference the other two or 4CFB60?
W('')
W('[who calls 4CFB60 (poison-loop) and each CAND inside other CANDs]')
for tgt in [0x4CFB60]:
    for x in idautils.XrefsTo(tgt, 0):
        fs = fstart(x.frm)
        W('  0x%08X in %s  %s' % (x.frm, funcname(fs) if fs else '?', dline(x.frm)))

W('')
W('[B75A14 全局: 是否 == 玩家对象指针, 及在 3 CAND 内比较点]')
for tgt in [0xB75A14]:
    for x in idautils.XrefsTo(tgt, 0):
        W('  0x%08X in %s  %s' % (x.frm, funcname(fstart(x.frm)) or '?', dline(x.frm)))

W('')
W(SEP); W('[Z] DONE'); f.close()
print('OUT_WRITTEN:', OUT)
idc.qexit(0)
