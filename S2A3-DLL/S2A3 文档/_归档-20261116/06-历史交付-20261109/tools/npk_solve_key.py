"""Derive the NPK keystream by suffix-continuity voting over 120,990 records."""
import struct, os, glob, collections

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
    if len(buf)<cnt*264: continue
    for i in range(cnt):
        recs.append(buf[i*264:(i+1)*264])
print("records:", len(recs))

# published DNF key (reference for tie-breaks / diagnostics)
PUB = (b"puchikon@neople dungeonandfighter " + b"DNF"*74)

key = bytearray(256)
for j in range(255,-1,-1):
    score=collections.Counter()
    lo, hi = j+1, min(j+9,256)
    for r in recs:
        # record must already match derived key on the following window (=> padding there)
        if any(r[t]!=key[t] for t in range(lo,hi)): continue
        score[r[j]] += 1
    if not score:
        key[j]=0; continue
    top, n = score.most_common(1)[0]
    key[j]=top

s = bytes(key)
print("\nderived key repr:")
print(repr(s))
print("\nprintable view:")
print(''.join(chr(c) if 32<=c<127 else '.' for c in s))
print("\ncompare to published key with shift:")
print(''.join(chr(c) if 32<=c<127 else '.' for c in PUB))

# how many records have a "plausible" decrypted name?
import string
OK = set(string.ascii_letters+string.digits+"/_.-+*()[]{}@#$%&,;:=!~^`'\" \\<>?|")
def dec(r):
    return bytes(r[i]^s[i%256] for i in range(256))
names=[dec(r) for r in recs]
bad=0
for nm in names:
    z = nm.find(b"\x00")
    body = nm if z<0 else nm[:z]
    if body and not all(chr(c) in OK for c in body[0:1]):
        bad+=1
print("\nrecords whose name[0] is not path-char:", bad)

lens=[ (nm.find(b'\0') if nm.find(b'\0')>=0 else 256) for nm in names]
print("name length min/max/avg:", min(lens), max(lens), sum(lens)/len(lens))
print("shortest 5 names:", [names[lens.index(x)] for x in sorted(set(lens))[:5]])
