"""Find DNF.exe code referencing archive-format strings."""
import struct, os, sys

ROOT = r"E:\BaiduNetdiskDownload\70S2A3-5.382客户端\地下城与勇士"
sys.path.insert(0, os.path.dirname(__file__))
from pe_probe import PE

pe = PE(os.path.join(ROOT, "DNF.exe"))
print("image base", hex(pe.image_base), "entry", hex(pe.entry))
for s in pe.sections:
    print(f"  {s['name']:10} va={s['va']:#08x} vsize={s['vsize']:#08x} raw={s['raw']:#08x} rawsize={s['rawsize']:#08x}")

text = next(s for s in pe.sections if s["name"] == ".text")
tstart, tend = text["raw"], text["raw"] + text["rawsize"]

finds = {}
for needle in (b"NeoplePack_Bill", b"Neople Img File", b"Script.pvf", b".img", b"ImagePacks"):
    pos=0; offs=[]
    while True:
        i = pe.data.find(needle, pos)
        if i<0: break
        offs.append(i); pos=i+1
    finds[needle]=offs[:10]
    print(needle, [hex(o) for o in offs[:10]])

for needle in (b"NeoplePack_Bill", b"Neople Img File"):
    for fo in finds[needle]:
        va = pe.va(fo)
        if va is None: continue
        pat = struct.pack("<I", va)
        hits=[]; pos=0
        while True:
            i = pe.data.find(pat, pos)
            if i<0: break
            if tstart <= i < tend: hits.append(i)
            pos=i+1
        print(f"\n{needle} @{fo:#x} va={va:#x} push-sites={[hex(h) for h in hits]}")
        for h in hits[:4]:
            base=h-48
            seg=pe.data[base:h+112]
            for j in range(0,len(seg),16):
                row=seg[j:j+16]
                print(f"   {base+j:06x}  {' '.join(f'{c:02X}' for c in row)}")
            print()
