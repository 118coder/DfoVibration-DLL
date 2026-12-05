# -*- coding: utf-8 -*-
"""
agent_a_strings.py
Extract ANSI strings from ARAD.exe .rdata/.data, classify into 6 theme families,
convert file offset -> VA, list +-0x100 neighbor clusters, and find .text
immediate references (xrefs) to string VAs.
Pure pefile/struct. No IDA.
Outputs:
  work/out/agent_a_strings.log   (full dump)
  work/out/agent_a_strings.json  (machine-readable, for report builder)
"""
import pefile, struct, json, re, sys, io
from collections import defaultdict

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

EXE = r"<GAME_DIR>"
LOG = r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\agent_a_strings.log"
JSN = r"E:\DOF LX\DfoVibration_OLD_40JP\work\out\agent_a_strings.json"

MINLEN = 4
SCAN_SECTIONS = {".rdata", ".data"}   # primary string sections
NEIGH = 0x100                          # neighbor window (bytes/VA)

THEMES = {
    "T1_cutscene": ["CUTSCENE", "SCENARIO", "MOVIE", "SKILL", "ZOOM", "CAMERA",
                    "PORTRAIT", "NAME", "DISPLAY"],
    "T2_dmgnum":   ["CRITHIT", "UNIONHIT", "DMG", "NUMBER", "FONT"],
    "T3_shadow":   ["SHADOW"],
    "T4_screenfx": ["FADE", "FLASH", "WHITE", "BLACK", "SCREEN", "BRIGHT"],
    "T5_status":   ["BURN", "POISON", "BLEED", "STUN", "FREEZE", "CURSE", "BLIND"],
    "T6_pvp":      ["PVP", "DUEL", "LOBBY", "GUILD", "BATTLE"],
}
THEME_RE = {t: re.compile("|".join(k), re.IGNORECASE) for t, ks in THEMES.items() for k in [ks]}

def printable(bs):
    return all(0x20 <= b <= 0x7E for b in bs)

def main():
    pe = pefile.PE(EXE, fast_load=True)
    image_base = pe.OPTIONAL_HEADER.ImageBase
    secs = {}
    for s in pe.sections:
        name = s.Name.rstrip(b"\x00").decode("ascii", "replace")
        secs[name] = s

    log = open(LOG, "w", encoding="utf-8")
    def P(s=""):
        log.write(s + "\n"); print(s)

    P(f"ARAD.exe  ImageBase=0x{image_base:08X}")
    for n, s in secs.items():
        P(f"  sec {n:8s} VA=0x{s.VirtualAddress:06X} raw=0x{s.PointerToRawData:06X} "
          f"rawsz=0x{s.SizeOfRawData:06X} virtsz=0x{s.Misc_VirtualSize:06X}")

    # ---- extract strings ----
    strings = []   # dict: sec, off, va, text
    for name in SCAN_SECTIONS:
        s = secs.get(name)
        if not s: continue
        raw = s.get_data()  # raw bytes present in file
        base_off = s.PointerToRawData
        rva = s.VirtualAddress
        i = 0
        n = len(raw)
        while i < n:
            j = i
            while j < n and 0x20 <= raw[j] <= 0x7E:
                j += 1
            if j - i >= MINLEN:
                off = base_off + i
                va = image_base + rva + i
                strings.append({"sec": name, "off": off, "va": va,
                                "text": raw[i:j].decode("ascii")})
            i = j + 1
    strings.sort(key=lambda d: d["va"])
    P(f"\nTotal ASCII strings (len>={MINLEN}) in {sorted(SCAN_SECTIONS)}: {len(strings)}")

    # ---- theme matching ----
    hits = defaultdict(list)   # theme -> [string dict]
    for st in strings:
        for t, rex in THEME_RE.items():
            if rex.search(st["text"]):
                hits[t].append(st)

    # ---- .text xref scan: any 4-byte LE imm equal to a string VA ----
    text_sec = secs.get(".text")
    text = text_sec.get_data()
    text_base_off = text_sec.PointerToRawData
    text_rva = text_sec.VirtualAddress
    va2idx = defaultdict(list)
    for idx, st in enumerate(strings):
        va2idx[st["va"]].append(idx)
    xrefs = defaultdict(list)  # string va -> [text site va]
    tb = text
    limit = len(tb) - 4
    i = 0
    # single pass, unaligned windows
    find = va2idx.__contains__
    while i <= limit:
        v = tb[i] | (tb[i+1] << 8) | (tb[i+2] << 16) | (tb[i+3] << 24)
        if find(v):
            site = image_base + text_rva + i
            xrefs[v].append(site)
        i += 1
    P(f".text xref scan done: {sum(len(v) for v in xrefs.values())} refs to {len(xrefs)} string VAs")

    # ---- neighbor clusters ----
    def neighbors(st):
        lo, hi = st["va"] - NEIGH, st["va"] + NEIGH
        out = []
        for o in strings:
            if lo <= o["va"] <= hi:
                mark = "*" if o["va"] == st["va"] else " "
                xr = len(xrefs.get(o["va"], []))
                out.append((o["va"], o["off"], mark, xr, o["text"]))
        return out

    # ---- dump ----
    json_out = {}
    for t in THEMES:
        lst = hits.get(t, [])
        P(f"\n{'='*100}\nTHEME {t}  keywords={THEMES[t]}  hits={len(lst)}\n{'='*100}")
        seen_text = set()
        for st in sorted(lst, key=lambda d: d["va"]):
            if st["text"] in seen_text:
                continue
            seen_text.add(st["text"])
            xr = xrefs.get(st["va"], [])
            P(f"\n[VA 0x{st['va']:08X}] off=0x{st['off']:06X} sec={st['sec']} xrefs={len(xr)}")
            P(f"    TEXT: {st['text']!r}")
            if xr:
                P(f"    XREF sites (.text VA): " + ", ".join(f"0x{x:08X}" for x in xr[:16])
                  + (" ..." if len(xr) > 16 else ""))
            for (va, off, mark, xrc, txt) in neighbors(st):
                P(f"      {mark} 0x{va:08X} off=0x{off:06X} xr={xrc:<3d} {txt!r}")
        json_out[t] = [
            {"va": st["va"], "off": st["off"], "sec": st["sec"], "text": st["text"],
             "xrefs": xrefs.get(st["va"], [])}
            for st in sorted(lst, key=lambda d: d["va"])]

    json_out["_meta"] = {"image_base": image_base, "total_strings": len(strings),
                         "sections": {n: {"rva": s.VirtualAddress,
                                          "raw": s.PointerToRawData,
                                          "rawsz": s.SizeOfRawData}
                                      for n, s in secs.items()}}
    with open(JSN, "w", encoding="utf-8") as f:
        json.dump(json_out, f, ensure_ascii=False, indent=1)
    P(f"\nJSON written: {JSN}")
    log.close()

if __name__ == "__main__":
    main()
