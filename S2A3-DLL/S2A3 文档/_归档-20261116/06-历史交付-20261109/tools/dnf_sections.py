"""Check whether DNF.exe section 2 is plaintext x86 code, and find NPK/PVF readers."""
import os, struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

ROOT = r"E:\BaiduNetdiskDownload\70S2A3-5.382客户端\地下城与勇士"
P = os.path.join(ROOT, "DNF.exe")
data = open(P, "rb").read()

SECTIONS = [
    # name, va, vsize, raw, rawsize, flags
    ("nsn0", 0x001000, 0x0D73156, 0x001000, 0x05CE6E7, 0xE00000E0),
    ("nsn1", 0x0D75000, 0x03BBF07, 0x05D0000, 0x03BC000, 0xE00000E0),
    ("nsn2", 0x1131000, 0x0706464, 0x098C000, 0x0463000, 0xE00000E0),
    ("nsn3", 0x1838000, 0x0035261, 0x0DEF000, 0x0036000, 0xE00000E0),
    ("nsn4", 0x186E000, 0x00008E0, 0x0E25000, 0x00001D0, 0xE00000E0),
    ("nsn5", 0x186F000, 0x00D0BE8, 0x0E26000, 0x00B5CD1, 0xE00000E0),
    ("nsn6", 0x1940000, 0x0010000, 0x0EDC000, 0x0010000, 0xE00000E0),
    ("nsn7", 0x1950000, 0x00B6000, 0x0EEC000, 0x0070EA1, 0xE00000E0),
    ("tvmp", 0x1A06000, 0x087F000, 0x0F5D000, 0x04480B3, 0xE00000E0),
    ("nsn8", 0x2285000, 0x0072E90, 0x13A6000, 0x0061499, 0xE00000E0),
    ("nsn9", 0x22F8000, 0x00CFBC8, 0x1408000, 0x00D0000, 0xE00000E0),
    ("nsnA", 0x23C8000, 0x00CFBC8, 0x14D8000, 0x00D0000, 0xE00000E0),
    ("nsnB", 0x2498000, 0x0E18000, 0x15A8000, 0x0542000, 0xE00000E0),
    ("vmp0", 0x32B0000, 0x000EBB4, 0x1AEA000, 0x000F000, 0x60000060),
]
md = Cs(CS_ARCH_X86, CS_MODE_32)

def code_quality(off, n=200):
    chunk = data[off:off + n * 8]
    ins = list(md.disasm(chunk, 0x400000))
    if not ins: return 0.0, 0, len(ins)
    good = sum(1 for i in ins if i.mnemonic not in ("db", ".byte"))
    return good / len(ins), good, len(ins)

print("section   raw_start  vsize/rawsize   code-quality(0..1)  decoded")
for nm, va, vs, rp, rs, fl in SECTIONS:
    q, g, t = code_quality(rp + 0x2000)
    ratio = vs / rs if rs else 0
    print(f"{nm:7} {rp:#09x}  vs/raw={ratio:6.2f}      {q:5.2f}            {t}")

def off2va(off):
    for nm, va, vs, rp, rs, fl in SECTIONS:
        if rp <= off < rp + rs:
            return va + (off - rp)
    return None

for name, fo in (("NeoplePack_Bill", 0x8808C8), ("Neople Img File", 0x88463C)):
    va = off2va(fo)
    print(f"\n{name}: file={fo:#x} va={va:#x}")
    pat = struct.pack("<I", va)
    hits = []
    pos = 0
    while True:
        i = data.find(pat, pos)
        if i < 0: break
        hits.append(i); pos = i + 1
    print("  dword refs:", [hex(h) for h in hits[:12]])
    for h in hits[:4]:
        print(f"  --- code around {h:#x} (va {off2va(h)}) ---")
        for ins in md.disasm(data[h-48:h+64], off2va(h-48) or 0):
            print(f"   {ins.address:08x}  {ins.bytes.hex():<18} {ins.mnemonic:<8}{ins.op_str}")
