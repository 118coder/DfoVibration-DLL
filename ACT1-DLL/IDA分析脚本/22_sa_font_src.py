# 22_sa_font_src.py - 伤害飘字源头 + 玩家受击源 深挖 (Round 3)
# Run: idat.exe -A -S"<this>" -L"log" <copy.i64>
import idaapi, idautils, ida_bytes, ida_ua, ida_funcs, ida_hexrays, idc, ida_name, ida_segment, re

OUT = r"E:\LX\DfoVibration_OLD\数据分析结果\sa_font_src_result.txt"
f = open(OUT, 'w', encoding='utf-8', errors='replace')

def W(*a):
    f.write(' '.join(str(x) for x in a) + '\n')

def dec(ea):
    try:
        cf = ida_hexrays.decompile(ea)
        return str(cf)
    except Exception as e:
        return 'DECOMPILE FAIL: %s' % e

def funcname(ea):
    n = ida_name.get_name(ea)
    if n:
        return n
    fu = ida_funcs.get_func(ea)
    if fu:
        return 'sub_%X' % fu.start_ea
    return 'loc_%X' % ea

def func_start(ea):
    fu = ida_funcs.get_func(ea)
    return fu.start_ea if fu else None

def disasm_range(fs, fe, cap=0x800):
    out = []
    ea = fs
    while ea < fe and ea < fs + cap:
        try:
            out.append('0x%08X: %s' % (ea, idc.GetDisasm(ea)))
        except Exception:
            pass
        ea = idc.next_head(ea, fe)
    return out

SEP = '=' * 90

# ---------- [A] sub_5F2630 / sub_45CFF0 完整反编译 + 调用者 ----------
for label, ea in [('sub_5F2630', 0x5F2630), ('sub_45CFF0', 0x45CFF0)]:
    W(SEP); W('[A] %s @ 0x%X 完整反编译' % (label, ea)); W('-' * 80)
    W(dec(ea)); W('')
    W('[A-aside] 反汇编:')
    fu = ida_funcs.get_func(ea)
    if fu:
        for l in disasm_range(fu.start_ea, fu.end_ea):
            W('  %s' % l)
    W('')
    W('[A2] %s 的调用者 (XrefsTo):' % label)
    callers = {}
    for x in idautils.XrefsTo(ea):
        fs = func_start(x.frm)
        callers.setdefault(fs, []).append(x.frm)
    for fs, xs in sorted(callers.items()):
        W('   caller func=%s @0x%X  call_sites=%s' % (funcname(fs) if fs else 'NONE', fs if fs else 0, ', '.join('0x%X' % a for a in xs)))
    W('')
    # decompile caller functions (small ones fully)
    for fs in sorted(k for k in callers if k):
        if fs == ea:
            continue
        foo = ida_funcs.get_func(fs)
        fsize = (foo.end_ea - foo.start_ea) if foo else 0x1000
        if fsize <= 0x2000:
            W('-' * 70)
            W('[A3] caller 反编译: %s @ 0x%X (size=%X)' % (funcname(fs), fs, fsize))
            W(dec(fs))
            W('')

# ---------- [B] HK_* / ATTACK 字符串族 ----------
W(SEP); W('[B] 事件字符串族 (HK_*/ATTACK/HIT/CRIT) 与引用')
pat = re.compile(r'(HK_|ATTACK|HIT|CRIT|cri|Damage|damage)', re.I)
for s in idautils.Strings():
    ss = str(s)
    if pat.search(ss):
        xrs = list(idautils.XrefsTo(s.ea))
        line = 'str@0x%X %-40r xrefs=%d' % (s.ea, ss, len(xrs))
        for x in xrs[:15]:
            fs = func_start(x.frm)
            line += '\n      from 0x%X func=%s' % (x.frm, funcname(fs) if fs else 'NONE')
        W(line)

# ---------- [C] 全局写入点挖掘 (B75A14 / BF163C) ----------
WRITE_MN = {'mov','movzx','movsx','xchg','movnti','xor','or','and','add','sub','inc','dec','neg','not','imul','shl','shr','sar','rol','ror','stosd','stosw','stosb'}

