# -*- coding: utf-8 -*-
# sa_combo_big: 定位 DNF OLD (LMA1S x86) 'Sprite/Common/Etc/Combo_big.img' 注册链
# 规则: 只读主库 -> 拷贝 sa_combo_big.i64 上运行; 脚本结尾 idc.qexit(0)
import os
import re
import ida_bytes, ida_ida, idautils, ida_funcs, idc, ida_segment, ida_name

OUT = os.environ.get('SA_OUT', r'E:\LX\DfoVibration_OLD\数据分析结果\sa_combo_big_result.txt')
lines = []

def log(s):
    lines.append(str(s))

# 关键常量
SUB_42DCB0  = 0x42DCB0   # UI 资源注册区函数
SUB_8E7DD0  = 0x8E7DD0   # 字符串注册/加载 (thiscall)
SUB_8E7C70  = 0x8E7C70   # UI 类型取元素 (this, idx)
SUB_8E3E20  = 0x8E3E20   # 设置 this[37] = idx
COMBO_IMG_STR  = 0x999F3C  # Combo.img 字符串 (已知)
COMBO_IMG_PUSH = 0x42DF16  # Combo.img 的 push 指令 (已知)

min_ea = ida_ida.inf_get_min_ea()
max_ea = ida_ida.inf_get_max_ea()
log('='*78)
log('# sa_combo_big 结果: min_ea=%08X max_ea=%08X' % (min_ea, max_ea))
log('='*78)

# ---------------- 1. Strings() 枚举 combo 相关 ----------------
VARIANTS = ['Combo_big','combo_big','COMBO_BIG','ComboBig','comboBig','COMBOBIG',
            'Combo_Big','COMB_BIG','Combo_big_','combo_big_','COMBO_BIG_']
log('\n[1] idautils.Strings() 命中 combo 变体:')
hits = []
for s in idautils.Strings():
    ss = str(s)
    low = ss
    for v in VARIANTS:
        if v in ss:
            hits.append((s.ea, ss))
            log('  str@0x%08X len=%d -> %s' % (s.ea, len(ss), ss[:100]))
            break
# 任何含 'ombo' 的也列出来(防漏, 如 ComboBig / omboBig)
log('\n[1b] Strings() 中含 o 组合并检查 (combo 任意拼写):')
combo_like = []
for s in idautils.Strings():
    ss = str(s)
    # 大小写不敏感找 combo
    if re.search(r'combo', ss, re.IGNORECASE):
        combo_like.append((s.ea, ss))
        log('  str@0x%08X len=%d -> %s' % (s.ea, len(ss), ss[:110]))
log('  (combo-like 共 %d 条)' % len(combo_like))

# ---------------- 2. 原始字节扫描 ----------------
log('\n[2] 原始字节扫描各段 (子串变体):')
needles = [b'Combo_big', b'combo_big', b'COMBO_BIG', b'ComboBig', b'comboBig',
           b'COMBOBIG', b'combo_big_', b'Combo_big_']
byte_hits = []
for seg in idautils.Segments():
    segobj = ida_segment.getseg(seg)
    segname = ida_segment.get_segm_name(segobj) if segobj else '?'
    segend = segobj.end_ea if segobj else seg
    size = segend - seg
    if size <= 0 or size > 0x2000000:
        continue
    data = ida_bytes.get_bytes(seg, size)
    if not data:
        continue
    for needle in needles:
        pos = 0
        n = 0
        while True:
            i = data.find(needle, pos)
            if i < 0:
                break
            ea = seg + i
            byte_hits.append((ea, needle.decode('latin1'), segname))
            n += 1
            pos = i + 1
log('  字节命中 %d 处:' % len(byte_hits))
for ea, ndl, segname in byte_hits[:60]:
    log('    byte-hit 0x%08X seg=%s needle=%s' % (ea, segname, ndl))
if len(byte_hits) > 60:
    log('    ... 其余 %d 条省略' % (len(byte_hits) - 60))

# 把字节命中合并到 hits (去重)
seen = set()
for ea, ss in hits:
    seen.add(ea)
for ea, ndl, segname in byte_hits:
    if ea not in seen:
        # 读取实际字符串
        b = ida_bytes.get_bytes(ea, 96) or b''
        s = b.split(b'\0')[0].decode('latin1', 'replace')
        hits.append((ea, s))
        seen.add(ea)

# ---------------- 3. Xrefs 与函数归属 ----------------
log('\n[3] 命中字符串的 Xrefs (xref -> 指令所在函数):')
targets = sorted(set(ea for ea, _ in hits))
ref_info = {}   # str_ea -> list of (xref_ea, func_start, func_name)
for ea in targets:
    log('  str@0x%08X' % ea)
    refs = []
    for x in idautils.XrefsTo(ea):
        f = ida_funcs.get_func(x.frm)
        fstart = f.start_ea if f else 0
        fname = idc.get_func_name(x.frm) or ''
        log('    xref 0x%08X  from 0x%08X  func=0x%08X %s' % (x.frm, x.frm, fstart, fname))
        refs.append((x.frm, fstart, fname))
    if not refs:
        # 可能有 0 引用, 试读 data 引用者
        log('    (无指令 xref)')
    ref_info[ea] = refs

