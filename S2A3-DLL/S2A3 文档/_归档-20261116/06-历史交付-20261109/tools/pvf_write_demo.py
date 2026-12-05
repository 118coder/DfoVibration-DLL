"""Demonstrate PVF write-back: edit a skill, rebuild, re-read, verify.

1. rebuild the archive untouched and require byte-identical output
2. change a value inside one .skl, rebuild again
3. re-open the rebuilt archive and confirm only that file changed
"""
from __future__ import annotations
import os, sys, hashlib

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dnf.pvf import Pvf

PVF = r"E:\BaiduNetdiskDownload\70S2A3-5.382客户端\地下城与勇士\Script.pvf"
OUT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out"


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def main():
    os.makedirs(OUT, exist_ok=True)

    # ---- 1. untouched rebuild must be byte identical -------------------
    p = Pvf(PVF)
    same = os.path.join(OUT, "Script.rebuilt.pvf")
    p.rebuild(same)
    a, b = sha(PVF), sha(same)
    print("untouched rebuild")
    print("  orig   ", a)
    print("  rebuilt", b)
    print("  identical:", a == b)
    if a != b:
        print("  !! aborting"); return

    # ---- 2. edit one skill --------------------------------------------
    recs = {r["path"]: r for r in p.records()}
    target = "skill/mage/basicattackup.skl"
    rec = recs[target]
    orig = p.read_file(rec)
    old = b"[skill class]  4"
    new = b"[skill class]  3"
    assert old in orig, "marker not found"
    edited = orig.replace(old, new, 1)
    assert len(edited) == len(orig)
    print(f"\nediting {target}: {old!r} -> {new!r} (size {len(orig)}, unchanged)")

    mod = os.path.join(OUT, "Script.modded.pvf")
    p.rebuild(mod, files={target: edited})
    p2 = Pvf(mod)
    back = p2.read_file({**recs[target], **{"path": target}}) if False else p2.read_file(
        next(r for r in p2.records() if r["path"] == target))
    print("  re-read matches edit:", back == edited)
    print("  edit visible in output:", new in back and old not in back.split(new)[0])

    # ---- 3. only that file differs ------------------------------------
    print("\ndiffing every record between original and modded")
    recs2 = {r["path"]: r for r in p2.records()}
    changed = 0
    for path, r in recs.items():
        if path not in recs2:
            print("  missing", path); continue
        if p.read_file(r) != p2.read_file(recs2[path]):
            changed += 1
            if changed <= 5:
                print("  changed:", path)
    print(f"  total changed files: {changed}")
    print(f"  archive sizes: {os.path.getsize(PVF):,} -> {os.path.getsize(mod):,}")
    print(f"  sha256 modded: {sha(mod)}")


main()
