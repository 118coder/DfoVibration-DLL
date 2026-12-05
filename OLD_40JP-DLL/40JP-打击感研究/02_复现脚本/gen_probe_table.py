# -*- coding: utf-8 -*-
"""为 40JP 探针构建生成候选表：对每个候选 VA 计算安全 hookLen(≥5 的指令边界)+8B 签名，
并拒绝首指令是相对跳转/调用的入口（trampoline 重放会崩）。输出 DLL源码/vib_probe_table.h。"""
import struct
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

EXE = r"<GAME_DIR>"
OUT = r"E:\DOF LX\DfoVibration_OLD_40JP\DLL源码\vib_probe_table.h"

# name, VA, 用途分组
CANDS = [
    # --- 命中 / 伤害数字 ---
    ("ALLOC",      0x00668444, "operator new (malloc 包装) -> 分配频次找伤害数字生成器"),
    ("ATTACKED",   0x004D49E0, "每角色'被击'回调(state 273) -> 广播 HK_ATTACKED"),
    ("DMGAPPLY",   0x004D8DF0, "伤害应用虚函数(HP变更上层)"),
    ("CRITHIT",    0x004E85E0, "CriticalHit.ani 暴击命中特效"),
    ("UNIONHIT",   0x004E8770, "UnionHit.ani 合击命中特效"),
    ("RATING",     0x00496010, "播报 6/7(STYLE/TECHNIC) 调用者"),
    ("HITEFF",     0x004E88A0, "通用命中特效生成器"),
    ("DMGNUM",     0x004D7960, "数字生成器: sprintf %d(abs(arg_C))+调色板类型(arg_10 1-4)+sub_418DD0 字形"),
    # --- 怪物死亡 ---
    ("DIE1",       0x004C2A30, "state529+RTDynamicCast(IRDActiveObject)+new(0x7C)"),
    ("DIE2",       0x004E5B50, "RTDynamicCast+state529 判定"),
    ("DIE3",       0x004E4710, "state 判定 + 308/360"),
    ("DIE4",       0x004E5030, "state 判定大函数"),
    ("DIE5",       0x00475810, "0x211 + RTDynamicCast"),
    # --- 镜头震动（ACT1/ACT4 入口签名命中者） ---
    ("CAM01",      0x00422670, "camshake 候选"),
    ("CAM02",      0x0042F160, "camshake 候选"),
    ("CAM03",      0x004372E0, "camshake 候选"),
    ("CAM04",      0x0048F700, "camshake 候选"),
    ("CAM05",      0x00492030, "camshake 候选"),
    ("CAM06",      0x004ECFE0, "camshake 候选"),
    ("CAM07",      0x004F50F0, "camshake 候选"),
    ("CAM08",      0x00528140, "camshake 候选"),
    ("CAM09",      0x00528390, "camshake 候选"),
    ("CAM10",      0x00591450, "camshake 候选"),
    ("CAM11",      0x00592920, "camshake 候选"),
    ("SHAKEANI",   0x0044D530, "屏幕震动效果创建者(Shake1/2.ani ctor 调用者)"),
]

data = open(EXE, 'rb').read()
pe = pefile.PE(data=data, fast_load=True)
ib = pe.OPTIONAL_HEADER.ImageBase
secs = [(s.Name.rstrip(b'\x00').decode('latin1'), s.VirtualAddress, s.Misc_VirtualSize,
         s.PointerToRawData, s.SizeOfRawData) for s in pe.sections]
def va2off(va):
    rva = va - ib
    for nm, sva, vs, pr, rs in secs:
        if sva <= rva < sva + max(vs, rs):
            return pr + (rva - sva)
    return None
md = Cs(CS_ARCH_X86, CS_MODE_32); md.detail = False

rows = []
bad = []
for name, va, why in CANDS:
    o = va2off(va)
    if o is None:
        bad.append((name, hex(va), "no file")); continue
    ln = 0; first = None; unsafe = False
    for ins in md.disasm(data[o:o+24], va):
        if first is None:
            first = ins
            if ins.mnemonic in ('jmp', 'call') or ins.mnemonic.startswith('ret'):
                unsafe = True
        ln += ins.size
        if ln >= 5:
            break
    sig = data[o:o+8]
    if unsafe or ln < 5:
        bad.append((name, hex(va), "unsafe first insn=%s len=%d" % (first.mnemonic if first else '?', ln)))
        continue
    rows.append((name, va, ln, sig, "%-9s %s" % (first.mnemonic, first.op_str), why))

lines = []
lines.append('#ifndef VIB_PROBE_TABLE_H')
lines.append('#define VIB_PROBE_TABLE_H')
lines.append('/* ============================================================')
lines.append(' * ★40JP 诊断探针表 —— 由 work/scripts/gen_probe_table.py 生成，勿手改。')
lines.append(' * len = 覆盖 >=5 字节的指令边界；sig = 原 exe 入口 8 字节（安装前 memcmp）。')
lines.append(' * 用途：一次性实机采集，定位：命中/伤害数字咽喉、怪物死亡、镜头震动。')
lines.append(' * ============================================================ */')
lines.append('#define VIB_PROBE_COUNT %d' % len(rows))
lines.append('typedef struct { const char *name; unsigned long addr; int len; unsigned char sig[8]; } VibProbe;')
lines.append('static const VibProbe g_probes[VIB_PROBE_COUNT] = {')
for name, va, ln, sig, ins, why in rows:
    lines.append('    { "%s", 0x%08XUL, %d, { %s } }, /* %s | %s */' % (
        name, va, ln, ",".join("0x%02X" % b for b in sig), ins, why))
lines.append('};')
lines.append('#endif')
open(OUT, 'w', encoding='utf-8').write("\n".join(lines) + "\n")

print("生成 %d 条探针 -> %s" % (len(rows), OUT))
for name, va, ln, sig, ins, why in rows:
    print("  %-9s %08X len=%d  %-28s %s" % (name, va, ln, ins, why))
if bad:
    print("\n!! 被拒候选:")
    for b in bad:
        print("   ", b)
