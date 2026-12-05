"""Vectorized resolution of the NPK keystream + full validation."""
import struct, os, glob, collections, string, sys
import numpy as np

ROOT = r"E:\BaiduNetdiskDownload\70S2A3-5.382客户端\地下城与勇士"
OUT  = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out"
def u32(b,o): return struct.unpack_from("<I",b,o)[0]

files=[]
for d in ("ImagePacks","ImagePacks2","ImagePacks4","SoundPacks"):
    files += sorted(glob.glob(os.path.join(ROOT,d,"*.NPK"))) + sorted(glob.glob(os.path.join(ROOT,d,"*.npk")))

chunks=[]; file_recs=[]
for p in files:
    with open(p,"rb") as f: h=f.read(32)
    if h[:16]!=b"NeoplePack_Bill\x00": continue
    cnt=u32(h,16); ds=u32(h,20)
    if ds != 28+cnt*264+24: continue
    with open(p,"rb") as f:
        f.seek(28); buf=f.read(cnt*264)
    if len(buf)!=cnt*264: continue
    chunks.append(np.frombuffer(buf,dtype=np.uint8).reshape(cnt,264))
    file_recs.append(p)
A = np.concatenate(chunks, axis=0)
N = A.shape[0]
print("records:", N, "files:", len(file_recs))

# count matrix: for each position, byte histogram
HIST = np.zeros((256,256), dtype=np.int64)
for j in range(256):
    HIST[j] = np.bincount(A[:,j], minlength=256)

VALID = np.zeros(256, dtype=bool)
for ch in string.ascii_letters+string.digits+"/_.-+*()[]{}@#$%&,;:=!~^`'\" \\<>?|":
    VALID[ord(ch)] = True
VALID[0]=True

# score[v] for position j = sum_c HIST[j,c] * VALID[c^v]
def score_pos(j):
    v_idx = np.arange(256, dtype=np.uint16)
    # XOR table: XORV[c,v] = c^v
    c = np.arange(256, dtype=np.uint16)[:,None]
    v = np.arange(256, dtype=np.uint16)[None,:]
    validmap = VALID[(c ^ v).astype(np.uint8)]          # 256x256 bool
    return validmap.T.astype(np.int64) @ HIST[j]         # shape (256,)

XA = None
def xormap():
    c = np.arange(256, dtype=np.uint16)[:,None]
    v = np.arange(256, dtype=np.uint16)[None,:]
    return VALID[(c ^ v).astype(np.uint8)].T.astype(np.int64)  # (v,c)

XM = xormap()
SCORES = np.zeros((256,256), dtype=np.int64)
for j in range(256):
    SCORES[j] = XM @ HIST[j]

key = SCORES.argmax(axis=1).astype(np.uint8)
print("\ncharset-vote key 0..48:", ''.join(chr(c) if 32<=c<127 else '.' for c in key[:49]))

# suffix-continuity (trusted for high positions)
keyS = np.zeros(256, dtype=np.uint8)
for j in range(255,-1,-1):
    lo,hi = j+1, min(j+9,256)
    m = np.all(A[:, lo:hi] == keyS[None, lo:hi], axis=1) if hi>lo else np.ones(N,bool)
    if m.sum()==0: continue
    cnts = np.bincount(A[m, j], minlength=256)
    keyS[j] = cnts.argmax()
print("suffix-vote   0..48:", ''.join(chr(c) if 32<=c<127 else '.' for c in keyS[:49]))

for name, k in (("charset",key),("suffix",keyS)):
    nm = A ^ k[None,:]
    print(f"\n[{name}] first 6 names:")
    for i in range(6):
        row = nm[i]
        z = row.argmin() if False else np.where(row==0)[0]
        end = int(z[0]) if len(z) else 256
        print("   ", bytes(row[:end]).decode('latin1'))

np.save(os.path.join(OUT,"npk_A.npy"), A)
np.save(os.path.join(OUT,"npk_key_charset.npy"), key)
np.save(os.path.join(OUT,"npk_key_suffix.npy"), keyS)
