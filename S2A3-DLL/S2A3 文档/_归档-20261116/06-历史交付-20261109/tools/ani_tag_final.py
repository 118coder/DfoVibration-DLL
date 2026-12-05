"""Re-run tag convergence for the .ani files the three-family parser still misses.

The earlier convergence (round 4) ran when the record/group families were
unknown, so many "blocking tags" were really misalignment artefacts.  Now that
all three body families and the version-dependent prefixes are known, a blocking
tag is much more likely to be a genuine tag whose payload size is missing.

Runs incremental convergence again, one tag at a time.
"""
from __future__ import annotations
import os, glob, struct, collections, json

ROOT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\pvf_extract"
OUT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\ani_probe"
TAGS = {0x07: 8, 0x08: 4, 0x09: 4, 0x0A: 1, 0x0B: 2, 0x0C: 4, 0x0D: 2, 0x17: 4}
REC, MARK, GROUP = 44, 4, 26
MAX_TEST = 900


# --- walkers: return ('ok', n) | ('blocked', tag) | None -------------------
def walk_frames(b, p, sizes):
    n = len(b)
    f = 0
    while True:
        if p == n:
            return ("ok", f) if f else None
        if p + 12 > n:
            return None
        nt = struct.unpack_from("<H", b, p + 10)[0]
        if not (1 <= nt <= 64):
            return None
        q = p + 12
        for _ in range(nt):
            if q + 2 > n:
                return None
            t = struct.unpack_from("<H", b, q)[0]
            if t not in sizes:
                return ("blocked", t)
            q += 2 + sizes[t]
            if q > n:
                return None
        f += 1
        if q == n:
            return ("ok", f)
        if q + 4 > n:
            return None
        p = q + 4


def walk_records(b, p, sizes):
    n = len(b)
    r = 0
    while True:
        if p + REC > n:
            return None
        q = p + 36
        nt = struct.unpack_from("<H", b, q)[0]
        if not (1 <= nt <= 16):
            return None
        q += 2
        for _ in range(nt):
            if q + 2 > n:
                return None
            t = struct.unpack_from("<H", b, q)[0]
            if t not in sizes:
                return ("blocked", t)
            q += 2 + sizes[t]
            if q > n:
                return None
        if q != p + REC:
            return None
        r += 1
        p = q
        if p == n:
            return ("ok", r)
        if p + MARK > n:
            return None
        p += MARK


def walk_groups(b, p, sizes):
    n = len(b)
    f = 0
    while p < n:
        while p + 2 <= n and struct.unpack_from("<H", b, p)[0] == 0x000E:
            p += GROUP
            if p > n:
                return None
        if p + 14 > n:
            return None
        nt = struct.unpack_from("<H", b, p + 12)[0]
        if not (1 <= nt <= 16):
            return None
        q = p + 14
        for _ in range(nt):
            if q + 2 > n:
                return None
            t = struct.unpack_from("<H", b, q)[0]
            if t not in sizes:
                return ("blocked", t)
            q += 2 + sizes[t]
            if q > n:
                return None
        f += 1
        if f > 4000:
            return None
        p = q
    return ("ok", f) if p == n else None


WALKERS = (("frames", walk_frames), ("records", walk_records), ("groups", walk_groups))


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


def starts_of(b, hdr, cnt):
    out = []
    for base in (6, 4):
        s = hdr + base + cnt * 3
        out.extend((s, s + 26))
    return out


def classify(b, hdr, cnt, sizes):
    """('ok', fam) | ('blocked', tag) | (None, None)"""
    blocked = None
    for s in starts_of(b, hdr, cnt):
        if not (0 <= s < len(b)):
            continue
        for fam, w in WALKERS:
            r = w(b, s, sizes)
            if r and r[0] == "ok":
                return ("ok", fam)
            if r and r[0] == "blocked" and blocked is None:
                blocked = r[1]
    if blocked is not None:
        return ("blocked", blocked)
    # group family needs its own start scan
    base = hdr + 6 + cnt * 3
    for d in range(0, 41):
        s = base + d
        if not (0 < s < len(b)):
            break
        r = walk_groups(b, s, sizes)
        if r and r[0] == "ok":
            return ("ok", "groups")
        if r and r[0] == "blocked" and blocked is None:
            blocked = r[1]
    if blocked is not None:
        return ("blocked", blocked)
    return (None, None)


def main():
    os.makedirs(OUT, exist_ok=True)
    files = []
    for p in glob.glob(os.path.join(ROOT, "**", "*.ani"), recursive=True):
        b = open(p, "rb").read()
        h = header(b)
        if not h:
            continue
        files.append((p, b, h[0], struct.unpack_from("<H", b, h[0])[0]))
    print(f"files {len(files):,}")

    known = dict(TAGS)
    for it in range(12):
        ok = blocked = other = 0
        blockers = collections.Counter()
        for p, b, hdr, cnt in files:
            st, val = classify(b, hdr, cnt, known)
            if st == "ok":
                ok += 1
            elif st == "blocked":
                blocked += 1
                blockers[val] += 1
            else:
                other += 1
        print(f"\niter {it}: ok={ok:,} blocked={blocked:,} other={other:,} tags={len(known)}")
        if not blockers:
            break
        best = None
        for t, c in blockers.most_common(8):
            group = [(p, b, hdr, cnt) for p, b, hdr, cnt in files
                     if classify(b, hdr, cnt, known) == ("blocked", t)][:MAX_TEST]
            if len(group) < 40:
                continue
            for s in range(0, 65):
                trial = dict(known)
                trial[t] = s
                good = 0
                for p, b, hdr, cnt in group:
                    st, _ = classify(b, hdr, cnt, trial)
                    if st == "ok":
                        good += 1
                if best is None or good > best[0]:
                    best = (good, t, s, len(group))
            print(f"   tag 0x{t:04X} group={len(group):,} best={best}")
        if not best or best[0] < 0.5 * best[3]:
            print("   no confident pick, stopping")
            break
        good, t, s, gs = best
        known[t] = s
        print(f"   + tag 0x{t:04X} -> {s} bytes ({good:,}/{gs:,})")

    ok = sum(1 for p, b, hdr, cnt in files if classify(b, hdr, cnt, known)[0] == "ok")
    print(f"\nfinal ok {ok:,} / {len(files):,} = {100*ok/len(files):.1f}%")
    print("table:", {hex(k): v for k, v in sorted(known.items())})
    with open(os.path.join(OUT, "tag_table_final.json"), "w") as f:
        json.dump({"table": {hex(k): v for k, v in sorted(known.items())},
                   "ok": ok, "total": len(files)}, f, indent=1)


main()
