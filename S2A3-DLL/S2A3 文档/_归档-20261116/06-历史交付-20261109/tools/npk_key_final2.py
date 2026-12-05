"""Final NPK key resolution: suffix vote for high bytes, directory-prefix vote for low bytes."""
import struct, os, glob, string, json
import numpy as np

ROOT = r"E:\BaiduNetdiskDownload\70S2A3-5.382客户端\地下城与勇士"
OUT  = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out"
def u32(b,o): return struct.unpack_from("<I",b,o)[0]

files=[]
for d in ("ImagePacks","ImagePacks2","ImagePacks4","SoundPacks"):
    files += sorted(glob.glob(os.path.join(ROOT,d,"*.NPK"))) + sorted(glob.glob(os.path.join(ROOT,d,"*.npk")))

chunks=[]; prefixes=[]
for p in files:
    with open(p,"rb") as f: h=f.read(32)
    if h[:16]!=b"NeoplePack_Bill\x00": continue
    cnt=u32(h,16); ds=u32(h,20)
    if ds != 28+cnt*264+24: continue
    with open(p,"rb") as f:
        f.seek(28); buf=f.read(cnt*264)
    if len(buf)!=cnt*264: continue
    arr=np.frombuffer(buf,dtype=np.uint8).reshape(cnt,264)
    chunks.append(arr)
    # common ciphertext prefix length
    P = 256
    for j in range(256):
        col = arr[:,j]
        if not np.all(col==col[0]): P=j; break
    prefixes.append((P, bytes(arr[0,:P])))
A = np.concatenate(chunks, axis=0)
N = A.shape[0]
print("records:", N, "files:", len(prefixes))

NAMES = A[:, :256]

# --- high bytes: suffix-continuity vote ---
keyS = np.zeros(256, dtype=np.uint8)
for j in range(255, -1, -1):
    lo, hi = j+1, min(j+9, 256)
    m = np.all(NAMES[:, lo:hi] == keyS[None, lo:hi], axis=1)
    if m.sum() == 0:
        continue
    keyS[j] = np.bincount(NAMES[m, j], minlength=256).argmax()
print("suffix-vote 0..48:", ''.join(chr(c) if 32<=c<127 else '.' for c in keyS[:49]))

# --- low bytes: directory-prefix vote over shared prefixes ---
DIRCH = np.zeros(256, dtype=bool)
for ch in string.ascii_lowercase + string.digits + "/_-.":
    DIRCH[ord(ch)] = True
c = np.arange(256, dtype=np.uint16)[:, None]
v = np.arange(256, dtype=np.uint16)[None, :]
XM = DIRCH[(c ^ v).astype(np.uint8)].T.astype(np.int64)   # (v, c)

low = np.zeros(256, dtype=np.uint8)
for j in range(0, 64):
    hist = np.zeros(256, dtype=np.int64)
    nf = 0
    for P, C in prefixes:
        if P > j:
            hist[C[j]] += 1; nf += 1
    if nf == 0: continue
    sc = XM @ hist
    low[j] = sc.argmax()
print("prefix-vote 0..48:", ''.join(chr(c) if 32<=c<127 else '.' for c in low[:49]))

key = bytearray(keyS)
key[0:24] = bytes(low[0:24])
key = bytes(key)
print("\nfinal key 0..48:", ''.join(chr(c) if 32<=c<127 else '.' for c in key[:49]))

# --- validate ---
nm = NAMES ^ np.frombuffer(key, dtype=np.uint8)[None, :]
VALID = np.zeros(256, bool)
for ch in string.ascii_letters+string.digits+"/_.-+*()[]{}@#$%&,;:=!~^`'\" \\<>?|": VALID[ord(ch)]=True
print("\n--- first 12 names ---")
lens=[]
for i in range(12):
    row=nm[i]; z=np.where(row==0)[0]; end=int(z[0]) if len(z) else 256
    lens.append(end); print("  ", bytes(row[:end]).decode('latin1'))

z = np.where(nm==0, 0, nm)
nz = np.where(nm!=0, nm, ord('a'))
badmask = ~VALID[nz]
bad_records = badmask.any(axis=1)
print(f"\nrecords with invalid filename char: {int(bad_records.sum())} / {N}")
if bad_records.any():
    i = int(np.where(bad_records)[0][0])
    print("example:", bytes(nm[i][:60]).decode('latin1'))

ext = np.zeros(N, dtype='<U6')
for i in range(N):
    row = nm[i]
    zz = np.where(row==0)[0]; end = int(zz[0]) if len(zz) else 256
    s = bytes(row[:end])
    dot = s.rfind(b'.')
    ext[i] = s[dot+1:dot+7].decode('latin1').lower() if dot>0 else ''
import collections
print("\nextension histogram:", collections.Counter(ext).most_common(10))
json.dump({"key": key.hex()}, open(os.path.join(OUT,"npk_key.json"),"w"))
np.save(os.path.join(OUT,"npk_key.npy"), np.frombuffer(key,dtype=np.uint8))
print("\nfinal key repr:", repr(key))
