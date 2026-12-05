"""Evaluate every .ai/.aic against the mock world and report semantic coverage.

A script "evaluates" when the run ends with a concrete result (slot / action /
import).  Scripts that stop on an unimplemented predicate show which vocabulary
is still missing.
"""
import sys, glob, os, collections

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dnf import ai, ai_eval

ROOT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\pvf_extract"


def main():
    fs = (glob.glob(os.path.join(ROOT, "**", "*.ai"), recursive=True)
          + glob.glob(os.path.join(ROOT, "**", "*.aic"), recursive=True))
    kinds = collections.Counter()
    unknown = collections.Counter()
    used = collections.Counter()
    unknown_files = []
    for p in fs:
        nodes = ai.parse(open(p, "rb").read())
        w = ai_eval.MockWorld()
        r = ai_eval.evaluate(nodes, w)
        kinds[r.kind] += 1
        for u in w.used:
            used[u] += 1
        if r.kind == "unknown":
            unknown[str(r.value)] += 1
            if len(unknown_files) < 5:
                unknown_files.append((os.path.relpath(p, ROOT), str(r.value)))

    n = len(fs)
    print(f"scripts: {n:,}")
    print("result kinds:")
    for k, v in kinds.most_common():
        print(f"   {k:<8} {v:>6,}  ({100*v/n:.1f}%)")
    ok = kinds['slot'] + kinds['action'] + kinds['import']
    print(f"\nconcrete results: {ok:,} / {n:,}  ({100*ok/n:.1f}%)")
    print("\nworld queries hit (scripts):")
    for k, v in used.most_common():
        print(f"   {k:<16} {v:>6,}")
    print(f"\nblocking predicates ({len(unknown)} distinct):")
    for k, v in unknown.most_common(20):
        print(f"   {v:>6,}  {k}")
    if unknown_files:
        print("\nexamples:")
        for rel, why in unknown_files:
            print(f"   {rel}  -> {why}")


main()
