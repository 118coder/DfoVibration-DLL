"""Enumerate the .ai decision-script vocabulary across the whole corpus.

An .ai file is a nested decision tree:

    [think] [<value source>] `<operator or predicate>` <args>
        [true]  ... [return] <n>
        [false] ...

This tool collects every (value source, predicate) pair, the operators, the
[return] values and the other section names, so the AI model can be documented
from data instead of guesswork.
"""
from __future__ import annotations
import os, glob, re, collections, json, sys

ROOT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\pvf_extract"
OUT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\ai_model"

BLOCK_COMMENT = re.compile(r"/\*.*?\*/", re.S)
LINE_COMMENT = re.compile(r"//[^\n]*")
THINK = re.compile(r"\[think\]\s*\[([^\]]+)\]\s*`([^`]+)`([^\n]*)")
RETURN = re.compile(r"\[return\]\s*(-?\d+)")
SECTION = re.compile(r"^\s*\[([a-zA-Z][a-zA-Z0-9 _/]*)\]\s*$", re.M)
TICK = re.compile(r"`([^`]*)`")


def clean(text: str) -> str:
    text = BLOCK_COMMENT.sub(" ", text)
    text = LINE_COMMENT.sub("", text)
    return text


def decode(data: bytes) -> str:
    for enc in ("utf-8", "gbk", "euc-kr", "cp949", "latin1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("latin1", "replace")


def main():
    os.makedirs(OUT, exist_ok=True)
    files = glob.glob(os.path.join(ROOT, "**", "*.ai"), recursive=True)
    files += glob.glob(os.path.join(ROOT, "**", "*.aic"), recursive=True)
    print(f".ai/.aic files: {len(files):,}")

    combos = collections.Counter()      # (source, predicate)
    preds = collections.Counter()
    sources = collections.Counter()
    returns = collections.Counter()
    sections = collections.Counter()
    argcount = collections.defaultdict(collections.Counter)
    nparsed = 0

    for p in files:
        try:
            text = clean(decode(open(p, "rb").read()))
        except OSError:
            continue
        nparsed += 1
        for m in THINK.finditer(text):
            src, pred, rest = m.group(1).strip(), m.group(2).strip(), m.group(3)
            combos[(src, pred)] += 1
            preds[pred] += 1
            sources[src] += 1
            args = [t for t in rest.split() if not t.startswith("//")]
            argcount[(src, pred)][len(args)] += 1
        for m in RETURN.finditer(text):
            returns[int(m.group(1))] += 1
        for m in SECTION.finditer(text):
            sections[m.group(1).strip().lower()] += 1

    print(f"parsed {nparsed:,} files")
    print(f"\ndistinct predicates: {len(preds)}")
    for k, v in preds.most_common(40):
        print(f"   {v:>7}  {k}")
    print(f"\ndistinct value sources: {len(sources)}")
    for k, v in sources.most_common(20):
        print(f"   {v:>7}  [{k}]")
    print(f"\n[return] values: {len(returns)} distinct")
    for k, v in returns.most_common(15):
        print(f"   {v:>7}  {k}")
    print(f"\nsections ({len(sections)}):")
    for k, v in sections.most_common(20):
        print(f"   {v:>7}  [{k}]")

    with open(os.path.join(OUT, "ai_vocab.json"), "w", encoding="utf-8") as f:
        json.dump({
            "files": len(files), "parsed": nparsed,
            "predicates": dict(preds),
            "sources": dict(sources),
            "combos": {f"{s}|{p}": c for (s, p), c in combos.items()},
            "returns": {str(k): v for k, v in returns.items()},
            "sections": dict(sections),
            "argcounts": {f"{s}|{p}": dict(c) for (s, p), c in argcount.items()},
        }, f, ensure_ascii=False, indent=1)


main()