def anal_global(gaddr, gname):
    W(SEP); W('[C] %s @ 0x%X' % (gname, gaddr))
    funcs = {}
    write_sites = []
    for x in idautils.XrefsTo(gaddr):
        fs = func_start(x.frm)
        is_w = False
        mn = ida_ua.print_insn_mnem(x.frm)
        if mn and mn.lower() in WRITE_MN:
            try:
                ok = ida_ua.decode_insn(x.frm)
                if ok:
                    op0 = ida_ua.insn.ops[0] if hasattr(ida_ua.insn, 'ops') else ida_ua.insn[0]
                    if op0.value == gaddr:
                        is_w = True
            except Exception:
                pass
        if is_w:
            write_sites.append(x.frm)
        funcs.setdefault(fs, []).append(x.frm)
    W('unique_funcs=%d  write_sites=%d  (total xrefs=%d)' % (len(funcs), len(write_sites), len(list(idautils.XrefsTo(gaddr)))))
    W('write_sites: %s' % ', '.join('0x%X' % a for a in sorted(write_sites)))
    W('')
    # top functions by xref count
    ranked = sorted(funcs.items(), key=lambda kv: -len(kv[1]))[:40]
    W('[C-rank] 引用最多的函数:')
    for fs, xs in ranked:
        W('   %-16s @0x%X  count=%d  first=%s' % (funcname(fs) if fs else 'NOFUNC', fs if fs else 0, len(xs), ', '.join('0x%X' % a for a in xs[:6])))
    W('')
    # decompile write-containing functions fully
    wf = {}
    for a in write_sites:
        fs = func_start(a)
        if fs:
            wf.setdefault(fs, []).append(a)
    W('[C-write] 写入者函数反编译 (n=%d):' % len(wf))
    for fs, xs in sorted(wf.items()):
        W('-' * 70)
        W('func %s @ 0x%X  write_sites=%s' % (funcname(fs), fs, ', '.join('0x%X' % a for a in xs)))
        W(dec(fs))
        W('')

anal_global(0xB75A14, 'dword_B75A14')
anal_global(0xBF163C, 'dword_BF163C')

# ---------- [D] sub_4E6DA0 调用点上下文 ----------
W(SEP); W('[D] sub_4E6DA0 (播报层) 调用点上下文 - 找 a2==3 (被击) 触发源')
for x in idautils.XrefsTo(0x4E6DA0):
    fs = func_start(x.frm)
    W('call_site 0x%X  func=%s @0x%X  prev_insns:' % (x.frm, funcname(fs) if fs else 'NONE', fs if fs else 0))
    # print 14 instructions before call (up to 0x60)
    ea = x.frm
    cnt = 0
    prev = []
    look = ea
    while look > ea - 0x60 and cnt < 16:
        try:
            p = idc.prev_head(look)
            if p == idc.BADADDR:
                break
            prev.insert(0, '0x%08X: %s' % (p, idc.GetDisasm(p)))
            look = p
            cnt += 1
        except Exception:
            break
    for l in prev:
        W('     %s' % l)
    W('     >> 0x%08X: %s' % (x.frm, idc.GetDisasm(x.frm)))
    if fs:
        W('     [caller 反编译, 供定位 a2==3 分发]')
        W(dec(fs))
    W('')

# ---------- [E] 玩家对象模式: *this+1591 == B75A14 / vtable+312 等 ----------
W(SEP); W('[E] B75A14 比较模式抽样 (== 玩家/当前对象?)')
for gaddr, gname in [(0xB75A14, 'dword_B75A14'), (0xBF163C, 'dword_BF163C')]:
    seen = set()
    for x in idautils.XrefsTo(gaddr):
        fs = func_start(x.frm)
        if fs is None or fs in seen or len(seen) >= 200:
            continue
        seen.add(fs)
        try:
            cf = ida_hexrays.decompile(fs)
            txt = str(cf)
        except Exception:
            continue
        for line in txt.splitlines():
            if gname in line and ('==' in line or '!=' in line or '=' in line):
                W('func %s @0x%X: %s' % (funcname(fs), fs, line.strip()))

# ---------- [F] 内存布局邻居 (B75A14 / BF163C ±0x140) ----------
for gaddr, gname in [(0xB75A14, 'B75A14'), (0xBF163C, 'BF163C')]:
    W(SEP); W('[F] %s 邻居 ±0x140' % gname)
    for off in range(-0x140, 0x141, 4):
        ea = gaddr + off
        v = ida_bytes.get_wide_dword(ea)
        n = ida_name.get_name(ea)
        W('  0x%08X  %+4X  %08X  %s' % (ea, off, v, n or ''))

W(SEP); W('[Z] DONE')
f.close()
print('OUT_WRITTEN:', OUT)
idc.qexit(0)