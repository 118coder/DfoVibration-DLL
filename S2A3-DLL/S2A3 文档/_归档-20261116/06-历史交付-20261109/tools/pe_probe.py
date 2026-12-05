"""Minimal PE parser + find code that pushes a data address (x86 push imm32)."""
import struct, os, sys

ROOT = r"E:\BaiduNetdiskDownload\70S2A3-5.382客户端\地下城与勇士"

class PE:
    def __init__(self, path):
        self.path = path
        self.data = open(path, "rb").read()
        d = self.data
        e_lfanew = struct.unpack_from("<I", d, 0x3C)[0]
        assert d[e_lfanew:e_lfanew+4] == b"PE\0\0", "not PE"
        coff = e_lfanew + 4
        self.machine, self.nsec = struct.unpack_from("<HH", d, coff)
        opt_size = struct.unpack_from("<H", d, coff + 16)[0]
        opt = coff + 20
        self.magic = struct.unpack_from("<H", d, opt)[0]
        self.image_base = struct.unpack_from("<I", d, opt + 28)[0]
        self.size_of_image = struct.unpack_from("<I", d, opt + 56)[0]
        self.entry = struct.unpack_from("<I", d, opt + 16)[0]
        self.sections = []
        sec = opt + opt_size
        for i in range(self.nsec):
            off = sec + i * 40
            name = d[off:off+8].rstrip(b"\0").decode("latin1")
            vsize, va, rawsize, rawptr = struct.unpack_from("<IIII", d, off+8)
            chars = struct.unpack_from("<I", d, off+36)[0]
            self.sections.append(dict(name=name, va=va, vsize=vsize, raw=rawptr, rawsize=rawsize, chars=chars))

    def rva_to_off(self, rva):
        for s in self.sections:
            if s["va"] <= rva < s["va"] + max(s["vsize"], s["rawsize"]):
                return s["raw"] + (rva - s["va"])
        return None

    def off_to_rva(self, off):
        for s in self.sections:
            if s["raw"] <= off < s["raw"] + s["rawsize"]:
                return s["va"] + (off - s["raw"])
        return None

    def va(self, off):
        rva = self.off_to_rva(off)
        return None if rva is None else self.image_base + rva

pe = PE(os.path.join(ROOT, "nengine.dll"))
print("image base", hex(pe.image_base), "entry", hex(pe.entry), "machine", hex(pe.machine))
for s in pe.sections:
    print(f"  {s['name']:10} va={s['va']:#08x} vsize={s['vsize']:#08x} raw={s['raw']:#08x} rawsize={s['rawsize']:#08x} chars={s['chars']:#x}")

targets = {
    "NeoplePack_Bill": 0x6868C,
}
for name, fo in targets.items():
    va = pe.va(fo)
    print(f"\n{name} file_off={fo:#x} va={va:#x}")
    needle = struct.pack("<I", va)
    hits = []
    pos = 0
    text = next(s for s in pe.sections if s["name"] == ".text")
    tstart, tend = text["raw"], text["raw"] + text["rawsize"]
    while True:
        i = pe.data.find(needle, pos)
        if i < 0 or i > tend: break
        if tstart <= i < tend:
            hits.append(i)
        pos = i + 1
    print("  push-imm32 sites in .text:", [hex(h) for h in hits])
    for h in hits:
        print(f"  --- around {h:#x} ---")
        base = h - 64
        seg = pe.data[base:h+96]
        for j in range(0, len(seg), 16):
            row = seg[j:j+16]
            print(f"   {base+j:06x}  {' '.join(f'{c:02X}' for c in row)}")
