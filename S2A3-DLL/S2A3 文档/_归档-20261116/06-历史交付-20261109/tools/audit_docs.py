"""Audit the docs/ tree: broken cross-references, duplicate section numbers,
and stale status markers."""
from __future__ import annotations
import collections, os, re, sys

_HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.environ.get("DNF_DOCS", os.path.normpath(os.path.join(_HERE, "..", "docs")))
LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
HEAD = re.compile(r"^(#{2,4})\s+(\d+(?:\.\d+)*)\s", re.M)
STALE = re.compile(r"(❓|未解|尚未|TODO|待解|未开始)")


def main():
    files = []
    for root, _, names in os.walk(DOCS):
        for n in names:
            if n.endswith(".md"):
                files.append(os.path.join(root, n))
    print(f"docs: {len(files)} files\n")

    broken = []
    for f in files:
        text = open(f, encoding="utf-8").read()
        for m in LINK.finditer(text):
            target = m.group(2).split("#")[0].strip()
            if not target or target.startswith(("http://", "https://", "mailto:")):
                continue
            # 只把 .md 或含路径分隔符的目标当链接；其余形如 [0x40](opcode) 的是代码文本
            if not (target.endswith(".md") or "/" in target or "\\" in target):
                continue
            p = os.path.normpath(os.path.join(os.path.dirname(f), target))
            if not os.path.exists(p):
                ln = text[:m.start()].count("\n") + 1
                broken.append((os.path.relpath(f, DOCS), ln, m.group(1), target))
    print("=== 失效的交叉引用 ===")
    if not broken:
        print("  （无）")
    for f, ln, label, target in broken:
        print(f"  {f}:{ln}  [{label}]({target})")

    print("\n=== 重复的小节编号 ===")
    anydup = False
    for f in files:
        text = open(f, encoding="utf-8").read()
        nums = [m.group(2) for m in HEAD.finditer(text)]
        dup = [k for k, v in collections.Counter(nums).items() if v > 1]
        if dup:
            anydup = True
            print(f"  {os.path.relpath(f, DOCS)}: {sorted(set(dup))}")
    if not anydup:
        print("  （无）")

    print("\n=== 仍带『未解/❓』标记的位置（人工复核用） ===")
    for f in files:
        rel = os.path.relpath(f, DOCS)
        for i, line in enumerate(open(f, encoding="utf-8"), 1):
            if STALE.search(line) and not line.lstrip().startswith(">"):
                print(f"  {rel}:{i}  {line.strip()[:100]}")


main()
