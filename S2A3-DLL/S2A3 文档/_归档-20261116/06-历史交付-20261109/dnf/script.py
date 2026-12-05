"""dnf.script - parser for the text script format stored in Script.pvf.

The format (one file per entry):

    [section]                      opens a block when a matching [/section] exists
    [key] value1 value2            otherwise an inline key with scalars
    `quoted string`                a backtick literal
    <12::some_key>                 a string-table reference
    // comment
    [/section]                     closes the block

Repeated sections (`[input]` twice) collapse into lists.  Files are EUC-KR but
the structural text is ASCII, so decoding is best-effort and lossless for keys.
"""
from __future__ import annotations
import re
from dataclasses import dataclass, field

TOKEN = re.compile(r"`[^`]*`|<[0-9]+::[^>]*>|\S+")
OPEN = re.compile(r"^\[([^/\]]+)\]\s*(.*)$")
CLOSE = re.compile(r"^\[/([^\]]+)\]\s*$")


def _score(text: str) -> float:
    if not text:
        return 0.0
    good = 0
    for ch in text:
        o = ord(ch)
        if 32 <= o < 127 or ch in "\r\n\t":
            good += 1
        elif 0x4E00 <= o <= 0x9FFF or 0xAC00 <= o <= 0xD7A3:
            good += 1
        elif 0x3000 <= o <= 0x303F or 0xFF00 <= o <= 0xFFEF:
            good += 1
        elif ch == "\ufffd":
            good -= 8
        elif 0x0080 <= o <= 0x009F:
            good -= 2
    return good / len(text)


def _looks_korean(raw: bytes) -> bool:
    """EUC-KR Hangul syllables use lead bytes 0xB0-0xC8 and trail 0xA1-0xFE.

    Character-level scoring cannot tell a Hangul syllable from a CJK ideograph
    (both are "good" characters), but GBK text routinely uses lead bytes outside
    0xB0-0xC8, so this byte-range test separates the two reliably.
    """
    i = 0
    n = len(raw)
    seen = False
    while i < n:
        b = raw[i]
        if b < 0x80:
            i += 1
            continue
        if i + 1 >= n:
            return False
        if not (0xB0 <= b <= 0xC8 and 0xA1 <= raw[i + 1] <= 0xFE):
            return False
        seen = True
        i += 2
    return seen


def salvage(s: str) -> str:
    """Re-decode one value whose bytes came through latin1.

    A single .equ file can contain both Chinese (GBK) and Korean (EUC-KR) names,
    so one encoding per file is necessarily wrong.  Parsing is done on a
    byte-preserving latin1 decoding and each string value is re-decoded on its
    own.
    """
    if not s or s.isascii():
        return s
    try:
        raw = s.encode("latin1")
    except UnicodeEncodeError:
        return s
    if _looks_korean(raw):
        return raw.decode("euc-kr", "replace")
    best, best_score = s, -1e9
    for enc in ("utf-8", "gbk", "euc-kr", "cp949"):
        try:
            t = raw.decode(enc, "replace")
        except LookupError:
            continue
        sc = _score(t)
        if sc > best_score:
            best, best_score = t, sc
    return best


def decode(data: bytes) -> str:
    """Byte-preserving decoding used for parsing; values are salvaged later."""
    return data.decode("latin1")


def _strip_comment(line: str) -> str:
    """Remove // comments that are not inside backticks."""
    out, in_tick = [], False
    i = 0
    while i < len(line):
        c = line[i]
        if c == "`":
            in_tick = not in_tick
        if not in_tick and line.startswith("//", i):
            break
        out.append(c)
        i += 1
    return "".join(out)


def _values(rest: str) -> list:
    vals = []
    for t in TOKEN.findall(rest):
        if t.startswith("`") and t.endswith("`") and len(t) >= 2:
            vals.append(salvage(t[1:-1]))
        elif t.startswith("<") and t.endswith(">") and "::" in t:
            vals.append(t)                      # string-table ref, keep verbatim
        else:
            try:
                vals.append(int(t))
                continue
            except ValueError:
                pass
            try:
                vals.append(float(t))
                continue
            except ValueError:
                pass
            vals.append(salvage(t))
    return vals


@dataclass
class Node:
    """One parsed section or inline key."""
    name: str
    values: list = field(default_factory=list)
    children: list = field(default_factory=list)   # Node

    def as_dict(self) -> dict:
        d = {"_values": self.values}
        if self.children:
            d["_items"] = [c.as_dict() for c in self.children]
        return d


class Script:
    """A parsed script file."""

    def __init__(self, data: bytes, path: str = ""):
        self.path = path
        self.text = decode(data)
        self.nodes: list[Node] = []
        self._parse()

    # -- parsing --------------------------------------------------------
    def _parse(self) -> None:
        lines = []
        for raw in self.text.splitlines():
            line = _strip_comment(raw).strip()
            if line:
                lines.append(line)

        # A `[key]` with nothing after it is a block only if the file also has
        # `[/key]`.  Without lookahead `[icon]` would swallow everything after it.
        closable = {m.group(1).strip().lower()
                    for m in (CLOSE.match(ln) for ln in lines) if m}

        stack: list[Node] = []
        root = Node("<root>")
        for line in lines:
            m = CLOSE.match(line)
            if m:
                name = m.group(1).strip().lower()
                for i in range(len(stack) - 1, -1, -1):
                    if stack[i].name == name:
                        done = stack[i]
                        del stack[i:]
                        (stack[-1] if stack else root).children.append(done)
                        break
                continue
            m = OPEN.match(line)
            if m:
                name = m.group(1).strip().lower()
                rest = m.group(2).strip()
                node = Node(name, _values(rest))
                if rest or name not in closable:
                    # inline key: values on this line and any bare lines after
                    (stack[-1] if stack else root).children.append(node)
                    stack.append(node) if False else None
                    self._last_inline = node
                else:
                    stack.append(node)
                continue
            vals = _values(line)
            if not vals:
                continue
            if stack:
                stack[-1].values.extend(vals)
            else:
                target = getattr(self, "_last_inline", None)
                if target is not None:
                    target.values.extend(vals)
                else:
                    root.values.extend(vals)
        while stack:                       # unterminated blocks
            node = stack.pop()
            (stack[-1] if stack else root).children.append(node)
        self.nodes = root.children

    # -- query helpers --------------------------------------------------
    def find(self, name: str) -> list[Node]:
        name = name.lower()
        return [n for n in self.nodes if n.name == name]

    def first(self, name: str):
        got = self.find(name)
        return got[0] if got else None

    def get(self, name: str):
        n = self.first(name)
        return n.values if n else None

    def groups(self) -> dict[str, list]:
        """name -> list of value-lists (inline keys, in file order)."""
        out: dict[str, list] = {}
        for n in self.nodes:
            out.setdefault(n.name, []).append(n.values)
        return out

    def to_dict(self) -> dict:
        d: dict = {}
        for n in self.nodes:
            entry = n.as_dict()
            if n.children or not n.values:
                d.setdefault(n.name, []).append(entry)
            else:
                d.setdefault(n.name, []).append(n.values)
        return d

    def __repr__(self) -> str:
        return f"<Script {self.path} {len(self.nodes)} top-level nodes>"
