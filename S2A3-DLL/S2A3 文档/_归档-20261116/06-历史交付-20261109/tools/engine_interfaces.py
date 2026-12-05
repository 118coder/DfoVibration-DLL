"""Group nengine.dll exports by interface class and demangle method names.

The interface classes (IImage, IControl, IFsm, ISocket ...) define the engine's
behavioural contract, so their method sets document each subsystem without
needing the (packed) game binary.
"""
from __future__ import annotations
import re, collections, sys, json, os

EXPORTS = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\nengine_exports.txt"
OUT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\engine_model"

CLS = re.compile(r"([A-Za-z_][A-Za-z0-9_]*)@nengine@@")


def demangle_name(sym: str) -> str:
    """Best-effort: pull the method name out of a MSVC mangled symbol."""
    # ?Method@Class@nengine@@...
    m = re.match(r"\?([?A-Za-z0-9_$<>]+)@", sym)
    if m:
        return m.group(1)
    m = re.match(r"\?\?0([A-Za-z0-9_]+)@", sym)
    if m:
        return m.group(1)
    return sym


def main():
    os.makedirs(OUT, exist_ok=True)
    rows = []
    for line in open(EXPORTS, encoding="utf-8", errors="replace"):
        line = line.strip()
        if not line or "\t" not in line:
            continue
        addr, sym = line.split("\t", 1)
        m = CLS.search(sym)
        if not m:
            continue
        rows.append((m.group(1), sym, addr))
    print(f"mangled symbols with a class: {len(rows):,}")

    by_class = collections.defaultdict(list)
    for cls, sym, addr in rows:
        by_class[cls].append((demangle_name(sym), sym, addr))

    ifaces = {c: v for c, v in by_class.items()
              if c.startswith("I") and len(c) > 1 and c[1].isupper()}
    print(f"classes {len(by_class)}  interfaces {len(ifaces)}")

    order = sorted(ifaces.items(), key=lambda kv: -len(kv[1]))
    with open(os.path.join(OUT, "interfaces.json"), "w", encoding="utf-8") as f:
        json.dump({c: sorted({n for n, _, _ in v}) for c, v in order}, f,
                  ensure_ascii=False, indent=1)

    for cls, items in order:
        names = sorted({n for n, _, _ in items})
        print(f"\n=== {cls}  ({len(items)} exports, {len(names)} distinct names) ===")
        print("  " + ", ".join(names[:40]) + (" ..." if len(names) > 40 else ""))


main()
