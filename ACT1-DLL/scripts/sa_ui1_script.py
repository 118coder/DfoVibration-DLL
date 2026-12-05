# -*- coding: utf-8 -*-
# sa_ui1: 解剖 sub_42DCB0 (UI 资源字符串加载器)
# 目标: DNF 老版本 x86 LMA1S-release
# 输出: E:\LX\DfoVibration_OLD\数据分析结果\sa_ui1_result.txt
import idaapi, idautils, idc, ida_hexrays, ida_bytes, ida_segment, ida_funcs
import os, re

OUT = r"E:\LX\DfoVibration_OLD\数据分析结果\sa_ui1_result.txt"
TARGET = 0x42DCB0
KEY_XREFS = [
    (0x999BC4, 0x42E076, "battledungeon_result.img"),
    (0x999F3C, 0x42DF16, "Combo.img"),
    (0x99A168, 0x42DE16, "NewResult/Result.img"),
]

buf = []
def log(s=""):
    buf.append(str(s))

def strlit(ea, maxlen=512):
    for st in (idc.STRTYPE_C, idc.STRTYPE_C_16):
        try:
            c = idc.get_strlit_contents(ea, maxlen, st)
        except Exception:
            c = None
        if c:
            if isinstance(c, bytes):
                try:
                    return ('utf-16' if st == idc.STRTYPE_C_16 else 'ascii'), c.decode('utf-8', 'replace')
                except Exception:
                    return ('raw'), repr(c)
            return ('str'), str(c)
    return None

def segname(ea):
    s = ida_segment.getseg(ea)
    if s:
        return ida_segment.get_segm_name(s)
    return "?"

f = ida_funcs.get_func(TARGET)
fend = f.end_ea if f else 0

log("#" + "=" * 100)
log("# sa_ui1: sub_42DCB0 UI 资源字符串加载器解剖 (DNF old x86 LMA1S-release)")
log("#" + "=" * 100)
log("")

log("[1] sub_42DCB0 基本信息")
if f:
    log("  函数范围: 0x%X - 0x%X (size 0x%X)" % (f.start_ea, f.end_ea, f.end_ea - f.start_ea))
    log("  函数名: %s" % (idc.get_func_name(TARGET) or "(无名)"))
    log("  段: %s" % segname(TARGET))
    log("  指令数: %d" % len(list(idautils.FuncItems(TARGET))))
else:
    log("  TARGET 不在任何函数内!")
log("")

log("[2] 完整反编译 (截断到前 40000 行)")
cf = None
txt = ""
try:
    cf = ida_hexrays.decompile(TARGET)
    txt = str(cf)
    log("  decompile 成功, 总行数: %d" % (txt.count("\n") + 1))
    full_lines = txt.split("\n")
    shown = full_lines[:40000]
    log("  (伪代码全文, 截断 40000 行)")
    log("-" * 80)
    for i, l in enumerate(shown, 1):
        log("%6d: %s" % (i, l))
    if len(full_lines) > 40000:
        log("  ... (共 %d 行, 超出部分已截断)" % len(full_lines))
except Exception as e:
    log("  decompile 失败: %r" % e)
log("")

log("[3] 函数体内字符串引用清单 (指令按地址线性序, 每个指令最多取 1 个字符串操作数)")
found = []
for ea in sorted(idautils.FuncItems(TARGET)):
    for n in range(2):
        v = idc.get_operand_value(ea, n)
        if not v:
            continue
        # 跳过指向函数自身内部的地址
        if f and f.start_ea <= v < f.end_ea:
            continue
        res = strlit(v)
        if res:
            kind, s = res
            found.append((ea, n, v, kind, s))
            break
for i, (ea, n, v, kind, s) in enumerate(found, 1):
    disasm = idc.generate_disasm_line(ea, 0)
    log("  #%02d 指令EA=0x%08X op%d | %s" % (i, ea, n, disasm))
    log("       字符串@0x%08X [%s] 段=%s -> %s" % (v, kind, segname(v), s))
    # 往前 6 条指令找立即数常量 (可能对应 UI 枚举/控件 ID)
    prev_ea = idc.prev_head(ea)
    consts = []
    cnt = 0
    while prev_ea != idc.BADADDR and cnt < 6:
        d = idc.generate_disasm_line(prev_ea, 0)
        m = re.match(r'^\s*(push|mov|movzx|imul|shl|sar|and|or|xor|lea)\s+[^\s,]+(?:\s*,\s*(?:\[|0x[0-9A-Fa-f]+|\d+))?', d)
        mm = re.search(r'(0x[0-9A-Fa-f]+|\b\d+\b)\s*$', d)
        if mm and 'push' in d.lower() or (mm and re.match(r'^\s*mov\s+[^,]+,\s*(0x[0-9A-Fa-f]+|\d+)\s*$', d)):
            imm = mm.group(1)
            iv = int(imm, 16) if imm.lower().startswith('0x') else int(imm)
            if 0 < iv < 0x400000:
                consts.append((prev_ea, d))
        prev_ea = idc.prev_head(prev_ea)
        cnt += 1
    if consts:
        for cea, cd in consts:
            log("       prev[0x%08X]: %s" % (cea, cd))
