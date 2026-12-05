# 22b_sa_font_src2.py - 第二轮: 玩家对象写入点 / 受击链 / 伤害数字候选
import idaapi, idautils, ida_bytes, ida_ua, ida_funcs, ida_hexrays, idc, ida_name, re

OUT = r"E:\LX\DfoVibration_OLD\数据分析结果\sa_font_src2_result.txt"
f = open(OUT, 'w', encoding='utf-8', errors='replace')

def W(*a):
    f.write(' '.join(str(x) for x in a) + '\n')

def dec(ea):
    try:
        return str(ida_hexrays.decompile(ea))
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

def prev(ea, n=8):
    out = []
    look = ea
    for _ in range(n):
        try:
            p = idc.prev_head(look)
        except Exception:
            break
        if p == idc.BADADDR: break
        out.insert(0, '0x%08X: %s' % (p, idc.GetDisasm(p)))
        look = p
    return out

SEP = '=' * 90

# ---------- [G] B75A14 / BF163C 取址型引用 (lea/push offset/mov reg, offset) ----------
for gaddr, gname in [(0xB75A14, 'dword_B75A14'), (0xBF163C, 'dword_BF163C')]:
    W(SEP); W('[G] %s 取址型引用 (可能写入入口 out-param)' % gname)
    seen = {}
    for x in idautils.XrefsTo(gaddr):
        mn = ida_ua.print_insn_mnem(x.frm) or '?'
        seen.setdefault(mn, []).append(x.frm)
    W('mnenomic counts: %s' % {k: len(v) for k, v in sorted(seen.items(), key=lambda kv: -len(kv[1]))})
    W('')
    # address-taking: lea/push/mov with 'offset' style - check any instruction whose disasm contains the name and is a source-addr
    for x in idautils.XrefsTo(gaddr):
        d = idc.GetDisasm(x.frm)
        if ('lea' in d.lower() or 'offset' in d.lower() or 'push' in d.lower()) and gname in d:
            fs = func_start(x.frm)
            W('addr-take @0x%X func=%s  :: %s' % (x.frm, funcname(fs) if fs else 'NONE', d))
    W('')

# ---------- [H] sub_483F50 调用者 ----------
W(SEP); W('[H] sub_483F50 (受击处理) 的调用者')
callers = {}
for x in idautils.XrefsTo(0x483F50):
    fs = func_start(x.frm)
    callers.setdefault(fs, []).append(x.frm)
    W('  call @0x%X func=%s  prev: %s' % (x.frm, funcname(fs) if fs else 'NONE', ' | '.join(prev(x.frm, 4))))
for fs in sorted(k for k in callers if k):
    foo = ida_funcs.get_func(fs)
    if foo and (foo.end_ea - foo.start_ea) <= 0x3000:
        W('-' * 70)
        W('[H2] caller 反编译: %s @ 0x%X size=%X' % (funcname(fs), fs, foo.end_ea - foo.start_ea))
        W(dec(fs))
        W('')

# ---------- [I] sub_47F660 (受击特效/伤害数字候选) ----------
W(SEP); W('[I] sub_47F660 完整反编译')
W(dec(0x47F660))
W('')
W('[I2] sub_47F660 调用者:')
for x in idautils.XrefsTo(0x47F660):
    fs = func_start(x.frm)
    W('  call @0x%X func=%s' % (x.frm, funcname(fs) if fs else 'NONE'))

# ---------- [J] dword_B5ED24 引用者 ----------
W(SEP); W('[J] dword_B5ED24 (被击累计伤害?) 引用者')
for x in idautils.XrefsTo(0xB5ED24):
    fs = func_start(x.frm)
    W('  ref @0x%X func=%s  :: %s' % (x.frm, funcname(fs) if fs else 'NONE', idc.GetDisasm(x.frm)))

# ---------- [K] 伤害倍率浮点常量区 ----------
W(SEP); W('[K] 浮点常量 0x99C33C/0x99C340/0x9998B4 与邻居')
import struct
for base, name in [(0x99C300, 'flt_99C3xx'), (0x999880, 'flt_9998xx')]:
    W('-- %s --' % name)
    for off in range(0, 0x60, 4):
        ea = base + off
        raw = ida_bytes.get_wide_dword(ea)
        try:
            fl = struct.unpack('<f', bytes([raw & 0xFF, (raw >> 8) & 0xFF, (raw >> 16) & 0xFF, (raw >> 24) & 0xFF]))[0]
        except Exception:
            fl = 0.0
        W('  0x%08X  %08X  float=%g  int=%d' % (ea, raw, fl, raw))
W('')
W('[K2] flt_99C33C / flt_99C340 引用者 (暴击/倍率?)')
for ea in [0x99C33C, 0x99C340, 0x9998B4]:
    W('-- 0x%X xrefs --' % ea)
    for x in idautils.XrefsTo(ea):
        fs = func_start(x.frm)
        W('  ref @0x%X func=%s  :: %s' % (x.frm, funcname(fs) if fs else 'NONE', idc.GetDisasm(x.frm)))

# ---------- [M] sub_8E4150 / sub_6071F0 / sub_8F3F60 ----------
for ea, name in [(0x8E4150, 'sub_8E4150 (取图帧)'), (0x6071F0, 'sub_6071F0 (grenade grade)'), (0x8F3F60, 'sub_8F3F60 (time?)'), (0x47F660, 'sub_47F660')]:
    pass
W(SEP); W('[M] sub_8E4150 反编译 (取图帧)')
W(dec(0x8E4150))
W('')
W(SEP); W('[M2] sub_6071F0 反编译 (grenade grade)')
W(dec(0x6071F0))

# ---------- [N] sub_4E6DA0 的 this 来源: [obj+0E4]->[+0F4] 是谁 ----------
#   由 0x4810E2/0x4847B5/0x4AA4A9: ecx = [[esi+0E4h]+0F4h]  → 补: 这些是玩家对象的 UI 播报层
W(SEP); W('[N] 结论注记: sub_4E6DA0 this = *(*obj+0xE4)+0xF4, 3 个调用点一致')

# ---------- [O] dword_BF1648 语义抽样 ----------
W(SEP); W('[O] dword_BF1648 引用抽样 (绘制上下文/UI根?)')
cnt = 0
for x in idautils.XrefsTo(0xBF1648):
    fs = func_start(x.frm)
    W('  ref @0x%X func=%s  :: %s' % (x.frm, funcname(fs) if fs else 'NONE', idc.GetDisasm(x.frm)))
    cnt += 1
    if cnt > 60:
        W('  ... (截断)')
        break

W(SEP); W('[Z] DONE')
f.close()
print('OUT_WRITTEN:', OUT)
idc.qexit(0)