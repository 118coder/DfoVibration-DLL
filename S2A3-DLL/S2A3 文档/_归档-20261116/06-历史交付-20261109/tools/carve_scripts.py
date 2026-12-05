"""Carve DNF script text out of the captured client heaps.

The arena holds decoded script files separated by NUL padding and has no
"#PVF_File" header, so we split on NUL runs and keep blocks that look like DNF
script sections.
"""
from __future__ import annotations
import glob, os, re, sys, collections, json

CAP = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\capture_live"
OUT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\pvf_scripts"

SECTION = re.compile(rb"^\[[a-z][a-z0-9 _/]*\]", re.I)
NULRUN = re.compile(rb"\x00{4,}")


def looks_like_script(b: bytes) -> bool:
    if len(b) < 32:
        return False
    head = b.lstrip(b"\x00")
    if not head.startswith(b"["):
        return False
    printable = sum(1 for x in b[:2000] if 9 <= x <= 13 or 32 <= x < 127 or x >= 0x80)
    return printable / min(len(b), 2000) > 0.85


def main():
    os.makedirs(OUT, exist_ok=True)
    total_blocks = 0
    written = 0
    stats = collections.Counter()
    index = []
    for p in sorted(glob.glob(os.path.join(CAP, "*.bin"))):
        data = open(p, "rb").read()
        if b"[static data]" not in data and b"[level info]" not in data:
            continue
        parts = NULRUN.split(data)
        for i, blk in enumerate(parts):
            total_blocks += 1
            if not looks_like_script(blk):
                continue
            # keep only real sections
            secs = SECTION.findall(blk[:400])
            if not secs:
                continue
            name = f"{os.path.basename(p)[7:19]}_{i:05d}.txt"
            path = os.path.join(OUT, name)
            with open(path, "wb") as f:
                f.write(blk)
            written += 1
            stats[secs[0].decode("latin1").lower()] += 1
            index.append({"file": name, "src": os.path.basename(p), "block": i,
                          "size": len(blk), "first_section": secs[0].decode("latin1")})
    print(f"blocks scanned: {total_blocks:,}")
    print(f"scripts written: {written:,} -> {OUT}")
    print("top first-sections:")
    for k, v in stats.most_common(15):
        print(f"   {v:6}  {k}")
    with open(os.path.join(OUT, "_index.json"), "w", encoding="utf-8") as f:
        json.dump(index, f, indent=1)


main()
