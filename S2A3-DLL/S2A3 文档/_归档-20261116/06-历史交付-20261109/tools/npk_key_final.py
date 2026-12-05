"""Resolve per-position key bytes by filename-charset voting, then validate."""
import struct, os, glob, collections, string

ROOT = r"E:\BaiduNetdiskDownload\70S2A3-5.382客户端\地下城与勇士"
OUT  = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out"
def u32(b,o): return struct.unpack_from("<I",b,o)[0]

files=[]
for d in ("ImagePacks","ImagePacks2","ImagePacks4","SoundPacks"):
    files += sorted(glob.glob(os.path.join(ROOT,d,"*.NPK"))) + sorted(glob.glob(os.path.join(ROOT,d,"*.npk")))

recs=[]
for p in files:
    with open(p,"rb") as f: h=f.read(32)
    if h[:16]!=b"NeoplePack_Bill\x00": continue
    cnt=u32(h,16); ds=u32(h,20)
    if ds != 28+cnt*264+24: continue
    with open(p,"rb") as f:
        f.seek(28); buf=f.read(cnt*264)
    if len(buf)!=cnt*264: continue
    recs.append(buf)
allbuf = b"".join(recs)
print("records:", sum(len(b)//264 for b in recs))

# reliability: use suffix-continuity derivation first (positions >= 22 trusted)
key = bytearray(256)
for j in range(255,-1,-1):
    score=collections.Counter()
    lo,hi=j+1,min(j+9,256)
    for b in recs:
        for i in range(0,len(b),264):
            r=b[i:i+264]
            if any(r[t]!=key[t] for t in range(lo,hi)): continue
            score[r[j]]+=1
    if score: key[j]=score.most_common(1)[0][0]

VALID = set(x.encode() for x in string.ascii_letters+string.digits+"/_.-+*()[]{}@#$%&,;:=!~^`'\" \\<>?|^")
VALID.add(0)
def valid(v): return v in VALID

# per-position voting over all records using charset validity
key2 = bytearray(256)
for j in range(256):
    score=collections.Counter()
    for b in recs:
        for i in range(0,len(b),264):
            c=b[i+j]
            for v in range(256):
                if (c^v) in VALID: score[v]+=1
    # score[v] counts records where decrypting with v yields a filename char
    key2[j]=score.most_common(1)[0][0] if score else 0

print("trusted (suffix) 22..255 printable:", ''.join(chr(c) if 32<=c<127 else '.' for c in key[22:80]))
print("charset-vote    00..40 printable:", ''.join(chr(c) if 32<=c<127 else '.' for c in key2[0:41]))

# combine: trust suffix for >=22, charset vote for <22
key3 = bytearray(key)
for j in range(0,22): key3[j]=key2[j]

def decrypt_names(keyb):
    out=[]
    for b in recs:
        for i in range(0,len(b),264):
            r=b[i:i+264]
            nm=bytes(r[j]^keyb[j] for j in range(256))
            z=nm.find(b"\x00")
            out.append(nm if z<0 else nm[:z])
    return out

names = decrypt_names(key3)
GOODCH = set(chr(c) for c in VALID if c)
def okname(n):
    return len(n)>0 and all(chr(c) in GOODCH for c in n)
bad = [n for n in names if not okname(n)]
print(f"\nnames: {len(names)}  invalid-charset: {len(bad)}")
for n in bad[:5]: print("   BAD:", n[:80])

ends = collections.Counter()
for n in names:
    seg = n.rsplit(b".",1)
    ends[seg[1].lower() if len(seg)==2 and len(seg[1])<6 else b"?" ]+=1
print("\nextension histogram:", ends.most_common(12))
print("\nsample names:")
for n in names[:20]: print("  ", n.decode('latin1'))
print("\nkey3 =", repr(bytes(key3)))
open(os.path.join(OUT,"npk_key.bin"),"wb").write(bytes(key3))
print("saved npk_key.bin")