# ---------------- 4. sub_42DCB0 内注册序号与常量 ----------------
def call_counts_up_to(fstart, up_to):
    """统计 fstart..up_to 之间 call sub_8E7DD0 / sub_8E7C70 / sub_8E3E20 的次数,
       以及 up_to 前最近的 push 立即数"""
    n_dd0 = 0; n_c70 = 0; n_e20 = 0
    last_push_imm = None
    items = sorted(idautils.FuncItems(fstart))
    for ea in items:
        if ea > up_to:
            break
        mnem = idc.print_insn_mnem(ea)
        if mnem == 'push':
            v = idc.get_operand_value(ea, 0)
            last_push_imm = v
        elif mnem == 'call':
            tgt = idc.get_operand_value(ea, 0)
            if tgt == SUB_8E7DD0: n_dd0 += 1
            elif tgt == SUB_8E7C70: n_c70 += 1
            elif tgt == SUB_8E3E20: n_e20 += 1
    return n_dd0, n_c70, n_e20, last_push_imm

def dump_region(fstart, center, radius=0x60):
    """center 前后 radius 字节内的指令(助记符+操作数), 用于提取常量上下文"""
    items = sorted(idautils.FuncItems(fstart))
    sel = [ea for ea in items if center-0x40 <= ea <= center+0x40]
    out = []
    for ea in sel:
        mnem = idc.print_insn_mnem(ea)
        op0 = idc.get_operand_value(ea, 0)
        disp = ''
        if mnem in ('push','call','mov') and op0:
            disp = ' operand=0x%X' % op0
        out.append('    0x%08X: %s%s' % (ea, mnem, disp))
    return '\n'.join(out)

log('\n[4] 注册序号分析 (sub_42DCB0 内):')
# 先验证基线: Combo.img push @0x42DF16 前的 sub_8E7DD0 调用数
n = call_counts_up_to(SUB_42DCB0, COMBO_IMG_PUSH)
log('  [基线] Combo.img push@0x%08X 之前: sub_8E7DD0 调用=%d, sub_8E7C70=%d, sub_8E3E20=%d, 最近push=%s'
    % (COMBO_IMG_PUSH, n[0], n[1], n[2], ('0x%X' % n[3]) if n[3] else None))
log('  [基线] Combo.img 字符串@0x%08X 相邻注册: 其 push 之后紧跟的 call 是 sub_8E7DD0 (0x42DF1B)'
    % COMBO_IMG_STR)

for ea in sorted(targets):
    refs = ref_info.get(ea, [])
    log('  --- str@0x%08X ---' % ea)
    for (xref_ea, fstart, fname) in refs:
        if fstart == SUB_42DCB0:
            c = call_counts_up_to(SUB_42DCB0, xref_ea)
            log('    xref@0x%08X 在 sub_42DCB0 内: 至该指令前 sub_8E7DD0 调用数=%d (0-based -> 注册序号=%d), sub_8E7C70=%d, sub_8E3E20=%d, 最近push=' + 
                (('0x%X' % c[3]) if c[3] else 'None'))
            log('    上下文指令 (xref 前后 0x40):')
            log(dump_region(SUB_42DCB0, xref_ea))
        else:
            log('    xref@0x%08X 在 func@0x%08X (非 sub_42DCB0) — 独立引用' % (xref_ea, fstart))

# ---------------- 5. Combo.img 与 Combo_big 注册序号对比 ----------------
log('\n[5] Combo.img / Combo_big.img 注册序号对比:')
# Combo.img: push @ 0x42DF16, 其 call sub_8E7DD0 在 0x42DF1B
c_img = call_counts_up_to(SUB_42DCB0, 0x42DF1B)  # 到 call 为止
log('  Combo.img  : push@0x42DF16, call sub_8E7DD0@0x42DF1B -> 到 call 前 sub_8E7DD0 调用计数 = %d' % c_img[0])
for ea in sorted(targets):
    refs = ref_info.get(ea, [])
    for (xref_ea, fstart, fname) in refs:
        if fstart == SUB_42DCB0:
            c = call_counts_up_to(SUB_42DCB0, xref_ea)
            log('  %-20s str@0x%08X push@0x%08X -> 到 push 时 sub_8E7DD0 计数 = %d (含该 push 后的 call 即序号 %d)'
                % (str(ida_bytes.get_bytes(ea, 40) or b'').split('\x00')[0][:20], ea, xref_ea, c[0], c[0]+1))

# ---------------- 6. 相邻字符串 (Combo_big 后 100 字节 + 前 100 字节) ----------------
log('\n[6] 相邻字符串 (目标字符串 ±0x100 范围内, Strings() 枚举):')
for ea in sorted(targets):
    log('  --- str@0x%08X 邻域 ---' % ea)
    for s in idautils.Strings():
        d = s.ea - ea
        if -0x100 <= d <= 0x100:
            mark = ' <<<< 目标' if d == 0 else ''
            log('    0x%08X %+5d  %s%s' % (s.ea, d, str(s)[:90], mark))
    # 原始字节 dump: 目标后 100 字节
    raw = ida_bytes.get_bytes(ea, 140) or b''
    log('    原始字节 (目标起 140B, 十六进制):')
    for i in range(0, len(raw), 16):
        chunk = raw[i:i+16]
        hexs = ' '.join('%02X' % b for b in chunk)
        asc = ''.join(chr(b) if 32 <= b < 127 else '.' for b in chunk)
        log('      %08X: %-47s %s' % (ea+i, hexs, asc))

# ---------------- 7. 若 Combo_big 未注册: 检查 Combo 家族其他串 ----------------
log('\n[7] 综合: 找到的 combo 家族字符串与 xref 汇总:')
for ea in sorted(targets):
    refs = ref_info.get(ea, [])
    log('  str@0x%08X xrefs=%d' % (ea, len(refs)))

try:
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
        f.write('\n')
    print('WROTE %s (%d lines)' % (OUT, len(lines)))
except Exception as e:
    print('WRITE FAIL: %r' % e)
    print('\n'.join(lines))

idc.qexit(0)