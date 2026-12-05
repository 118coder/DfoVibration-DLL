"""dnf.ai - parser for the AI decision scripts (.ai / .aic).

Grammar recovered from 4,376 files:

    [ai pattern]
    [think] [<source>] `<predicate>` <args>
        [true]  <nodes>
        [false] <nodes>
    [/think]

    [return] <int>              return a skill/action slot
    [return str] `name`         return a named action

`[true]` / `[false]` have no closing tag: a true-block ends at `[false]` or at
`[/think]`, and the false-block ends at `[/think]`.  Directives and their
arguments may share a line, so parsing is token based, not line based.
"""
from __future__ import annotations
import re
from dataclasses import dataclass, field

DIRECTIVE = re.compile(r"\[([^\[\]]*)\]")
TICK = re.compile(r"`([^`]*)`")
BLOCK_COMMENT = re.compile(r"/\*.*?\*/", re.S)
LINE_COMMENT = re.compile(r"//[^\n]*")


def decode(data: bytes) -> str:
    best, best_score = None, -1e9
    for enc in ("utf-8", "gbk", "euc-kr", "cp949", "latin1"):
        try:
            t = data.decode(enc)
        except UnicodeDecodeError:
            continue
        good = sum(1 for ch in t if 32 <= ord(ch) < 127 or ch in "\r\n\t"
                   or 0x4E00 <= ord(ch) <= 0x9FFF or 0xAC00 <= ord(ch) <= 0xD7A3)
        s = good / max(1, len(t))
        if s > best_score:
            best, best_score = t, s
    return best if best is not None else data.decode("latin1", "replace")


@dataclass
class Token:
    name: str            # lower-case directive name
    args: str            # raw text between this ] and the next [
    line: int


@dataclass
class Node:
    kind: str                       # cond | return | return_str | other
    source: str = ""
    pred: str = ""
    args: list = field(default_factory=list)
    then: list = field(default_factory=list)
    other: list = field(default_factory=list)
    value: object = None


def tokenize(text: str) -> list[Token]:
    text = BLOCK_COMMENT.sub(" ", text)
    text = LINE_COMMENT.sub("", text)
    toks, pos = [], 0
    for m in DIRECTIVE.finditer(text):
        if toks:
            toks[-1].args = text[pos:m.start()]
        raw = m.group(1).strip().lower()
        # normalise `[/think]` to the name `close think` so block matching works
        name = ("close " + raw[1:].strip()) if raw.startswith("/") else raw
        toks.append(Token(name=name, args="",
                          line=text.count("\n", 0, m.start()) + 1))
        pos = m.end()
    if toks:
        toks[-1].args = text[pos:]
    return toks


def _args_of(raw: str) -> tuple[str, list]:
    """Split '<predicate> rest' where the predicate is backtick-quoted."""
    raw = raw.strip()
    m = TICK.match(raw)
    if not m:
        return "", raw.split()
    pred = m.group(1).strip()
    rest = raw[m.end():].strip()
    return pred, rest.split()


def parse_tokens(toks: list[Token]) -> list[Node]:
    """Parse the whole directive stream into a node list (sections kept as other)."""
    root: list[Node] = []
    i = 0
    n = len(toks)

    def parse_block(stop: set[str]) -> list[Node]:
        nonlocal i
        out: list[Node] = []
        while i < n:
            t = toks[i]
            if t.name in stop:
                return out
            if t.name == "think":
                i += 1
                if i >= n:
                    return out
                src = toks[i]
                pred, args = _args_of(src.args)
                node = Node("cond", source=src.name, pred=pred, args=args)
                i += 1
                # A [think] may be directly chained into the next one (no [true]
                # marker), e.g.  [think][void]`get random()`  [think][last result]`<=` 30
                # In that form the inner condition is the continuation.
                chained = False
                if i < n and toks[i].name == "think":
                    chained = True
                    node.then = parse_block({"close think"})
                # both orders of the branches occur in the corpus:
                # [true]..[false] and [false]..[true]
                while i < n and toks[i].name in ("true", "false"):
                    which = toks[i].name
                    i += 1
                    body = parse_block({"true", "false", "close think"})
                    if which == "true":
                        node.then = body
                    else:
                        node.other = body
                if i < n and toks[i].name == "close think":
                    i += 1
                if chained:
                    node.args = args + ["<chain>"]
                out.append(node)
                continue
            if t.name == "return":
                num = t.args.strip().split()
                node = Node("return", value=int(num[0]) if num and num[0].lstrip("-").isdigit() else None)
                out.append(node)
                i += 1
                continue
            if t.name == "return str":
                m = TICK.search(t.args)
                out.append(Node("return_str", value=m.group(1).strip() if m else t.args.strip()))
                i += 1
                continue
            out.append(Node("other", value=t.name, args=t.args.split()))
            i += 1
        return out

    root = parse_block(set())
    return root


def parse(data: bytes) -> list[Node]:
    return parse_tokens(tokenize(decode(data)))


def count(nodes: list[Node]) -> dict:
    c = {"cond": 0, "return": 0, "return_str": 0, "other": 0, "depth": 0}

    def walk(ns, d):
        for nd in ns:
            c[nd.kind] = c.get(nd.kind, 0) + 1
            c["depth"] = max(c["depth"], d)
            walk(nd.then, d + 1)
            walk(nd.other, d + 1)

    walk(nodes, 1)
    return c
