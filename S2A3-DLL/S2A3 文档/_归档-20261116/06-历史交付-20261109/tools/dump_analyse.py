"""Analyse the runtime image: is section 0 unpacked code, and how does it differ from disk?"""
import os, struct, collections

ROOT = r"E:\BaiduNetdiskDownload\70S2A3-5.382客户端\地下城与勇士"
IMG = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\dnf_runtime.img"
EXE = os.path.join(ROOT, "DNF.exe")

img = open(IMG, "rb").read()
disk = open(EXE, "rb").read()
print(f"runtime image: {len(img):,} bytes")
print(f"on-disk exe  : {len(disk):,} bytes")

SECTIONS = [("nsn0", 0x001000, 0x0D73156, 0x001000, 0x05CE6E7),
            ("nsn1", 0x0D75000, 0x03BBF07, 0x05D0000, 0x03BC000),
            ("nsn2", 0x1131000, 0x0706464, 0x098C000, 0x0463000)]

def prologues(b):
    return b.count(b"\x55\x8b\xec")

print("\nsection  RVA        vsize      captured   prologues/KB  disk prologues/KB  differs")
for nm, rva, vs, raw, rs in SECTIONS:
    if rva >= len(img):
        print(f"{nm:7}  {rva:#09x}  {vs:#09x}  (not captured)")
        continue
    have = min(vs, len(img) - rva)
    live = img[rva:rva + have]
    live_kb = max(1, have / 1024)
    diskseg = disk[raw:raw + min(rs, have)]
    disk_kb = max(1, len(diskseg) / 1024)
    same = sum(1 for a, b in zip(live[:200000], diskseg[:200000]) if a == b) / min(200000, len(live))
    print(f"{nm:7}  {rva:#09x}  {vs:#09x}  {have:>10,}   {prologues(live)/live_kb:8.3f}   "
          f"{prologues(diskseg)/disk_kb:16.3f}   {1-same:8.1%}")

# Where does the captured data end?
print(f"\ncaptured up to RVA {len(img):#x} ({(len(img))/(1<<20):.2f} MB)")

# byte-wise diff on the first 2 MB of section 0 vs the on-disk raw bytes
a = img[0x1000:0x1000 + (1 << 20)]
b = disk[0x1000:0x1000 + (1 << 20)]
diff = sum(1 for x, y in zip(a, b) if x != y)
print(f"section0 first 1MB vs disk: {diff/len(a):.1%} bytes differ")

# entropy of captured code vs disk code
import math
def ent(x):
    c = collections.Counter(x); n = len(x)
    return -sum((v/n)*math.log2(v/n) for v in c.values())
print(f"entropy captured={ent(img[0x1000:0x101000]):.3f}  disk={ent(disk[0x1000:0x101000]):.3f}")

# look for familiar strings that should survive in .text if unpacked
for s in (b"Neople", b"Pack", b"Script", b"pvf"):
    print(f"  {s!r} in captured code: {img.count(s)}")