log("")

if cf:
    full_lines = txt.split("\n")
    log("[3b] 伪代码中含 .img / Sprite 的行 (详细)")
    pat = re.compile(r'\.img|Sprite', re.I)
    hits = 0
    for i, l in enumerate(full_lines, 1):
        if pat.search(l) and len(l.strip()) > 3:
            log("  L%6d: %s" % (i, l))
            hits += 1
            if hits > 3000:
                log("  ... (行过多, 截断)")
                break
    log("")

    log("[3c] 字符串->常量紧凑映射 (从伪代码行直接提取)")
    pat = re.compile(r'"([^"]*\.img)"', re.I)
    n = 0
    for i, l in enumerate(full_lines, 1):
        m = pat.search(l)
        if m:
            nums = re.findall(r'0x[0-9A-Fa-f]+|\b\d{1,3}\b', l)
            log("  L%6d | %-44s | 常量: %s" % (i, m.group(1), ", ".join(nums)))
            n += 1
    log("  (共 %d 个含 .img 字符串的伪代码行)" % n)
    log("")

log("[4] 三个关键 xref 调用上下文")
for saddr, xaddr, label in KEY_XREFS:
    log("-" * 80)
    log("  [%s] 字符串@0x%08X, xref 指令@0x%08X" % (label, saddr, xaddr))
    res = strlit(saddr)
    log("   字符串内容验证: %r" % (res,))
    f2 = ida_funcs.get_func(xaddr)
    if f2:
        log("   所在函数: 0x%08X %s (范围 0x%08X-0x%08X)" % (f2.start_ea, idc.get_func_name(f2.start_ea) or "(无名)", f2.start_ea, f2.end_ea))
        xrl = sorted({x.frm for x in idautils.XrefsTo(saddr)})
        log("   该字符串全部 xref: %s" % ", ".join("0x%08X" % x for x in xrl))
        # 反汇编上下文: 从指令前若干条到指令后若干条
        e2 = xaddr
        up = []
        for _ in range(10):
            p = idc.prev_head(e2)
            if p == idc.BADADDR or p < f2.start_ea:
                break
            up.append(p)
            e2 = p
        up.reverse()
        fwd = [xaddr]
        e3 = xaddr
        for _ in range(4):
            nxt = idc.next_head(e3)
            if nxt == idc.BADADDR or nxt >= f2.end_ea:
                break
            fwd.append(nxt)
            e3 = nxt
        for e in up + fwd:
            log("   0x%08X: %s" % (e, idc.generate_disasm_line(e, 0)))
    else:
        log("   xref 指令不在函数内!")
        log("   0x%08X: %s" % (xaddr, idc.generate_disasm_line(xaddr, 0)))
log("")

log("[5] XrefsTo(0x42DCB0) 完整调用者列表")
callers = []
for x in idautils.XrefsTo(TARGET):
    f2 = ida_funcs.get_func(x.frm)
    fname = idc.get_func_name(f2.start_ea) if f2 else "(无函数)"
    callers.append((x.frm, f2.start_ea if f2 else 0, fname, x.type))
callers.sort()
for frm, fstart, fname, xt in callers:
    log("  调用点 0x%08X (xref type %d)  函数 0x%08X  %s" % (frm, xt, fstart, fname))
log("")

log("[5b] 三个关键字符串调用点所在调用者函数的伪代码片段 (含上下文)")
for saddr, xaddr, label in KEY_XREFS:
    f2 = ida_funcs.get_func(xaddr)
    if not f2:
        continue
    try:
        cc = ida_hexrays.decompile(f2.start_ea)
        cl = str(cc).split("\n")
        key = label.split(".")[0]
        hitidx = [i for i, l in enumerate(cl) if key.lower() in l.lower()]
        log("-" * 80)
        log("  %s : 调用者函数 0x%08X (%s)" % (label, f2.start_ea, idc.get_func_name(f2.start_ea) or ""))
        if not hitidx:
            log("  (伪代码中未直接出现 %s, 可能被宏/变量间接引用)" % key)
        seen = set()
        for i in hitidx[:3]:
            lo = max(0, i - 12)
            hi = min(len(cl), i + 14)
            for j in range(lo, hi):
                if j in seen:
                    continue
                seen.add(j)
                log("  L%5d: %s" % (j + 1, cl[j]))
            log("  ......")
    except Exception as e:
        log("  调用者反编译失败: %r" % e)

with open(OUT, "w", encoding="utf-8") as fo:
    fo.write("\n".join(buf))

print("DONE: %d lines -> %s" % (len(buf), OUT))
idc.qexit(0)