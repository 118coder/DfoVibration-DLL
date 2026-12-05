# -*- coding: utf-8 -*-
"""扫描 ARAD.exe：关键状态串、P0 加密立即数、伤害/镜头结构的候选特征。"""
import re, sys, struct
import pefile

PATH = sys.argv[1] if len(sys.argv) > 1 else r"<GAME_DIR>"
with open(PATH, 'rb') as f:
    data = f.read()
pe = pefile.PE(data=data, fast_load=True)
pe.parse_data_directories()
ib = pe.OPTIONAL_HEADER.ImageBase

secs = [(s.Name.rstrip(b'\x00').decode('latin1'), s.VirtualAddress, s.Misc_VirtualSize,
         s.PointerToRawData, s.SizeOfRawData) for s in pe.sections]

def off2va(off):
    for nm, va, vs, pr, rs in secs:
        if pr <= off < pr + rs:
            return ib + va + (off - pr)
    return None

def va2off(va):
    rva = va - ib
    for nm, sva, vs, pr, rs in secs:
        if sva <= rva < sva + max(vs, rs):
            return pr + (rva - sva)
    return None

def read_va(va, n):
    o = va2off(va)
    return data[o:o+n] if o is not None else None

print("### sections")
for nm, va, vs, pr, rs in secs:
    print("  %-8s VA=%08X VS=%08X RAWPTR=%08X RAW=%08X" % (nm, ib+va, vs, pr, rs))
print("image hi = 0x%08X" % (ib + max(va+vs for nm,va,vs,pr,rs in secs)))

print("\n### import DLLs (full)")
for e in pe.DIRECTORY_ENTRY_IMPORT:
    print("  %-18s n=%d" % (e.dll.decode('latin1'), len(e.imports)))
for e in pe.DIRECTORY_ENTRY_IMPORT:
    if e.dll.decode('latin1').lower() in ('msvcr71.dll','msvcrt.dll','msvcp71.dll','msvcr80.dll'):
        print("  ", e.dll.decode('latin1'), "->", ", ".join(i.name.decode('latin1') for i in e.imports if i.name)[:1200])

# ---- strings of interest (ASCII, incl. surrounding context) ----
WANT = [
    b"VICTORY_UP_LOOP", b"DEFEAT_DOWN_LOOP", b"R_STAGE_FINALE", b"RESULT_COME",
    b"RANK_UP", b"RESULT_SCORE_UP_LOOP", b"HK_STYLE", b"HK_TECHNIC",
    b"R_ALL_KILL", b"R_FAINT", b"HK1_COUNT_1", b"HK1_COUNT_2", b"HK1_COUNT_3",
    b"R_HK2_1GOOD", b"R_HK2_2GOOD", b"R_HK2_3GOOD", b"HK1_FIGHT",
    b"RESULT_CHARACTER", b"COUNT_DOWN", b"STYLE", b"TECHNIC",
]
print("\n### string search (ASCII)")
for w in WANT:
    idxs = [m.start() for m in re.finditer(re.escape(w), data)]
    if not idxs:
        print("  %-24s : NOT FOUND" % w.decode())
        continue
    for i in idxs[:6]:
        va = off2va(i)
        # get full nul-terminated-ish string
        s = i
        while s > 0 and 32 <= data[s-1] < 127:
            s -= 1
        e = i
        while e < len(data) and 32 <= data[e] < 127:
            e += 1
        print("  %-24s : VA=%08X full=%r" % (w.decode(), va, data[s:e][:40]))

# ---- P0: unique immediate 0xA1B2C3D4 ----
print("\n### immediate 0xA1B2C3D4 (P0 enc key seed)")
pat = struct.pack('<I', 0xA1B2C3D4)
idxs = [m.start() for m in re.finditer(re.escape(pat), data)]
print("  hits: %d" % len(idxs))
for i in idxs:
    print("   VA=%08X ctx=%s" % (off2va(i), data[max(0,i-16):i+16].hex(' ')))

# ---- notify38 magic 0x211 (=529) as push imm32 68 11 02 00 00 ----
print("\n### push 0x211 (68 11 02 00 00) count")
cnt = data.count(b'\x68\x11\x02\x00\x00')
print("  count=%d" % cnt)

# ---- damage font ctor shape:  (help'd by IDA later) ----
print("\n### dword 0x00000000 at end")
pe.close()
