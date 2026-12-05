# -*- coding: utf-8 -*-
"""Round 11: 分发器 vt+228 三站点 / 霸体写者 / 动画帧推进器 / 观察者注册 / 慢速表 / 动作对象虚表
A. 0x4477E1 / 0x447840 / 0x499D4 前后反汇编（找所属 case 与时长来源），另查 sub_4E82B0 内 0x4E85BF
B. 霸体字节 this+6552 (disp 0x1998) 写者扫描 → 反编译；顺带查 .ani 帧 +52 (0x34) 与帧推进器：
   XrefsTo(0x494680)（ani 解析器调用者=ani对象构造）+ 0x493000-0x495000 内调 sub_699000 的函数清单
C. 观察者注册候选反编译：sub_4D4CE0 / sub_4D5C50 / sub_4B7430 / sub_52D550 / sub_52D940 /
   sub_58E920 / sub_5D16D0 / sub_5D39D0；sub_4AF8E0 的调用者
D. flt_6CB268 慢速倍率表 dump（34 floats）
E. 动作对象虚表：disp 0x19A0 (this+6560) 写者扫描 → 虚表即时数 → dump 虚表前 64 槽
"""
import struct
import collections
import ida_auto, ida_funcs, ida_bytes, idautils, idc
import ida_hexrays

ida_auto.auto_wait()
def P(s):
    print(s)

TEXT_LO, TEXT_HI = 0x401000, 0x6C1000

def dec(ea, tag):
    P("")
    P("### DECOMPILE %08X (%s)" % (ea, tag))
    P("=" * 60)
    try:
        cf = ida_hexrays.decompile(ea)
        P(str(cf))
    except Exception as e:
        P("  decompile failed: %r" % e)

def disasm_win(ea, back, fwd, tag):
    P("")
    P("### DISASM WIN %08X (%s)" % (ea, tag))
    P("=" * 60)
    cur = ea
    lines = []
    while cur < ea + fwd + 16:
        lines.append((cur, idc.generate_disasm_line(cur, 0) or ''))
        cur = idc.next_head(cur, ea + fwd + 32)
    # 找到 ea 在 lines 中的下标
    idx = next((i for i, (a, s) in enumerate(lines) if a == ea), 0)
    for a, s in lines[max(0, idx - back):idx + fwd]:
        P("  %08X  %s" % (a, s))

def disasm_back(ea, back, tag):
    """向前收集 back 条指令"""
    heads = []
    cur = ea
    for _ in range(back + 40):
        cur = idc.prev_head(cur, TEXT_LO)
        if cur == idc.BADADDR:
            break
        heads.append(cur)
    heads.reverse()
    P("")
    P("### DISASM BACK %08X (%s)" % (ea, tag))
    P("=" * 60)
    for a in heads[-back:]:
        P("  %08X  %s" % (a, idc.generate_disasm_line(a, 0) or ''))

# ---------- A. 分发器 vt+228 三站点 ----------
disasm_back(0x4477E1, 60, "分发器 vt+228 站点1 前文")
disasm_back(0x447840, 40, "分发器 vt+228 站点2 前文")
disasm_back(0x499D4, 60, "分发器 vt+228 站点3 前文")
dec(0x4E82B0, "CRITHIT 邻域函数（内含 vt+228 @0x4E85BF）")
dec(0x498C40, "vt+228 调用者 0x498C40")
dec(0x47E4F0, "vt+228 调用者 0x47E4F0")
dec(0x4B2270, "vt+228 调用者 0x4B2270（前部已见，此处看 vt+228 段）")

# ---------- B. 霸体字节写者 + 帧推进器 ----------
P("")
P("### B1. disp=0x1998 (this+6552 霸体字节) 读写扫描")
txt = ida_bytes.get_bytes(TEXT_LO, TEXT_HI - TEXT_LO) or b""
OPS = {0x89: 'mov rm,r', 0x8B: 'mov r,rm', 0x8D: 'lea', 0xC6: 'mov byte imm', 0x38: 'cmp rm,r(b)',
       0x3A: 'cmp r,rm(b)', 0x88: 'mov rm,r(b)', 0x8A: 'mov r,rm(b)', 0x386: ''}
