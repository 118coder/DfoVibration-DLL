"""Find code referencing the script-pack strings inside DNF.exe."""
import os, struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

ROOT = r"E:\BaiduNetdiskDownload\70S2A3-5.382客户端\地下城与勇士"
data = open(os.path.join(ROOT, "DNF.exe"), "rb").read()
BASE = 0x400000
SECTIONS = [("nsn0",0x001000,0x0D73156,0x001000,0x05CE6E7),
            ("nsn1",0x0D75000,0x03BBF07,0x05D0000,0x03BC000),
            ("nsn2",0x1131000,0x0706464,0x098C000,0x0463000),
            ("nsn3",0x1838000,0x0035261,0x0DEF000,0x0036000),
            ("nsn4",0x186E000,0x00008E0,0x0E25000,0x00001D0),
            ("nsn5",0x186F000,0x00D0BE8,0x0E26000,0x00B5CD1),
            ("nsn6",0x1940000,0x0010000,0x0EDC000,0x0010000),
            ("nsn7",0x1950000,0x00B6000,0x0EEC000,0x0070EA1),
            ("tvmp",0x1A06000,0x087F000,0x0F5D000,0x04480B3),
            ("nsn8",0x2285000,0x0072E90,0x13A6000,0x0061499),
            ("nsn9",0x22F8000,0x00CFBC8,0x1408000,0x00D0000),
            ("nsnA",0x23C8000,0x00CFBC8,0x14D8000,0x00D0000),
            ("nsnB",0x2498000,0x0E18000,0x15A8000,0x0542000),
            ("vmp0",0x32B0000,0x000EBB4,0x1AEA000,0x000F000)]

md = Cs(CS_ARCH_X86, CS_MODE_32)

def va2off(va):
    rva = va - BASE
    for nm, sva, vs, srp, srs in SECTIONS:
        if sva <= rva < sva + max(vs, srs):
            d = rva - sva
            if d < srs: return srp + d
    return None

def off2va(off):
    for nm, sva, vs, srp, srs in SECTIONS:
        if srp <= off < srp + srs:
            return BASE + sva + (off - srp)
    return None

TARGETS = {
    "SCRIPT FILE LIST LOAD FAIL": 0x139b5a0,
    "!ScriptPacks": 0x139ba74,
    "DNF_SCRIPT_PACK": 0x1403e6c,
    "Script/Etc/ScreenShotPosInfo.etc": 0x13fa2ac,
    "Pack::PackSet::get failed": 0x139b0ac,
    "importAICharacterCommonScript": 0x139c6a4,
}

for name, va in TARGETS.items():
    pat = struct.pack("<I", va)
    hits, pos = [], 0
    while True:
        i = data.find(pat, pos)
        if i < 0: break
        hits.append(i); pos = i + 1
    print("=" * 100)
    print(f"{name}  va={va:#x}  refs={len(hits)} {[hex(h) for h in hits[:8]]}")
    for h in hits[:3]:
        sva = off2va(h)
        print(f"  --- around file {h:#x} (va {sva}) ---")
        start = h - 0x60
        for ins in md.disasm(data[start:h + 0x60], off2va(start) or 0):
            print(f"   {ins.address:08x}  {ins.bytes.hex():<20} {ins.mnemonic:<8}{ins.op_str}")
