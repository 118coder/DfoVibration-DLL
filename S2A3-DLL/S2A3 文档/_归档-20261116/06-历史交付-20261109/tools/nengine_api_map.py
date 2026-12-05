"""Group nengine's 2145 exports by class to reconstruct the engine's API surface."""
import os, re, collections, json

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "out", "nengine_exports.txt")

rows = []
with open(SRC, encoding="utf-8") as f:
    for line in f:
        line = line.rstrip("\n")
        if not line: continue
        addr, name = line.split("\t", 1)
        rows.append((int(addr, 16), name))

CLS = re.compile(r"[@?]([A-Za-z_][A-Za-z0-9_]*?)(?:@nengine@@|@@)")
classes = collections.defaultdict(list)
globals_ = []
for addr, name in rows:
    m = CLS.search(name)
    if m:
        classes[m.group(1)].append((addr, name))
    else:
        globals_.append((addr, name))

print(f"exports={len(rows)}  classes={len(classes)}  free/global={len(globals_)}")
print("\n" + "=" * 100)
print("ENGINE CLASSES (by number of exported members)")
for cls, items in sorted(classes.items(), key=lambda kv: -len(kv[1]))[:60]:
    print(f"  {cls:28} {len(items):4}")
if globals_:
    print("\n" + "=" * 100)
    print("FREE / GLOBAL FUNCTIONS")
    for a, n in sorted(globals_)[:120]:
        print(f"  {a:#010x}  {n}")

# asset-pipeline specific search
print("\n" + "=" * 100)
print("ASSET / FILE / PACK related exports")
PAT = re.compile(r"(Img|Image|Spr|Npk|File|Pack|Load|Open|Read|Write|Text|Font|Sound|Ani|Graphic|Loader|Manager|Script)", re.I)
sel = [(a, n) for a, n in rows if PAT.search(n)]
seen = set()
for a, n in sorted(sel):
    key = n.split("@")[0]
    if key in seen: continue
    seen.add(key)
    print(f"  {a:#010x}  {n}")
