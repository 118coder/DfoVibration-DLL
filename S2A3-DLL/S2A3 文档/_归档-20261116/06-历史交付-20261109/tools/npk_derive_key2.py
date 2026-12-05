"""Verify NPK layout (rec=264, trailer=24) and derive the true keystream."""
import struct, os, glob, collections, json

ROOT = r"E:\BaiduNetdiskDownload\70S2A3-5.382客户端\地下城与勇士"
OUT  = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out"

def u32(b,o): return struct.unpack_from("<I",b,o)[0]

files = []
for d in ("ImagePacks","ImagePacks2","ImagePacks4","SoundPacks"):
    files += sorted(glob.glob(os.path.join(ROOT,d,"*.NPK")))
    files += sorted(glob.glob(os.path.join(ROOT,d,"*.npk")))

ok=[]; bad=[]
for p in files:
    try:
        with open(p,"rb") as f: h=f.read(32)
        if h[:16]!=b"NeoplePack_Bill\x00": bad.append((p,"magic")); continue
        cnt=u32(h,16); ds=u32(h,20); sz=os.path.getsize(p)
        expect = 28 + cnt*264 + 24
        if ds==expect and ds<=sz: ok.append((p,cnt,ds,sz))
        else: bad.append((p,f"cnt={cnt} ds={ds} expect={expect} size={sz}"))
    except Exception as e: bad.append((p,str(e)))

print(f"layout OK: {len(ok)}  mismatched: {len(bad)}")
for p,why in bad[:8]: print("  BAD", os.path.basename(p), why)
print("total records:", sum(c for _,c,_,_ in ok))

# derive table from positions >= 96 (almost always padding)
votes=[collections.Counter() for _ in range(256)]
nrec=0
for p,cnt,ds,sz in ok:
    with open(p,"rb") as f:
        f.seek(28); buf=f.read(cnt*264)
    if len(buf)<cnt*264: continue
    for i in range(cnt):
        rec=buf[i*264:(i+1)*264]; nrec+=1
        for j in range(96,256):
            votes[j][rec[j]]+=1
print("records:",nrec)
table=bytearray(256)
for j in range(256):
    if votes[j]:
        table[j]=votes[j].most_common(1)[0][0]
    else:
        table[j]=0
seg=bytes(table[96:256])
print("\ntable[96:256]:", repr(seg[:80]))
with open(os.path.join(OUT,"npk_key_partial.bin"),"wb") as f: f.write(table)
print("\nDNF-run check: table[96..108] =", table[96:108].hex(), "period3?", seg[:9])
