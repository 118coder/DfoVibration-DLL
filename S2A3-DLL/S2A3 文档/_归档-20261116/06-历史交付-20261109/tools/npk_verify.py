"""Verify the reconstructed NPK key against all 120,990 index records."""
import struct, os, glob, string, collections, json
import numpy as np

ROOT = r"E:\BaiduNetdiskDownload\70S2A3-5.382客户端\地下城与勇士"
OUT  = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out"
def u32(b,o): return struct.unpack_from("<I",b,o)[0]

KEY = (b"puchikon@neople dungeon and fighter " + b"DNF"*80)[:256]
assert len(KEY)==256, len(KEY)

files=[]
for d in ("ImagePacks","ImagePacks2","ImagePacks4","SoundPacks"):
    files += sorted(glob.glob(os.path.join(ROOT,d,"*.NPK"))) + sorted(glob.glob(os.path.join(ROOT,d,"*.npk")))

VALID = np.zeros(256,bool)
for ch in string.ascii_letters+string.digits+"/_.-+*()[]{}@#$%&,;:=!~^`'\" \\<>?|": VALID[ord(ch)]=True

tot=0; bad=0; exts=collections.Counter(); names_sample=[]; blocks=0
dirs=collections.Counter()
for p in files:
    with open(p,"rb") as f: h=f.read(32)
    if h[:16]!=b"NeoplePack_Bill\x00": continue
    cnt=u32(h,16); ds=u32(h,20); sz=os.path.getsize(p)
    if ds != 28+cnt*264+24: continue
    with open(p,"rb") as f:
        f.seek(28); buf=f.read(cnt*264)
    arr=np.frombuffer(buf,dtype=np.uint8).reshape(cnt,264)
    nm = arr[:,:256] ^ np.frombuffer(KEY,dtype=np.uint8)[None,:]
    for i in range(cnt):
        row=nm[i]; z=np.where(row==0)[0]; end=int(z[0]) if len(z) else 256
        s=bytes(row[:end]); tot+=1
        if end==0 or not VALID[row[:end]].all():
            bad+=1
            if bad<=5: print("  BAD", s[:70])
            continue
        txt=s.decode('latin1')
        dot=txt.rfind('.'); exts[txt[dot+1:].lower() if dot>0 else '']+=1
        dirs[txt.split('/')[0]]+=1
        if len(names_sample)<8: names_sample.append(txt)
    # validate offsets against real img blocks
    for i in range(cnt):
        off=u32(buf,i*264+256); size=u32(buf,i*264+260)
        if off+size<=sz: blocks+=1

print(f"\nrecords {tot}  invalid {bad}")
print("extensions:", exts.most_common(10))
print("top-level dirs:", dirs.most_common(12))
print("\nsamples:")
for s in names_sample: print("  ", s)
json.dump({"key_hex": KEY.hex()}, open(os.path.join(OUT,"npk_key.json"),"w"), indent=1)
print("\noffset/size within file bounds:", blocks, "/", tot)
