"""Parse every .ai/.aic into a decision tree and report structure statistics."""
import sys, glob, os, collections

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dnf import ai

ROOT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\pvf_extract"


def dump(nodes, ind=0, limit=None):
    pad = "  " * ind
    for nd in nodes:
        if limit is not None and limit[0] <= 0:
            return
        if limit is not None:
            limit[0] -= 1
        if nd.kind == "cond":
            print(f"{pad}[think] [{nd.source}] `{nd.pred}` {nd.args}")
            if nd.then:
                print(f"{pad}  [true]")
                dump(nd.then, ind + 2, limit)
            if nd.other:
                print(f"{pad}  [false]")
                dump(nd.other, ind + 2, limit)
        elif nd.kind == "return":
            print(f"{pad}[return] {nd.value}")
        elif nd.kind == "return_str":
            print(f"{pad}[return str] `{nd.value}`")
        else:
            print(f"{pad}[{nd.value}] {' '.join(nd.args)[:60]}")


def main():
    fs = (glob.glob(os.path.join(ROOT, "**", "*.ai"), recursive=True)
          + glob.glob(os.path.join(ROOT, "**", "*.aic"), recursive=True))
    tot = collections.Counter()
    bad = []
    maxdepth = 0
    for p in fs:
        try:
            nodes = ai.parse(open(p, "rb").read())
        except Exception as e:
            bad.append((os.path.relpath(p, ROOT), repr(e)))
            continue
        c = ai.count(nodes)
        for k, v in c.items():
            tot[k] += v
        maxdepth = max(maxdepth, c["depth"])
    print(f"files: {len(fs):,}   parse errors: {len(bad)}")
    for rel, e in bad[:5]:
        print("   ", rel, e)
    print("node totals:", dict(tot))
    print("max depth:", maxdepth)
    print()
    print("=== 语法树示例：aicharacter/atgunner/gale2/ai/action.ai ===")
    p = os.path.join(ROOT, "aicharacter/atgunner/gale2/ai/action.ai")
    dump(ai.parse(open(p, "rb").read()), 0, [30])


main()
