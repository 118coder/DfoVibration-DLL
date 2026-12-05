"""Assign .map symbol names to df_game_r.exe addresses via anchor segmentation.

The two builds share 6.2% of function addresses exactly; the drift between them
is piecewise constant (per object file).  So:

  1. exact-address matches are anchors;
  2. between two anchors, align the two function lists by size (LCS on sizes);
  3. windows are small, so DP is cheap and reliable.

Writes out/server_symbols.txt and reports coverage.

Usage: pe_map_names2.py [--dir <game dir>]
"""
from __future__ import annotations
import os
import re
import struct
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

GAME = r"<USERPROFILE>\Desktop\台服windows服务端\neople\game"
EXE = os.path.join(GAME, "df_game_r.exe")
MAP = os.path.join(GAME, "df_game_r.map")
OUT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\server_symbols.txt"

MAP_RE = re.compile(r"^\s+0001:([0-9a-f]{8})\s+(\S+)\s+([0-9a-f]{16})\s+(\S+)\s*(.*)$")


def load_map(path):
    by_addr = {}
    for line in open(path, encoding="utf-8", errors="replace"):
        m = MAP_RE.match(line)
        if not m:
            continue
        name = m.group(2)
        va = int(m.group(3), 16)
        by_addr.setdefault(va, name)      # keep first (folded symbols share addr)
    addrs = sorted(by_addr)
    seq = []
    for i, va in enumerate(addrs):
        size = 0 if i + 1 == len(addrs) else addrs[i + 1] - va
        seq.append((va, size, by_addr[va]))
    return seq


def load_pdata(path):
    d = open(path, "rb").read()
    e = struct.unpack_from("<I", d, 0x3C)[0]
    nsec = struct.unpack_from("<H", d, e + 6)[0]
    opt_size = struct.unpack_from("<H", d, e + 20)[0]
    opt = e + 24
    base = struct.unpack_from("<Q", d, opt + 24)[0]
    sec = opt + opt_size
    pdata = None
    for i in range(nsec):
        o = sec + i * 40
        nm = d[o:o + 8].rstrip(b"\0").decode("latin1")
        vs, va, rs, rp = struct.unpack_from("<IIII", d, o + 8)
        if nm == ".pdata":
            pdata = (rp, rs)
    raw = d[pdata[0]:pdata[0] + pdata[1]]
    best = {}
    for i in range(len(raw) // 12):
        b, en, _u = struct.unpack_from("<III", raw, i * 12)
        if b and en > b:
            va = base + b
            sz = en - b
            if va not in best or sz > best[va]:
                best[va] = sz
    return sorted(best.items())


def lcs_align(a, b):
    """LCS on equal sizes. a,b are lists of sizes. Returns [(i,j)] matches."""
    n, m = len(a), len(b)
    if n == 0 or m == 0:
        return []
    if n * m > 4_000_000:                      # guard: fall back to greedy
        out = []
        i = j = 0
        while i < n and j < m:
            if a[i] == b[j]:
                out.append((i, j))
                i += 1
                j += 1
            elif a[i] < b[j]:
                i += 1
            else:
                j += 1
        return out
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            dp[i][j] = dp[i + 1][j + 1] + 1 if a[i] == b[j] else max(dp[i + 1][j], dp[i][j + 1])
    out = []
    i = j = 0
    while i < n and j < m:
        if a[i] == b[j]:
            out.append((i, j))
            i += 1
            j += 1
        elif dp[i + 1][j] >= dp[i][j + 1]:
            i += 1
        else:
            j += 1
    return out


def main():
    mseq = load_map(MAP)
    pseq = load_pdata(EXE)
    print(f"map {len(mseq):,}  .pdata {len(pseq):,}")

    mset = {va for va, _, _ in mseq}
    anchors = [(mv, pv) for pv, _ in pseq for mv in (pv,) if mv in mset]
    anchors.sort()
    # keep a strictly increasing anchor chain
    chain = []
    last_m = last_p = -1
    for mv, pv in anchors:
        if mv > last_m and pv > last_p:
            chain.append((mv, pv))
            last_m, last_p = mv, pv
    print(f"精确地址锚点: {len(chain):,}")

    m_index = {va: i for i, (va, _, _) in enumerate(mseq)}
    p_index = {va: i for i, (va, _) in enumerate(pseq)}

    names = {}
    for mv, pv in chain:
        names[pv] = mseq[m_index[mv]][2]

    bounds = [(-1, -1)] + [(m_index[mv], p_index[pv]) for mv, pv in chain] + [(len(mseq), len(pseq))]
    matched = len(chain)
    for k in range(len(bounds) - 1):
        mi0, pi0 = bounds[k]
        mi1, pi1 = bounds[k + 1]
        ma = mseq[mi0 + 1:mi1]
        pa = pseq[pi0 + 1:pi1]
        if not ma or not pa:
            continue
        pairs = lcs_align([s for _, s, _ in ma], [s for _, s in pa])
        for i, j in pairs:
            names[pa[j][0]] = ma[i][2]
            matched += 1

    print(f"命名函数: {len(names):,} / {len(pseq):,}  ({100.0*len(names)/len(pseq):.1f}%)")

    with open(OUT, "w", encoding="utf-8") as f:
        for pv, ps in pseq:
            f.write(f"0x{pv:016X}\t{ps}\t{names.get(pv, '?')}\n")
    print(f"写出 {OUT}")

    for probe in ("computeHpDamageSDC", "checkIsCriticalSDC", "getDamageInflict",
                  "getDefenseRateDamager", "getDamageInflictCreature", "getComputeDamageBasisLevelAttacker"):
        for pv, ps in pseq:
            if names.get(pv) and probe in names[pv]:
                print(f"  {probe:<32} -> 0x{pv:016X}  ({ps} B)")
                break
        else:
            print(f"  {probe:<32} -> 未匹配")


main()
