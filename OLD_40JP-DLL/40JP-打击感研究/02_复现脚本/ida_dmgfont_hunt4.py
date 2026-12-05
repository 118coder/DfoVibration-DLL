# -*- coding: utf-8 -*-
"""40JP 伤害数字咽喉猎杀 第四轮：拆位指纹 + 表现簇解剖。

已定案（第 1~3 轮）：
  0x4D71B0 = 受害者侧每次命中主处理器（DMGAPPLY=虚槽+0x2D8；HITEFF=虚槽+0x280；
             GetHP=+0x2E0；命中点+100偏移=+0x288）；sub_4D5330=游戏伤害日志器(DNF.trc)。
  表现簇 = CRITHIT 0x4E85E0 / UNIONHIT 0x4E8770 / HITEFF 0x4E88A0（受害者类虚方法），
           公共被调者 0x42FCB0 0x431860 0x44B6C0 0x45FE80 0x66C544 (+0x44E0D0 0x424530)。

本轮：
  A. 全读 CRITHIT/UNIONHIT（小函数）学特效生成习语 → 找数字生成的兄弟调用；
  B. dump 公共被调者；
  C. ★ 拆位指纹全 .text 扫描：渲染数字必须逐位拆分 →
     - `imul reg, reg, 0x66666667`（编译器除 10 魔数，字节 67 66 66 66）
     - 引用浮点常量 10.0f (0x41200000) 的函数
     命中函数 = 数字转字符串/精灵序列的渲染器 → 其调用者 = 咽喉候选。
"""
import struct
import ida_auto, ida_funcs, idautils, ida_bytes, idc

ida_auto.auto_wait()
LO, HI = 0x401000, 0x6C1000

def func_of(ea):
    f = ida_funcs.get_func(ea)
    return f.start_ea if f else None

def dump(ea, label, max_len=300):
    print("\n===== DISASM %s @ %08X =====" % (label, ea))
    fs = func_of(ea)
    if fs is None:
        print("  (not in a function)"); return
    f = ida_funcs.get_func(fs)
    print("  bounds %08X..%08X size=%d" % (f.start_ea, f.end_ea, f.end_ea - f.start_ea))
    n = 0
    for h in idautils.Heads(f.start_ea, f.end_ea):
        print("  %08X  %s" % (h, idc.generate_disasm_line(h, 0)))
        n += 1
        if n >= max_len:
            print("  ... (truncated)")
            break

# ---- A. 表现簇全读 ----
dump(0x004E85E0, "CRITHIT(暴击特效)", 200)
dump(0x004E8770, "UNIONHIT(合击特效)", 160)

# ---- B. 公共被调者 ----
for ea, lb in ((0x0042FCB0, "common1"), (0x00431860, "common2"),
               (0x0044B6C0, "common3"), (0x0045FE80, "common4"),
               (0x0044E0D0, "common5"), (0x00424530, "common6")):
    dump(ea, lb, 120)

# ---- C. 拆位指纹 ----
print("\n===== C. 拆位指纹扫描 =====")
# C1: imul 魔数 0x66666667
TXT = ida_bytes.get_bytes(LO, HI - LO) or b""
hits = {}
st = 0
while True:
    k = TXT.find(b"\x67\x66\x66\x66", st)
    if k < 0:
        break
    st = k + 1
    fs = func_of(LO + k)
    if fs:
        hits.setdefault(fs, []).append(LO + k)
print("### C1. 含 imul 0x66666667 (除10魔数) 的函数: %d" % len(hits))
for fs, sites in sorted(hits.items()):
    nc = len([x for x in idautils.XrefsTo(fs) if LO <= x.frm < HI])
    print("  %08X  hits=%d callers=%d  sites=%s" % (fs, len(sites), nc,
          " ".join("%08X" % s for s in sites[:4])))

# C2: 引用浮点常量 10.0f / 100.0f 的指令所在函数（数字逐位常用 10.0f）
for fname, fbytes in (("10.0f (41200000h)", b"\x00\x00\x20\x41"),
                       ("100.0f (42C80000h)", b"\x00\x00\xC8\x42")):
    found = {}
    st = 0
    while True:
        k = TXT.find(fbytes, st)
        if k < 0:
            break
        st = k + 1
        # 只统计被 rip/eip 相对寻址引用的位置很难，这里先统计 .text 内出现次数并映射函数
        fs = func_of(LO + k)
        if fs:
            found.setdefault(fs, 0)
            found[fs] += 1
    print("### C2. .text 内嵌常量 %s 的函数: %d" % (fname, len(found)))

# C3: 数据段里 10.0f 的位置 + 谁引用它
print("### C3. 数据段 10.0f 引用者")
DATA_LO, DATA_HI = 0x6C1000, 0x8F0000
for seg_start, seg_end, seg_name in ((DATA_LO, DATA_HI, "data")):
    seg = ida_bytes.get_bytes(seg_start, seg_end - seg_start) or b""
    pos = 0
    ten_positions = []
    while True:
        k = seg.find(b"\x00\x00\x20\x41", pos)
        if k < 0:
            break
        pos = k + 1
        ten_positions.append(seg_start + k)
    for p in ten_positions[:20]:
        xr = [x.frm for x in idautils.XrefsTo(p) if LO <= x.frm < HI]
        if xr:
            print("  10.0f @ %08X xrefs: %s" % (p, " ".join("%08X" % x for x in xr[:8])))
            for x in xr[:4]:
                fs = func_of(x)
                if fs:
                    print("      in func %08X" % fs)

print("\nDONE")
idc.qexit(0)
