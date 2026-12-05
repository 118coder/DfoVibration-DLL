"""dnf.str - the localisation string tables kept in the PVF.

Format (verified against every .str in the archive):

    // comment
    key>value

* `>` is the separator (first occurrence wins)
* lines end with CRLF
* text is EUC-KR
* a file is one language: `<base>.<lang>.str` (e.g. aicharacter.chn.str)
"""
from __future__ import annotations
import os, re
from dataclasses import dataclass

COMMENT = "//"
LANG_RE = re.compile(r"\.([a-z]{3})\.str$", re.I)


def _score(text: str) -> float:
    """Fraction of characters that look like real CJK / ASCII text."""
    if not text:
        return 0.0
    good = 0
    for ch in text:
        o = ord(ch)
        if 32 <= o < 127 or ch in "\r\n\t":
            good += 1
        elif 0x4E00 <= o <= 0x9FFF:          # CJK unified
            good += 1
        elif 0xAC00 <= o <= 0xD7A3:          # Hangul syllables
            good += 1
        elif 0x3000 <= o <= 0x303F:          # CJK punctuation
            good += 1
        elif 0xFF00 <= o <= 0xFFEF:          # fullwidth forms
            good += 1
        elif ch == "\ufffd":                 # replacement: a real decoding failure
            good -= 8
        elif 0x0080 <= o <= 0x009F:          # C1 controls = mojibake
            good -= 2
    return good / len(text)


def decode(data: bytes, prefer: str | None = None) -> str:
    """Pick the encoding that produces the most plausible text.

    `.chn` tables are GBK and `.kor` tables are EUC-KR.  Candidates are decoded
    with `errors="replace"` and replacement characters are penalised heavily:
    requiring a *strict* decode would let one illegal byte hand a GBK file to
    EUC-KR, which accepts almost anything and silently yields mojibake.
    """
    order = ["utf-8", "gbk", "euc-kr", "cp949", "latin1"]
    if prefer == "kor":
        order = ["utf-8", "euc-kr", "cp949", "gbk", "latin1"]
    best, best_score = None, -1e9
    for enc in order:
        try:
            t = data.decode(enc, "replace")
        except LookupError:
            continue
        s = _score(t)
        if s > best_score:
            best, best_score = t, s
        if s > 0.98:
            break
    return best if best is not None else data.decode("latin1", "replace")


@dataclass
class StringTable:
    path: str
    lang: str
    entries: dict
    comments: int = 0

    def __len__(self) -> int:
        return len(self.entries)

    def describe(self) -> str:
        return (f"{os.path.basename(self.path)}  lang={self.lang}  "
                f"entries={len(self.entries):,}  comments={self.comments:,}")


def parse(data: bytes, path: str = "") -> StringTable:
    m = LANG_RE.search(path or "")
    lang = m.group(1).lower() if m else "unknown"
    text = decode(data, prefer=lang)
    entries = {}
    comments = 0
    dupes = 0
    for line in text.splitlines():
        s = line.strip()
        if not s:
            continue
        if s.startswith(COMMENT):
            comments += 1
            continue
        if ">" not in s:
            continue
        key, _, value = s.partition(">")
        key = key.strip()
        if not key:
            continue
        if key in entries:
            dupes += 1
            continue
        entries[key] = value
    m = LANG_RE.search(path or "")
    lang = m.group(1).lower() if m else "unknown"
    t = StringTable(path=path, lang=lang, entries=entries, comments=comments)
    t.dupes = dupes
    return t


def is_str(path: str) -> bool:
    return path.lower().endswith(".str")
