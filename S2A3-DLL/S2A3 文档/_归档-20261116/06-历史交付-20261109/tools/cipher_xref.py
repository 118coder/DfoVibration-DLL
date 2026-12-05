"""Find call sites of nengine's Encrypt/Decrypt to see what they protect."""
import os, struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

ROOT = r"E:\BaiduNetdiskDownload\70S2A3-5.382客户端\地下城与勇士"
d = open(os.path.join(ROOT, "nengine.dll"), "rb").read()
BASE = 0x10000000
md = Cs(CS_ARCH_X86, CS_MODE_32)

TARGETS = {0x10033100: "Decrypt", 0x100330d0: "Encrypt"}
# find E8 rel32 calls
for tgt, label in TARGETS.items():
    hits = []
    for i in range(0x1000, 0x1000 + 0x642DA - 5):
        if d[i] != 0xE8: continue
        rel = struct.unpack_from("<i", d, i + 1)[0]
        if (BASE + i + 5 + rel) & 0xFFFFFFFF == tgt:
            hits.append(i)
    print("=" * 90)
    print(f"{label} @ {tgt:#x}: {len(hits)} call sites -> {[hex(BASE+h) for h in hits]}")
    for h in hits[:6]:
        # find nearest preceding function prologue to name the caller
        start = h
        for j in range(h, max(0x1000, h - 0x400), -1):
            if d[j] == 0x55 and d[j+1] == 0x8B and d[j+2] == 0xEC:
                start = j; break
        print(f"  caller near {BASE+start:#x} (call at {BASE+h:#x})")
        # look at the string pushed nearby (immediate pointing into rdata)
        for k in range(start, h):
            if d[k] in (0x68,):  # push imm32
                imm = struct.unpack_from("<I", d, k + 1)[0]
                if 0x10060000 <= imm < 0x1008F000:
                    off = imm - BASE
                    s = d[off:off+64].split(b"\0")[0]
                    if 2 < len(s) < 64:
                        print(f"     string arg {imm:#x}: {s!r}")
