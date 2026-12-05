"""PE summary: sections, imports, entry, protection indicators."""
import os, struct, sys

ROOT = r"E:\BaiduNetdiskDownload\70S2A3-5.382客户端\地下城与勇士"

def parse(path):
    d = open(path,"rb").read()
    e = struct.unpack_from("<I", d, 0x3C)[0]
    assert d[e:e+4]==b"PE\0\0"
    coff = e+4
    machine, nsec = struct.unpack_from("<HH", d, coff)
    tds = struct.unpack_from("<I", d, coff+4)[0]
    opt = coff+20
    optsz = struct.unpack_from("<H", d, coff+16)[0]
    magic = struct.unpack_from("<H", d, opt)[0]
    pe32p = magic == 0x20b
    image_base = struct.unpack_from("<Q" if pe32p else "<I", d, opt+24 if pe32p else opt+28)[0]
    entry = struct.unpack_from("<I", d, opt+16)[0]
    # data directories
    ddoff = opt + (112 if pe32p else 96)
    ndd = struct.unpack_from("<I", d, opt + (108 if pe32p else 92))[0]
    dirs = [struct.unpack_from("<II", d, ddoff+8*i) for i in range(min(ndd,16))]
    secs=[]
    s = opt+optsz
    for i in range(nsec):
        o=s+i*40
        nm = d[o:o+8].rstrip(b"\0").decode("latin1")
        vs,va,rs,rp = struct.unpack_from("<IIII", d, o+8)
        ch = struct.unpack_from("<I", d, o+36)[0]
        secs.append((nm,va,vs,rp,rs,ch))
    def r2o(rva):
        for nm,va,vs,rp,rs,ch in secs:
            if va <= rva < va+max(vs,rs):
                return rp+(rva-va)
        return None
    imports=[]
    irva, isz = dirs[1]
    if irva:
        o = r2o(irva)
        if o:
            while True:
                ol,ts,fc,nrva,ft = struct.unpack_from("<5I", d, o)
                if ol==0 and nrva==0: break
                no = r2o(nrva)
                name = d[no:d.index(b"\0",no)].decode("latin1") if no else "?"
                imports.append(name)
                o += 20
                if len(imports)>200: break
    return dict(path=path, size=len(d), image_base=image_base, entry=entry,
                nsec=nsec, secs=secs, imports=imports, timestamp=tds)

for f in ("DNF.exe","nengine.dll"):
    p=parse(os.path.join(ROOT,f))
    print("="*90)
    print(f"{f}  size={p['size']:,} base={p['image_base']:#x} entry={p['entry']:#x} ts={p['timestamp']:#x}")
    for nm,va,vs,rp,rs,ch in p["secs"]:
        print(f"   {nm:10} va={va:#09x} vsz={vs:#09x} raw={rp:#09x} rawsz={rs:#09x} flags={ch:#010x}")
    print("   imports:", ", ".join(p["imports"][:40]) or "(none)")
