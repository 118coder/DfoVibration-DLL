"""Derive the NPK index keystream table empirically across all packages."""
import struct, os, glob, collections, json

ROOT = r"E:\BaiduNetdiskDownload\70S2A3-5.382客户端\地下城与勇士"
OUT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out"
os.makedirs(OUT, exist_ok=True)

def u32(b,o): return struct.unpack_from("<I",b,o)[0]

def npk_layout(path):
    with open(path,"rb") as f:
        head = f.read(0x40)
        if head[:16] != b"NeoplePack_Bill\x00": return None
        cnt = u32(head,16); data_start = u32(head,20)
        size = os.path.getsize(path)
        if cnt == 0 or data_start == 0 or data_start > size: return None
        # record size must be a positive integer
        for hdr in (28,):
            rem = data_start - hdr
            if rem > 0 and rem % cnt == 0:
                return dict(count=cnt, data_start=data_start, rec=rem//cnt, hdr=hdr, size=size)
    return None

files = []
for d in ("ImagePacks","ImagePacks2","ImagePacks3","ImagePacks4","SoundPacks"):
    files += glob.glob(os.path.join(ROOT,d,"*.NPK")) + glob.glob(os.path.join(ROOT,d,"*.npk"))
print("npk files:", len(files))

layouts = []
for p in files:
    try:
        L = npk_layout(p)
    except Exception as e:
        L = None
    if L: layouts.append((p,L))
print("parsed:", len(layouts))
recsizes = collections.Counter(L["rec"] for _,L in layouts)
print("record size histogram (top 10):", recsizes.most_common(10))
cnts = [L["count"] for _,L in layouts]
print("total records:", sum(cnts))

# vote the table using only the most common record size
TARGET = recsizes.most_common(1)[0][0]
votes = [collections.Counter() for _ in range(TARGET)]
nrec = 0
for p,L in layouts:
    if L["rec"] != TARGET: continue
    with open(p,"rb") as f:
        f.seek(L["hdr"]); buf = f.read(L["rec"]*L["count"])
    if len(buf) < L["rec"]*L["count"]: continue
    for i in range(L["count"]):
        rec = buf[i*L["rec"]:(i+1)*L["rec"]]
        nrec += 1
        for j,c in enumerate(rec):
            votes[j][c] += 1

print("records voted:", nrec)
table = bytearray(TARGET)
for j in range(TARGET):
    top, n = votes[j].most_common(1)[0]
    table[j] = top
    if j < 64 or j > TARGET-8:
        print(f"  [{j:3}] {top:02X} ({n} votes) {'%s' % chr(top) if 32<=top<127 else ''}")

print("\nderived table (len %d):" % len(table))
print(repr(bytes(table)))
with open(os.path.join(OUT,"npk_key.bin"),"wb") as f: f.write(table)
print("saved")
