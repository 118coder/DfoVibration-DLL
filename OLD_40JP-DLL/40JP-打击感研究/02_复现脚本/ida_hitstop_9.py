# -*- coding: utf-8 -*-
"""Round 9: 攻方回调覆写判定 / vt+228 setter 内部 / hit recovery 字段读者 / 观察者注册点
A. 以 hit master(vt+512 槽) 为锚扫全部虚表 → dump case0x13 六回调槽，找非 stub 覆写（攻方卡肉判定）
B. 反编译 sub_4D9840(vt+228 setter 包装) 等
C. 字节扫描 disp 0x18C(hit recovery)/0x1AC(stuckbonus)/0x1944(观察者数组) 的读者/写者
D. 反编译 0x1944 的写者（观察者注册点）
"""
import struct
import collections
import ida_auto, ida_funcs, ida_bytes, ida_segment, idautils, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

TEXT_LO, TEXT_HI = 0x401000, 0x6C1000
STUB = 0x401A70

def is_text(v):
    return TEXT_LO <= v < TEXT_HI

# ---------- A. 虚表锚定扫描 ----------
rd_lo = rd_hi = None
for i in range(ida_segment.get_segm_qty()):
    seg = ida_segment.getnseg(i)
    nm = ida_segment.get_segm_name(seg)
    if 'rdata' in nm.lower():
        rd_lo, rd_hi = seg.start_ea, seg.end_ea
        break
P("### .rdata = %08X..%08X" % (rd_lo, rd_hi))
data = ida_bytes.get_bytes(rd_lo, rd_hi - rd_lo) or b""
n = len(data) // 4
vals = struct.unpack_from('<%dI' % n, data)

SIX = [0x1F0, 0x1F4, 0x1F8, 0x1FC, 0x200, 0x204]
SIXTAG = ['攻496', '攻500', '攻504', '受508', '受512(hit master)', '受516']
P("")
P("### A. 虚表锚定扫描（hit master 出现处 = 某 vt 的 +0x200 槽）")
hit_pos = [i for i, v in enumerate(vals) if v == 0x4D71B0]
P("  0x4D71B0 在 .rdata 出现 %d 次" % len(hit_pos))
seen = set()
overrides = []
for i in hit_pos:
    if i < 0x200 // 4:
        continue
    B = i - 0x200 // 4
    base_va = rd_lo + B * 4
    if base_va in seen or not is_text(vals[B]):
        continue
    seen.add(base_va)
    slots = [vals[B + off // 4] for off in SIX]
    nonstub = [(off, v) for off, v in zip(SIX, slots) if v != STUB and is_text(v)]
    getobs = vals[B + 0x318 // 4]
    setter228 = vals[B + 0xE4 // 4]
    P("  vt2 @ %08X  六槽=[%s]" % (base_va, ' '.join('%08X' % v for v in slots)))
    P("           +0xE4(vt228 setter)=%08X  +0x318(get-obs)=%08X" % (setter228, getobs))
    if nonstub:
        for off, v in nonstub:
            tag = SIXTAG[SIX.index(off)]
            P("           *** 非stub覆写: %s = %08X" % (tag, v))
        overrides.extend(v for off, v in nonstub)

P("")
P("  基准虚表(0x6CC7CC) 定点核验:")
for off, tag in [(0xE4, 'vt+228 setter'), (0x350, 'vt+848 plain setter'), (0x318, 'vt+792 get-obs')]:
    v = ida_bytes.get_dword(0x6CC7CC + off)
    P("    0x6CC7CC+0x%03X (%s) = %08X" % (off, tag, v))

# ---------- 反编译工具 ----------
def dec(ea, tag):
    P("")
    P("### DECOMPILE %08X (%s)" % (ea, tag))
    P("=" * 60)
    try:
        cf = ida_hexrays.decompile(ea)
        P(str(cf))
    except Exception as e:
        P("  decompile failed: %r" % e)

# ---------- B. 定点反编译 ----------
dec(0x4D9840, "vt+228 setter 包装（查 hit recovery 读取）")
dec(0x401A70, "stub 本体（确认 no-op）")
dec(0x4920E0, "crit/燃烧共用的 scale 函数")
dec(0x497120, "slow 倍率计算")

for ea in overrides[:6]:
    dec(ea, "非stub六槽覆写")

# ---------- C. 字节扫描 ----------
txt = ida_bytes.get_bytes(TEXT_LO, TEXT_HI - TEXT_LO) or b""
OPS = {0x8B: 'mov r,rm', 0x89: 'mov rm,r', 0x8D: 'lea', 0x03: 'add', 0x3B: 'cmp r,rm',
       0x39: 'cmp rm,r', 0x2B: 'sub', 0x38: 'cmp rm,r(b)', 0x88: 'mov rm,r(b)', 0x8A: 'mov r,rm(b)'}

def scan_disp(disp, tag):
    P("")
    P("### C. disp=0x%X (%s) 的读者/写者" % (disp, tag))
    pat = struct.pack('<I', disp)
    hits = collections.defaultdict(list)
    kinds = {}
    st = 0
    while True:
        k = txt.find(pat, st)
        if k < 0:
            break
        st = k + 1
        if k < 3:
            continue
        # 无 SIB: opcode@k-2, modrm@k-1
        opc, mr, site = None, None, None
        if (txt[k-1] & 0xC0) == 0x80 and (txt[k-1] & 7) != 4:
            opc, mr, site = txt[k-2], txt[k-1], TEXT_LO + k - 2
        elif (txt[k-2] & 0xC0) == 0x80 and (txt[k-2] & 7) == 4:
            opc, mr, site = txt[k-3], txt[k-2], TEXT_LO + k - 3
        if opc in OPS:
            f = ida_funcs.get_func(site)
            if f:
                hits[f.start_ea].append(site)
                kinds.setdefault(f.start_ea, set()).add(OPS[opc])
    rows = sorted(hits.items(), key=lambda kv: -len(kv[1]))
    P("  命中函数 %d 个，Top 25:" % len(rows))
    for fs, sites in rows[:25]:
        P("    %08X  n=%-3d %s  首点 %s" % (
            fs, len(sites), '+'.join(sorted(kinds[fs])), ','.join('%08X' % x for x in sites[:3])))
    return rows

rows_18c = scan_disp(0x18C, "hit recovery 字段 a1+396")
rows_1ac = scan_disp(0x1AC, "stuckbonus 字段 a1+428")
rows_1944 = scan_disp(0x1944, "观察者数组 this+6468")

# ---------- D. 观察者注册点（写者）反编译 ----------
P("")
P("### D. 0x1944 写者反编译（观察者注册点候选）")
writers = [(fs, s) for fs, s in rows_1944 if any(x in k for k in []) ] # placeholder
cnt = 0
for fs, sites in rows_1944[:8]:
    dec(fs, "0x1944 访问函数")
    cnt += 1
    if cnt >= 3:
        break

idc.qexit(0)