def scan_disp(disp, tag, note=None):
    P("")
    P("### disp=0x%X (%s) 扫描" % (disp, tag))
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
        opc, mr, site = None, None, None
        if (txt[k-1] & 0xC0) == 0x80 and (txt[k-1] & 7) != 4:
            opc, mr, site = txt[k-2], txt[k-1], TEXT_LO + k - 2
        elif (txt[k-2] & 0xC0) == 0x80 and (txt[k-2] & 7) == 4:
            opc, mr, site = txt[k-3], txt[k-2], TEXT_LO + k - 3
        if opc in (0x89, 0x8B, 0x8D, 0xC6, 0x88, 0x8A, 0x38, 0x3A, 0x39, 0x3B):
            f = ida_funcs.get_func(site)
            if f:
                hits[f.start_ea].append(site)
                kinds.setdefault(f.start_ea, set()).add({0x89:'movw',0x8B:'movr',0x8D:'lea',0xC6:'movi',
                    0x88:'movwb',0x8A:'movrb',0x38:'cmpb',0x3A:'cmprb',0x39:'cmpw',0x3B:'cmprw'}[opc])
    rows = sorted(hits.items(), key=lambda kv: -len(kv[1]))
    P("  命中函数 %d 个，Top 15：" % len(rows))
    for fs, sites in rows[:15]:
        P("    %08X  n=%-3d %s  首点 %s" % (fs, len(sites), '+'.join(sorted(kinds[fs])),
              ','.join('%08X' % x for x in sites[:3])))
    return rows

rows_1998 = scan_disp(0x1998, "霸体字节 this+6552")
cnt = 0
for fs, sites in rows_1998:
    dec(fs, "霸体字节写者/读者候选")
    cnt += 1
    if cnt >= 3:
        break

P("")
P("### B2. XrefsTo(0x494680)（ani 解析器调用者）")
for x in idautils.XrefsTo(0x494680):
    f2 = ida_funcs.get_func(x.frm)
    P("    %08X in %s" % (x.frm, ('%08X' % f2.start_ea) if f2 else '?'))

P("")
P("### B3. 0x493000-0x495000 内调用 sub_699000 的函数")
calls_699000 = []
f3 = ida_funcs.get_next_func(0x493000)
while f3 and f3.start_ea < 0x495000:
    ea = f3.start_ea
    while ea < f3.end_ea:
        d = idc.generate_disasm_line(ea, 0) or ''
        if '699000' in d:
            calls_699000.append(f3.start_ea)
            break
        ea = idc.next_head(ea, f3.end_ea)
    f3 = ida_funcs.get_next_func(f3.start_ea)
P("    " + ' '.join('%08X' % x for x in calls_699000))
for fs in calls_699000[:5]:
    dec(fs, "动画区读时钟函数")

# ---------- C. 观察者注册候选 ----------
P("")
P("### C. 观察者注册候选与攻方时长计算调用者")
for x in idautils.XrefsTo(0x4AF8E0):
    f2 = ida_funcs.get_func(x.frm)
    P("    sub_4AF8E0 caller: %08X in %s" % (x.frm, ('%08X' % f2.start_ea) if f2 else '?'))
dec(0x4D4CE0, "0x1944 lea 站点1（4AF8E0 也调它）")
dec(0x4D5C50, "0x1944 lea 站点2")
dec(0x4B7430, "0x1944 lea 站点3")
dec(0x52D550, "0x1944 lea 站点4")
dec(0x52D940, "0x1944 lea 站点5")
dec(0x58E920, "0x1944 lea 站点6（巨型，截断风险）")
dec(0x5D16D0, "0x1944 lea 站点7")
dec(0x5D39D0, "0x1944 lea 站点8")

# ---------- D. 慢速倍率表 ----------
P("")
P("### D. flt_6CB268 慢速倍率表 dump（34 floats）")
for i in range(34):
    v = ida_bytes.get_dword(0x6CB268 + i * 4)
    P("  [%02d] %d (0x%X, float %.4f)" % (i, v, v, struct.unpack('<f', struct.pack('<I', v))[0]))

# ---------- E. 动作对象虚表 ----------
rows_19A0 = scan_disp(0x19A0, "动作子对象 this+6560（找虚表即时数）")
P("")
P("### E. 搜集 mov [reg+0x19A0], imm 型写入的即时数（=虚表地址候选）")
vtab_cands = set()
for fs, sites in rows_19A0:
    for site in sites[:4]:
        d = idc.generate_disasm_line(site, 0) or ''
        if 'offset' in d or 'mov' in d:
            P("    %08X  %s" % (site, d))
for fs, sites in rows_19A0[:6]:
    dec(fs, "0x19A0 写者候选")

idc.qexit(0)
