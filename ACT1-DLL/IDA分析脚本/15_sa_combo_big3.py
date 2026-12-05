# -*- coding: utf-8 -*-
# 15_sa_combo_big3: 伤害数字字体候选 xref + Combo.img 注册完整反汇编
import os, ida_bytes, ida_ida, idautils, ida_funcs, idc

OUT = os.environ.get('SA_OUT3', r'E:\LX\DfoVibration_OLD\数据分析结果\sa_combo_big3_result.txt')
lines = []
def log(s): lines.append(str(s))

CANDIDATES = {
    0x9FA900: '%sNumber-gray.img',
    0x9FA914: '%sNumber.img',
    0x99C4E8: 'Interface/mininumberset.img',
    0x99CD9C: '%s/OptionalDamageRateHuman.ani',
}

log('='*78)
log('[1] 伤害数字字体候选字符串 xref:')
for ea, name in CANDIDATES.items():
    log('  str@0x%08X %s:' % (ea, name))
    for x in idautils.XrefsTo(ea):
        f = ida_funcs.get_func(x.frm)
        fstart = f.start_ea if f else 0
        fname = idc.get_func_name(x.frm) or ''
        log('    xref 0x%08X func=0x%08X %s' % (x.frm, fstart, fname))
        # 前 3 条指令上下文
        items = sorted(idautils.FuncItems(fstart)) if f else []
        idx = items.index(x.frm) if x.frm in items else -1
        for j in range(max(0, idx-3), min(len(items), idx+1)):
            ea2 = items[j]
            log('        %08X: %s' % (ea2, idc.GetDisasm(ea2)))
    if not list(idautils.XrefsTo(ea)):
        log('    (无 xref)')

log('='*78)
log('[2] Combo.img 注册指令完整反汇编 (0x42DF08..0x42DF20):')
for ea in range(0x42DF08, 0x42DF20):
    if idc.is_loaded(ea) and idc.print_insn_mnem(ea):
        log('  0x%08X: %s' % (ea, idc.GetDisasm(ea)))

log('='*78)
log('[3] Combo.img 的 xref 复核:')
for x in idautils.XrefsTo(0x999F3C):
    f = ida_funcs.get_func(x.frm)
    log('  xref 0x%08X func=0x%08X %s' % (x.frm, f.start_ea if f else 0, idc.get_func_name(x.frm) or ''))

try:
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    print('WROTE %s (%d lines)' % (OUT, len(lines)))
except Exception as e:
    print('WRITE FAIL: %r' % e)
    print('\n'.join(lines))
idc.qexit(0)