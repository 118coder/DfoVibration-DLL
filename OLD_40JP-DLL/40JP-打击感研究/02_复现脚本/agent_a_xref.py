# -*- coding: utf-8 -*-
"""agent_a_xref.py - lookup .text immediate refs for chosen string VAs"""
import pefile, struct, io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

EXE = r"<GAME_DIR>"
pe = pefile.PE(EXE, fast_load=True)
IB = pe.OPTIONAL_HEADER.ImageBase
secs = {s.Name.rstrip(b"\x00").decode(): s for s in pe.sections}
t = secs[".text"]; text = t.get_data()

TARGETS = [
    0x6F9B48,  # Common/HitEffect/Animation/CriticalHit.ani
    0x6F9B88,  # Common/HitEffect/Animation/UnionHit.ani
    0x6F9AEB,  # ?Common/HitEffect/Animation/KnockSmall.ani
    0x6CB028,  # [SHADOW]
    0x6FC5D0,  # [shadow type]
    0x6C90A4,  # VISIBLE SHADOW
    0x6C9098,  # ZOOM EFFECT
    0x6CB978,  # [talk start]
    0x6CB9F0,  # [talk name]
    0x6CB900,  # [bg appear]
    0x6CB950,  # [left face appear]
    0x6FA764,  # [cutscene image]
    0x6C29AC,  # NeopleFontFile
    0x6C2A30,  # Neople Image File
    0x6C31D0,  # Sprite/Common/Etc/Combo.img
    0x743590,  # CROSSFADE_TO_OUT_TIME (.data)
    0x6CB0C4,  # SCORE_DAMAGE
    0x6CB134,  # SCORE_UNIONHIT
    0x6CB3AC,  # Common/ActiveStatus/Particle/StoneCurseDestroy.ptl
    0x6CAF24,  # [DAMAGE BOX]
    0x6CB028,  # dup [SHADOW]
]

tset = set(TARGETS)
found = {}
i = 0; n = len(text) - 4
while i <= n:
    v = text[i] | (text[i+1] << 8) | (text[i+2] << 16) | (text[i+3] << 24)
    if v in tset:
        found.setdefault(v, []).append(IB + t.VirtualAddress + i)
    i += 1

for va in TARGETS:
    xs = found.get(va, [])
    def ctx(x):
        off = x - IB - t.VirtualAddress
        b = text[off-1]
        kind = {0x68: "push"}.get(b) or ("mov" if 0xB8 <= b <= 0xBF else "imm")
        return f"0x{x:08X}({kind})"
    print(f"0x{va:08X}  refs={len(xs)}  " + "  ".join(ctx(x) for x in xs[:12]))
