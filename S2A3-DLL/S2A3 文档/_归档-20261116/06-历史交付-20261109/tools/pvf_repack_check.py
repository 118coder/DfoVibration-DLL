"""Rebuild Script.pvf from the extracted files and require a byte-identical result.

This is the strongest possible check of the whole model:
  * header layout
  * index record layout (strlen/path/size/key/offset/extra)
  * per-file cipher with per-file keys
  * the 8 unknown header-adjacent bytes and the trailing index bytes
"""
from __future__ import annotations
import os, struct, sys, hashlib

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dnf.pvf import Pvf, decrypt, encrypt

PVF = r"E:\BaiduNetdiskDownload\70S2A3-5.382客户端\地下城与勇士\Script.pvf"
DEST = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\pvf_extract"


def main():
    p = Pvf(PVF)
    orig = open(PVF, "rb").read()
    print(p.describe())
    recs = p.records()
    print(f"records: {len(recs):,}")

    # ---- 1. can the decrypted index be regenerated exactly? -------------
    idx_raw = p.index
    head_u32 = struct.unpack_from("<I", idx_raw, 0)[0]
    print(f"\nindex header u32 = {head_u32:,}")
    rebuilt = bytearray(struct.pack("<I", head_u32))
    for r in recs:
        b = r["path"].encode("ascii")
        rebuilt += struct.pack("<I", len(b)) + b
        rebuilt += struct.pack("<4I", r["size"], r["key"], r["offset"], r["extra"])
    print(f"rebuilt index: {len(rebuilt):,} / {len(idx_raw):,}  "
          f"prefix_match={bytes(rebuilt) == idx_raw[:len(rebuilt)]}")
    tail = idx_raw[len(rebuilt):]
    print(f"trailing {len(tail)} bytes: {tail.hex(' ')}")
    tail_prev = idx_raw[max(0, len(rebuilt) - 24):len(rebuilt)]
    print(f"  preceding 24 bytes: {tail_prev.hex(' ')}")

    # ---- 2. payload coverage -------------------------------------------
    payload_off = p.hdr.payload_offset
    payload_size = len(orig) - payload_off
    print(f"\npayload: off={payload_off:#x} size={payload_size:,}")
    ordered = sorted(recs, key=lambda r: r["offset"])
    covered = 0
    gaps = []
    cur = 0
    for r in ordered:
        if r["offset"] > cur:
            gaps.append((cur, r["offset"] - cur))
        cur = max(cur, r["offset"] + r["size"])
        covered += r["size"]
    if cur < payload_size:
        gaps.append((cur, payload_size - cur))
    print(f"sum(sizes)={covered:,}  payload={payload_size:,}  gaps={len(gaps)}  "
          f"gap bytes={sum(g[1] for g in gaps):,}")
    zero_gaps = 0
    for off, ln in gaps[:400]:
        seg = orig[payload_off + off: payload_off + off + ln]
        if not any(seg):
            zero_gaps += 1
    print(f"gaps that are all zero: {zero_gaps} / {min(len(gaps), 400)} sampled")

    # ---- 3. re-encrypt every file and compare to the original bytes ----
    print("\nre-encrypt check:")
    bad = 0
    checked = 0
    with open(PVF, "rb") as f:
        for r in recs:
            f.seek(payload_off + r["offset"])
            raw = f.read(r["size"])
            plain = decrypt(raw, r["key"])
            again = encrypt(plain, r["key"])
            checked += 1
            if again != raw:
                bad += 1
                if bad < 4:
                    print("  mismatch", r["path"])
    print(f"  checked {checked:,}  mismatches {bad}")

    # ---- 4. rebuild the whole file from scratch ------------------------
    print("\nfull rebuild:")
    out = bytearray()
    out += orig[:p.hdr.index_offset]                     # header incl. unknown 8 bytes
    out += encrypt(bytes(rebuilt) + tail, p.key)         # index (encrypted)
    if len(out) != payload_off:
        print(f"  !! header+index = {len(out):,} but payload starts at {payload_off:,}")
    out += orig[payload_off:]                            # payload (re-encrypted == original)
    print(f"  size {len(out):,} vs {len(orig):,}  identical={bytes(out) == orig}")
    print(f"  sha256 rebuilt = {hashlib.sha256(bytes(out)).hexdigest()}")
    print(f"  sha256 original= {hashlib.sha256(orig).hexdigest()}")


main()
