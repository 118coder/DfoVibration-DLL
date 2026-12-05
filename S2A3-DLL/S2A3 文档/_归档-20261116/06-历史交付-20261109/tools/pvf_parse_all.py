"""Parse the extracted script tree into structured JSON.

Produces one JSON per family (skills / items / quests / etc) plus a summary,
so the game's data model is usable without touching the binary formats.
"""
from __future__ import annotations
import os, sys, json, glob, collections, time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dnf.script import Script

SRC = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\pvf_extract"
DEST = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\pvf_parsed"

FAMILIES = {
    "skills": ("skill/**/*.skl",),
    "items": ("stackable/**/*.stk",),
    "quests": ("quest/**/*.qst",),
    "equipment": ("equipment/**/*.equ",),
    "etc": ("etc/**/*.etc", "etc/**/*.lst"),
    "monsters": ("monster/**/*.mob",),
    "maps": ("map/**/*.map",),
    "dungeons": ("dungeon/**/*.dgn",),
}


def main():
    os.makedirs(DEST, exist_ok=True)
    summary = {}
    t0 = time.time()
    for fam, patterns in FAMILIES.items():
        files = []
        for pat in patterns:
            files.extend(glob.glob(os.path.join(SRC, pat), recursive=True))
        files = sorted(set(files))
        out = {}
        keys = collections.Counter()
        errs = 0
        for p in files:
            rel = os.path.relpath(p, SRC).replace("\\", "/")
            try:
                s = Script(open(p, "rb").read(), rel)
                d = s.to_dict()
                out[rel] = d
                keys.update(d.keys())
            except Exception:
                errs += 1
        if out:
            with open(os.path.join(DEST, fam + ".json"), "w", encoding="utf-8") as f:
                json.dump(out, f, ensure_ascii=False)
        summary[fam] = {"files": len(files), "parsed": len(out), "errors": errs,
                        "top_keys": [k for k, _ in keys.most_common(20)]}
        print(f"{fam:11} files={len(files):>6,}  parsed={len(out):>6,}  "
              f"errors={errs}  keys={len(keys)}")

    with open(os.path.join(DEST, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    print(f"\n{time.time()-t0:.0f}s -> {DEST}")


main()
