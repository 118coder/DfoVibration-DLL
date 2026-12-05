"""Extract every file from Script.pvf.

Index:  u32 strlen; path; u32 size; u32 key; u32 offset; u32 extra
Cipher: plain = ROR32(cipher ^ key, 6)   (per 32-bit LE word)
"""
from __future__ import annotations
import os, sys, argparse, hashlib, json, time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dnf.pvf import Pvf, decrypt

PVF = r"E:\BaiduNetdiskDownload\70S2A3-5.382客户端\地下城与勇士\Script.pvf"
DEST = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\pvf_extract"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pvf", default=PVF)
    ap.add_argument("--dest", default=DEST)
    ap.add_argument("--limit", type=int, default=0, help="0 = all")
    args = ap.parse_args()

    p = Pvf(args.pvf)
    print(p.describe())
    recs = p.records()
    print(f"records: {len(recs):,}")
    if args.limit:
        recs = recs[:args.limit]
    os.makedirs(args.dest, exist_ok=True)

    t0 = time.time()
    written = 0
    total = 0
    fails = 0
    manifest = []
    with open(args.pvf, "rb") as f:
        for i, r in enumerate(recs):
            dest = os.path.join(args.dest, r["path"].replace("/", os.sep))
            try:
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                f.seek(p.hdr.payload_offset + r["offset"])
                raw = f.read(r["size"])
                if len(raw) != r["size"]:
                    fails += 1
                    continue
                data = decrypt(raw, r["key"])
                with open(dest, "wb") as o:
                    o.write(data)
                written += 1
                total += len(data)
                manifest.append([r["path"], r["size"], f"{r['key']:08x}",
                                 hashlib.sha256(data).hexdigest()[:16]])
            except OSError as e:
                fails += 1
                if fails < 6:
                    print("  fail", r["path"], e)
            if (i + 1) % 20000 == 0:
                print(f"  {i+1:,}/{len(recs):,}  {time.time()-t0:.0f}s")

    with open(os.path.join(args.dest, "_manifest.json"), "w", encoding="utf-8") as m:
        json.dump(manifest, m)
    print(f"\nwritten {written:,} files, {total:,} bytes, {fails} failures, "
          f"{time.time()-t0:.0f}s -> {args.dest}")


main()
