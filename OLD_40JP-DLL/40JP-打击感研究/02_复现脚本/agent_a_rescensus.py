# -*- coding: utf-8 -*-
"""agent_a_rescensus.py - lightweight resource census of E:\\Game\\Arad40
Directory tree (top level + depth-2), extension stats per key directory,
sample 30 .ani / .ptl filenames. No file content reads.
Output: work/out/agent_a_rescensus.log
"""
import os, io, sys
from collections import Counter, defaultdict

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
ROOT = r"<GAME_DIR>"
LOG = r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\agent_a_rescensus.log"
out = open(LOG, "w", encoding="utf-8")
def P(s=""):
    out.write(s + "\n"); print(s)

P(f"RESOURCE CENSUS: {ROOT}")

# ---- top level ----
try:
    entries = sorted(os.listdir(ROOT))
except OSError as e:
    P(f"ERROR listing root: {e}"); entries = []
dirs = [e for e in entries if os.path.isdir(os.path.join(ROOT, e))]
files = [e for e in entries if os.path.isfile(os.path.join(ROOT, e))]
P(f"\n== Top-level dirs ({len(dirs)}) ==\n  " + "\n  ".join(dirs))
P(f"\n== Top-level files ({len(files)}) ==")
ext_top = Counter(os.path.splitext(f)[1].lower() or "(noext)" for f in files)
P("  " + "\n  ".join(f"{k:10s} {v}" for k, v in ext_top.most_common()))
if 0 < len(files) <= 40:
    P("  files: " + ", ".join(files))

# ---- walk whole tree: extension stats per depth-1 subtree ----
P("\n== Extension stats per depth-1 subtree (recursive) ==")
sub_stats = {}
for d in dirs:
    c = Counter(); nf = 0
    for dp, dn, fn in os.walk(os.path.join(ROOT, d)):
        for f in fn:
            nf += 1
            c[os.path.splitext(f)[1].lower() or "(noext)"] += 1
    sub_stats[d] = (nf, c)
for d, (nf, c) in sorted(sub_stats.items(), key=lambda kv: -kv[1][0]):
    tops = ", ".join(f"{k}={v}" for k, v in c.most_common(8))
    P(f"  {d:24s} files={nf:6d}  {tops}")

# ---- key subdirs: find dirs named like sprite/image/sound + any dir with .ani/.ptl ----
P("\n== Key dirs (sprite/image/sound/animation-ish, depth<=2) ==")
for dp, dn, fn in os.walk(ROOT):
    rel = os.path.relpath(dp, ROOT)
    depth = 0 if rel == "." else rel.count(os.sep) + 1
    if depth > 2:
        dn[:] = []
        continue
    name = os.path.basename(dp).lower()
    if any(k in name for k in ("sprite", "image", "sound", "ani", "effect", "particle")):
        c = Counter(os.path.splitext(f)[1].lower() or "(noext)" for f in fn)
        P(f"  {rel:40s} n={len(fn):5d}  " + ", ".join(f"{k}={v}" for k, v in c.most_common(6)))

# ---- sample .ani / .ptl (30 each, evenly across walk order) ----
def sample(ext, k=30):
    allf = []
    for dp, dn, fn in os.walk(ROOT):
        for f in fn:
            if f.lower().endswith(ext):
                allf.append(os.path.relpath(os.path.join(dp, f), ROOT))
    if not allf:
        return [], 0
    step = max(1, len(allf) // k)
    return allf[::step][:k], len(allf)

for ext in (".ani", ".ptl"):
    samp, total = sample(ext)
    P(f"\n== Sample {ext} ({len(samp)} of {total} total) ==")
    P("\n".join(f"  {s}" for s in samp))

out.close()
print("LOG done")
