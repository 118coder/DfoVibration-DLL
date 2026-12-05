# -*- coding: utf-8 -*-
# 15_sa_combo_big2: 补充验证 —— Combo.img 邻域字符串 / 注册上下文 / 伤害字体候选
import os, re
import ida_bytes, ida_ida, idautils, ida_funcs, idc, ida_segment

OUT = os.environ.get('SA_OUT2', r'E:\LX\DfoVibration_OLD\数据分析结果\sa_combo_big2_result.txt')
lines = []
def log(s): lines.append(str(s))

SUB_42DCB0 = 0x42DCB0
SUB_8E7DD0 = 0x8E7DD0
COMBO_STR = 0x999F3C
COMBO_PUSH = 0x42DF16

# ---------- A. Combo.img 邻域字符串 (0x999D00..0x99A100) ----------
log('='*78)
log('[A] Combo.img 字符串@0x%08X 邻域 (±0x200) Strings() 列表:' % COMBO_STR)
for s in idautils.Strings():
    d = s.ea - COMBO_STR
    if -0x200 <= d <= 0x200:
        log('  %+6d 0x%08X len=%3d %s' % (d, s.ea, len(str(s)), str(s)[:110]))
log('  (共列出邻域字符串; 检查是否含 Combo_big / 伤害字体候选)')

# ---------- B. 提交顺序: sub_42DCB0 中 0x42DE80..0x42DF40 指令流 ----------
log('='*78)
log('[B] sub_42DCB0 内 Combo.img 注册上下文指令流 (0x42DE80..0x42DF40):')
for ea in sorted(idautils.FuncItems(SUB_42DCB0)):
    if 0x42DE80 <= ea <= 0x42DF40:
        mnem = idc.print_insn_mnem(ea)
        op0 = idc.get_operand_value(ea, 0)
        disp = ''
        if op0:
            disp = ' 0x%X' % op0
        log('  0x%08X: %s%s' % (ea, mnem, disp))

# ---------- C. sub_42DCB0 全函数内 sub_8E7C70/8E3E20 调用位置(带立即数上下文) ----------
log('='*78)
log('[C] sub_42DCB0 内所有 sub_8E7C70 / sub_8E3E20 调用 (立即数 = push 序列):')
items = sorted(idautils.FuncItems(SUB_42DCB0))
last_pushes = []
for ea in items:
    mnem = idc.print_insn_mnem(ea)
    if mnem == 'push':
        last_pushes.append(idc.get_operand_value(ea, 0))
    elif mnem == 'call':
        tgt = idc.get_operand_value(ea, 0)
        if tgt in (0x8E7C70, 0x8E3E20):
            log('  0x%08X call sub_%X ; 最近 push 序列: %s' % (ea, tgt,
                ', '.join('0x%X' % v for v in last_pushes[-3:]) if last_pushes else '无'))

# ---------- D. 伤害字体候选字符串 (含 Damage/Dmg/Hit/Number/Num 的 img 路径) ----------
log('='*78)
log('[D] 全库字符串中含 Damage/Dmg/Hit/Number/Num/Score 且以 .img/.ani 结尾的候选:')
pat = re.compile(r'(Damage|Dmg|Hit|Number|Num|Score|Combo)', re.IGNORECASE)
cnt = 0
for s in idautils.Strings():
    ss = str(s)
    if pat.search(ss) and (ss.rstrip('\0').endswith('.img') or ss.rstrip('\0').endswith('.ani')):
        cnt += 1
        if cnt <= 60:
            log('  0x%08X %s' % (s.ea, ss[:120]))
log('  (共 %d 条, 显示前 60)' % cnt)

# ---------- E. 字符串表 0x999000..0x99A600 全量快照 (粗看同区注册串) ----------
log('='*78)
log('[E] 0x999000..0x99A600 区间全部字符串 (sub_42DCB0 注册表主要区):')
n = 0
for s in idautils.Strings():
    if 0x999000 <= s.ea <= 0x99A600:
        n += 1
        log('  0x%08X %s' % (s.ea, str(s)[:100]))
log('  (共 %d 条)' % n)

try:
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    print('WROTE %s (%d lines)' % (OUT, len(lines)))
except Exception as e:
    print('WRITE FAIL: %r' % e)
    print('\n'.join(lines))
idc.qexit(0)