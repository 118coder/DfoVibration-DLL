# -*- coding: utf-8 -*-
"""ARAD.exe 锚点初筛：
 A. 校验状态串精确起始 VA（防子串误定位）
 B. 反查 .text 中引用状态串 VA 的指令，并向前找最近的 call（统一事件发送器候选）
 C. 用 ACT1/ACT4 共有的入口签名做结构同构搜索（sender/broadcast/dmgfont/camshake）
"""
import re, struct, sys
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

PATH = sys.argv[1] if len(sys.argv) > 1 else r"<GAME_DIR>"
data = open(PATH, 'rb').read()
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

def off2va(off):
    for nm, sva, vs, pr, rs in secs:
        if pr <= off < pr + rs:
            return ib + sva + (off - pr)
    return None

TEXT = next(s for s in secs if s[0] == '.text')
TVA, TVS, TPR, TRS = TEXT[1], TEXT[2], TEXT[3], TEXT[4]
text_off = TPR
text_va = ib + TVA
text = data[text_off:text_off + TRS]

md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = True

print("=" * 90)
print("A. 状态串精确起始 VA 校验")
STRINGS = [
    "VICTORY_UP_LOOP", "DEFEAT_DOWN_LOOP", "RESULT_COME", "RANK_UP",
    "R_STAGE_FINALE", "RESULT_SCORE_UP_LOOP", "RESULT_CHARACTER", "COUNT_DOWN",
    "HK_STYLE", "HK_TECHNIC", "HK1_COUNT_1", "HK1_COUNT_2", "HK1_COUNT_3",
    "HK1_FIGHT", "R_HK2_1GOOD", "R_HK2_2GOOD", "R_HK2_3GOOD",
    "R_ALL_KILL", "R_FAINT",
]
strva = {}
for s in STRINGS:
    b = s.encode()
    # find occurrences where the byte BEFORE is not [A-Za-z0-9_] (真串起始, 防子串)
    hits = []
    for m in re.finditer(re.escape(b), data):
        i = m.start()
        prev = data[i-1] if i > 0 else 0
        if not (48 <= prev <= 57 or 65 <= prev <= 90 or 97 <= prev <= 122 or prev == 95):
            hits.append(i)
    if not hits:
        print("  %-24s : NOT FOUND (as standalone)" % s)
        continue
    for i in hits:
        va = off2va(i)
        strva[s] = va
        print("  %-24s : VA=%08X" % (s, va))

print()
print("=" * 90)
print("B. 引用状态串的指令 + 其后最近的 call（发送器候选）")
# 扫描 .text，找 push imm32 (68) / mov r32,imm32 (B8..BF) / mov [esp+x],imm32 (C7 44 24 xx) 中的串 VA
def find_refs(va):
    refs = []
    pat = struct.pack('<I', va)
    start = 0
    while True:
        i = text.find(pat, start)
        if i < 0:
            break
        start = i + 1
        # 指令起始候选：opcode 在 i-1(push) / i-1(mov r32) / i-4(C7 44 24 xx)
        for back, op in ((1, 0x68), (1, None), (4, 0xC7)):
            j = i - back
            if j < 0:
                continue
            if back == 1 and text[j] == 0x68:
                refs.append((j, 'push'))
                break
            if back == 1 and 0xB8 <= text[j] <= 0xBF:
                refs.append((j, 'mov r32,imm32'))
                break
            if back == 4 and text[j] == 0xC7 and text[j+1] == 0x44 and text[j+2] == 0x24:
                refs.append((j, 'mov [esp+x],imm32'))
                break
    return refs

# 反汇编全 .text 一次，建立 va->(insn, idx) 以便找 call
insns = list(md.disasm(text, text_va))
print("  .text 指令总数:", len(insns))
call_hist = {}
site_info = []
for s, va in strva.items():
    for off_in_text, kind in find_refs(va):
        site_va = text_va + off_in_text
        # 找该地址之后 80 字节内的第一个 call rel32
        target = None
        for k in range(off_in_text, min(off_in_text + 80, len(text) - 5)):
            if text[k] == 0xE8:
                rel = struct.unpack('<i', text[k+1:k+5])[0]
                target = text_va + k + 5 + rel
                break
        site_info.append((s, site_va, kind, target))
        if target:
            call_hist.setdefault(target, set()).add(s)
for s, site_va, kind, target in site_info:
    print("  %-24s site=%08X %-18s -> call %s" % (s, site_va, kind, ("%08X" % target) if target else "?"))
print()
print("  --- call 目标按引用的状态串数排序（第一名 = 统一事件发送器候选）---")
for tgt, ss in sorted(call_hist.items(), key=lambda kv: -len(kv[1])):
    print("   %08X  n=%d  %s" % (tgt, len(ss), sorted(ss)))

print()
print("=" * 90)
print("C. 结构同构签名搜索（ACT1/ACT4 共有入口前 8 字节）")
SIGS = {
    "SENDER(ACT1/ACT4)": b"\x55\x8B\xEC\x8B\x45\x08\x56\x57",
    "BROADCAST(ACT1/ACT4)": b"\x55\x8B\xEC\x83\xEC\x0C\x8B\x45",
    "CAMSHAKE(ACT1/ACT4)": b"\x55\x8B\xEC\x8B\x45\x0C\x53\x8B",
    "DMGFONT(ACT4)": b"\x55\x8B\xEC\x6A\xFF\x68\xD5\x14",
    "DMGFONT(ACT1)": b"\x55\x8B\xEC\x6A\xFF\x68\x7A\xF2",
    "NOTIFY38(ACT4)": b"\x8D\x8D\x78\xFE\xFF\xFF\x51\x88",
    "NOTIFY38(ACT1)": b"\xC6\x85\x8A\xE4\xFF\xFF\x00\xC6",
    "ACCUM(ACT1)": b"\x55\x8B\xEC\x56\x8B\xF1\x8B\x0D",
    "RESULT(ACT1)": b"\x56\x8B\xF1\x8B\x86\x34\x09\x00",
}
for name, sig in SIGS.items():
    hits = []
    st = 0
    while True:
        i = text.find(sig, st)
        if i < 0:
            break
        hits.append(text_va + i)
        st = i + 1
    print("  %-22s hits=%d  %s" % (name, len(hits), " ".join("%08X" % h for h in hits[:12])))
