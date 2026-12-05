# sa_dot_pass1.py - Pass1: string scan for DOT status-effect imgs + loaders
# Run: idat.exe -A -S"<this>" -L"log" <copy.i64>
import idaapi, idautils, ida_bytes, ida_funcs, ida_hexrays, ida_lines, idc, ida_name, re

OUT = r"E:\LX\DfoVibration_OLD\数据分析结果\sa_dot_pass1_result.txt"
f = open(OUT, 'w', encoding='utf-8', errors='replace')
def W(*a):
    f.write(' '.join(str(x) for x in a) + '\n')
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
def dline(ea):
    try:
        return str(ida_lines.generate_disasm_line(ea, 0)).strip()
    except Exception:
        return ''

SEP = '=' * 90
W(SEP); W('sa_dot_pass1 - DOT\u72b6\u6001\u6548\u679c img \u5b57\u7b26\u4e32\u626b\u63cf + \u52a0\u8f7d\u51fd\u6570'); W(SEP)
W('')

# ---- [1] 全文搜索 activestatus / burndamage / bleedingbubble / poison 字符串 ----
W('---- [1] String search: activestatus | burndamage | bleedingbubble | poison | DOT keywords ----')
pats = [r'activestatus', r'burndamage', r'bleeding', r'poison', r'burn', r'Bleed', r'Burn',
        r'bleed', r'burn_damage', r'active_status', r'burnDamage', r'bleedingbubble']
seen_str = set()
for s in idautils.Strings():
    ss = str(s)
    for p in pats:
        if re.search(p, ss, re.I):
            if (s.ea, ss) in seen_str:
                break
            seen_str.add((s.ea, ss))
            xrs = list(idautils.XrefsTo(s.ea))
            W('str@0x%X "%s" xrefs=%d funcs=%d' % (s.ea, ss, len(xrs), len(set(func_start(x.frm) for x in xrs))))
            byfunc = {}
            for x in xrs:
                byfunc.setdefault(func_start(x.frm), []).append(x.frm)
            for fs, xs in sorted(byfunc.items()):
                W('    func=%s @0x%X  sites=%s' % (funcname(fs) if fs else 'NONE', fs if fs else 0, ', '.join('0x%X' % a for a in xs)))
            break
W('')

# ---- [2] 对具体 img 文件名做精确匹配并列出加载函数反编译 ----
W('---- [2] Exact img filename refs + loaders ----')
img_pats = [r'activestatus_burndamage_effect', r'bleedingbubble', r'poison1',
            r'activestatus', r'burn', r'bleed', r'poison']
for s in idautils.Strings():
    ss = str(s)
    for p in img_pats:
        if re.search(p, ss, re.I):
            xrs = list(idautils.XrefsTo(s.ea))
            W('%sXIMG str@0x%X "%s" xrefs=%d' % ('='*20, s.ea, ss, len(xrs)))
            for x in xrs:
                fs = func_start(x.frm)
                W('    call_site 0x%X func=%s @0x%X  disasm: %s' % (x.frm, funcname(fs) if fs else 'NONE', fs if fs else 0, dline(x.frm)))
                if fs and fs != 0:
                    try:
                        body = str(ida_hexrays.decompile(fs))
                    except Exception as e:
                        body = 'DECOMPILE FAIL %s' % e
                    # print lines containing the img name or loading patterns
                    for line in body.splitlines():
                        if re.search(r'(img|Img|IMG|activestatus|burn|bleed|poison|8ABAB0|8E4150|B5DC68)', line, re.I):
                            W('        | %s' % line.strip())
            break
W('')

W(SEP); W('[Z] DONE'); f.close()
print('OUT_WRITTEN:', OUT)
idc.qexit(0)
