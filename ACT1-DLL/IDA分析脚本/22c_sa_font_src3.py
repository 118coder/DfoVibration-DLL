# 22c_sa_font_src3.py - 第三轮: B75A14 写入点字节扫描 / 玩家对象创建 / BF163C 初始化 / 特效加载
import idaapi, idautils, ida_bytes, ida_ua, ida_funcs, ida_hexrays, idc, ida_name, ida_segment, struct

OUT = r"E:\LX\DfoVibration_OLD\数据分析结果\sa_font_src3_result.txt"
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

SEP = '=' * 90

# ---------- [P] B75A14 / BF163C 原始字节写指令扫描 ----------
for gaddr, gname in [(0xB75A14, 'B75A14'), (0xBF163C, 'BF163C')]:
    W(SEP); W('[P] %s 写指令原始字节扫描' % gname)
    addr_bytes = struct.pack('<I', gaddr)
    hits = []
    # scan all executable segments
    for seg in idautils.Segments():
        s = ida_segment.getseg(seg)
        if s is None: continue
        perm = s.perm
        if not (perm & ida_segment.SEGPERM_EXEC): continue
        size = s.end_ea - s.start_ea
        data = ida_bytes.get_bytes(s.start_ea, size)
        if not data: continue
        # patterns: C7 05 <addr> imm32 ; 89 0D/15/1D/35/3D <addr> ; A3 <addr> (mov [imm],eax)
        for m, name in [(b'\xC7\x05', 'mov dword[imm],imm32'), (b'\x89\x0D', 'mov [imm],ecx'), (b'\x89\x15', 'mov [imm],edx'), (b'\x89\x1D', 'mov [imm],ebx'), (b'\x89\x35', 'mov [imm],esi'), (b'\x89\x3D', 'mov [imm],edi'), (b'\xA3', 'mov [imm],eax')]:
            pos = 0
            while True:
                i = data.find(m + addr_bytes, pos)
                if i < 0: break
                ea = s.start_ea + i
                hits.append((ea, name))
                pos = i + 1
    W('write hits (直接 mov [指向全局]): %d' % len(hits))
    for ea, nm in hits:
        fs = func_start(ea)
        W('  @0x%X %-24s func=%s  :: ' % (ea, nm, funcname(fs) if fs else 'NONE') + idc.GetDisasm(ea))
        # prev 3 + next 3
        for p in range(3):
            try:
                e = idc.prev_head(ea)
                if e == idc.BADADDR: break
                W('      prev 0x%X: %s' % (e, idc.GetDisasm(e)))
                ea = e
            except Exception:
                break
    W('')

# ---------- [Q] sub_4E3900 (主循环玩家对象 attach) ----------
W(SEP); W('[Q] sub_4E3900 反编译 (主循环 attach 玩家对象)' )
W(dec(0x4E3900))
W('')
W('[Q2] sub_4E3900 调用者:')
for x in idautils.XrefsTo(0x4E3900):
    fs = func_start(x.frm)
    W('  ref @0x%X func=%s  :: %s' % (x.frm, funcname(fs) if fs else 'NONE', idc.GetDisasm(x.frm)))

# ---------- [R] BF163C 初始化: sub_40AD00 / sub_40B630 ----------
for ea, nm in [(0x40AD00, 'sub_40AD00'), (0x40B630, 'sub_40B630')]:
    W(SEP); W('[R] %s 反编译 (push offset dword_BF163C)' % nm)
    W(dec(ea))
    W('')
W('[R2] push offset dword_BF163C @0x40AD62 上下文:')
ea = 0x40AD62
for p in range(6):
    e = idc.prev_head(ea)
    if e == idc.BADADDR: break
    W('  prev 0x%X: %s' % (e, idc.GetDisasm(e)))
    ea = e
W('  @0x40AD62: %s' % idc.GetDisasm(0x40AD62))
W('  next: %s' % idc.GetDisasm(idc.next_head(0x40AD62, 0x40B000)))

# ---------- [S] sub_4A1B50 调用者 / 玩家受击入口上游 ----------
W(SEP); W('[S] sub_4A1B50 (玩家受击入口?) 调用者:')
for x in idautils.XrefsTo(0x4A1B50):
    fs = func_start(x.frm)
    W('  ref @0x%X func=%s  :: %s' % (x.frm, funcname(fs) if fs else 'NONE', idc.GetDisasm(x.frm)))

# ---------- [T] dword_B5ED28 (被击次数) / dword_B5ED20 邻域 ----------
W(SEP); W('[T] dword_B5ED28 引用者:')
for x in idautils.XrefsTo(0xB5ED28):
    fs = func_start(x.frm)
    W('  ref @0x%X func=%s  :: %s' % (x.frm, funcname(fs) if fs else 'NONE', idc.GetDisasm(x.frm)))
W('')
W('[T2] B5ED20/B5ED24/B5ED28 邻居:')
for off in range(-0x20, 0x30, 4):
    ea = 0xB5ED24 + off
    W('  0x%08X %08X %s' % (ea, ida_bytes.get_wide_dword(ea), ida_name.get_name(ea) or ''))

# ---------- [U] sub_46DEA0 (OptionalDamageRateHuman 伤害率特效) ----------
W(SEP); W('[U] sub_46DEA0 反编译 (伤害率特效/OptionalDamageRateHuman)')
W(dec(0x46DEA0))

# ---------- [V] sub_46D8D0 与 aCommonCommonef_34 (受击特效?) ----------
W(SEP); W('[V] 受击相关特效串 0x99C34C 邻域 (aCommonCommonef_3x)')
for s in idautils.Strings():
    ss = str(s)
    if s.ea >= 0x99C340 and s.ea <= 0x99D400:
        W('  str@0x%X %r' % (s.ea, ss))

# ---------- [W] sub_4D2B00 (事件分发) ----------
W(SEP); W('[W] sub_4D2B00 反编译')
c = dec(0x4D2B00)
if len(c) > 4000:
    c = c[:4000] + '\n...(截断)'
W(c)
W('')
W('[W2] sub_4D2B00 调用者计数:')
cnt = 0
for x in idautils.XrefsTo(0x4D2B00):
    fs = func_start(x.frm)
    W('  ref @0x%X func=%s' % (x.frm, funcname(fs) if fs else 'NONE'))
    cnt += 1
W('total=%d' % cnt)

W(SEP); W('[Z] DONE')
f.close()
print('OUT_WRITTEN:', OUT)
idc.qexit(0)