"""Verify the second .ani family: fixed 44-byte records split by 4-byte markers.

Discovered by comparing a 44-byte body with a 92-byte body of the same animation:
the 92-byte one is literally `record(44) + marker(4) + record(44)`, and all the
observed body lengths satisfy `44 + 48k`.

Record layout (from the hex dumps):
    i32 x6;  u16 a; u16 b;  i32 x2;  u16 nTags; tag/taglen payload*
"""
from __future__ import annotations
import os, glob, struct, collections, json

ROOT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\pvf_extract"
OUT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\ani_probe"
TAGS = {0x07: 8, 0x08: 4, 0x09: 4, 0x0A: 1, 0x0B: 2, 0x0C: 4, 0x0D: 2, 0x17: 4}
REC = 44
MARK = 4


def header(b):
    if len(b) < 8:
        return None
    ver, pad = struct.unpack_from("<HH", b, 0)
    if ver > 0x40:
        return None
    plen = struct.unpack_from("<I", b, 4)[0]
    if not (3 <= plen <= 400) or 8 + plen > len(b):
        return None
    if not all(32 <= c < 127 for c in b[8:8 + plen]):
        return None
    return 8 + plen, ver


def parse_record_body(b, pos):
    """Walk 44-byte records separated by 4-byte markers; must end at EOF."""
    n = len(b)
    recs = 0
    while True:
        if pos + REC > n:
            return None
        q = pos + 36                      # 6*4 + 2 + 2 + 2*4 = 36
        nt = struct.unpack_from("<H", b, q)[0]
        if not (1 <= nt <= 16):
            return None
        q += 2
        for _ in range(nt):
            if q + 2 > n:
                return None
            t = struct.unpack_from("<H", b, q)[0]
            if t not in TAGS:
                return None
            q += 2 + TAGS[t]
            if q > n:
                return None
        if q != pos + REC:                 # record must be exactly 44 bytes
            return None
        recs += 1
        pos = q
        if pos == n:
            return recs
        if pos + MARK > n:
            return None
        pos += MARK                        # separator, contents not checked


def main():
    os.makedirs(OUT, exist_ok=True)
    fs = glob.glob(os.path.join(ROOT, "**", "*.ani"), recursive=True)
    main_ok = ok2 = both_fail = 0
    lens_ok = collections.Counter()
    markers = collections.Counter()
    fails = []
    # main model (frames + link) for comparison
    def main_model(b, pos):
        n = len(b)
        f = 0
        while True:
            if pos == n:
                return f
            if pos + 12 > n:
                return None
            nt = struct.unpack_from("<H", b, pos + 10)[0]
            if not (1 <= nt <= 64):
                return None
            q = pos + 12
            for _ in range(nt):
                if q + 2 > n:
                    return None
                t = struct.unpack_from("<H", b, q)[0]
                if t not in TAGS:
                    return None
                q += 2 + TAGS[t]
                if q > n:
                    return None
            f += 1
            if q == n:
                return f
            if q + 4 > n:
                return None
            pos = q + 4

    for p in fs:
        b = open(p, "rb").read()
        h = header(b)
        if not h:
            continue
        hdr, ver = h
        cnt = struct.unpack_from("<H", b, hdr)[0]
        bs = hdr + 6 + cnt * 3
        if bs > len(b):
            continue
        a = main_model(b, bs)
        c = parse_record_body(b, bs)
        if a:
            main_ok += 1
        if c:
            ok2 += 1
            body = len(b) - bs
            lens_ok[body % 48] += 1
            # record the separator bytes
            q = bs + REC
            while q + MARK <= len(b):
                markers[b[q:q + MARK].hex()] += 1
                q += REC + MARK
        if not a and not c and len(fails) < 5:
            fails.append((os.path.relpath(p, ROOT), len(b), bs))
    print(f"files: {len(fs):,}")
    print(f"  main model (frames+link): {main_ok:,}")
    print(f"  44-byte-record model   : {ok2:,}")
    print(f"\nbody length mod 48 for the record model: {dict(lens_ok.most_common(5))}")
    print(f"top separators: {dict(markers.most_common(6))}")
    if fails:
        print("still failing examples:")
        for rel, n, bs in fails:
            print(f"   {rel}  size={n} body_at={bs}")
    with open(os.path.join(OUT, "record_family.json"), "w") as f:
        json.dump({"main_ok": main_ok, "record_ok": ok2,
                   "mod48": dict(lens_ok), "markers": dict(markers.most_common(10))},
                  f, indent=1)


main()
