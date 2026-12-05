"""dnf.ani - reader for the .ani animation format.

File header (verified on 120,122 of 122,347 files):

    u16   version          1..64
    u16   pad
    u32   pathLen
    char  path[pathLen]    ASCII, references an .img
    u16   count            number of `extra` entries
    <prefix tail>          version dependent, see below
    byte  extra[count * 3]
    <body>

The prefix after `count` and the body layout both vary, so parsing tries a small
set of candidates and keeps the first that consumes the file exactly:

  prefix tail = 4 or 6 bytes  (v2+ mostly 4, v1 mostly 6)
                optionally followed by a 26-byte prologue (a subset of v1)

  body family A "frames":
      u16 imageIndex; i32 offX; i32 offY; u16 nTags; tag[nTags]; u32 link
      (the link is absent on the final frame)
  body family B "records":
      i32 x6; u16 a; u16 b; i32 x2; u16 nTags; tag[nTags]      (44 bytes)
      records separated by a 4-byte marker (`01 00 0e 00` / `01 00 0f 00`)

Tag payload sizes were learned from the corpus by incremental convergence and
are cross-checked against the engine getters (GetStretch / GetRotate /
GetRed..Alpha / GetVisible / GetDelay), see docs/formats/ani.md.
"""
from __future__ import annotations
import struct
from dataclasses import dataclass, field

TAG_SIZES = {
    0x07: 8,     # two floats: stretch x/y
    0x08: 4,     # float: rotation (pi shows up in samples)
    0x09: 4,     # RGBA bytes
    0x0A: 1,     # visible flag
    0x0B: 2,
    0x0C: 4,     # u32 delay in ms (300 / 500 / 700 in samples)
    0x0D: 2,
    0x17: 4,
}

RECORD = 44
RECORD_MARKER = 4
MAX_FRAMES = 4000


@dataclass
class Frame:
    image: int
    x: int
    y: int
    tags: list = field(default_factory=list)      # [(tag, bytes)]
    link: int = 0


@dataclass
class Ani:
    version: int
    path: str
    count: int
    body_at: int = 0
    family: str = "frames"
    frames: list = field(default_factory=list)
    records: list = field(default_factory=list)
    consumed: int = 0

    @property
    def complete(self) -> bool:
        return self.consumed > 0

    def describe(self) -> str:
        lines = [f".ani v{self.version}  img={self.path}",
                 f"  count={self.count} body_at={self.body_at} family={self.family}",
                 f"  frames={len(self.frames)} records={len(self.records)} "
                 f"complete={self.complete}"]
        for i, f in enumerate(self.frames[:4]):
            tags = ", ".join(f"0x{t:02X}={p.hex()}" for t, p in f.tags)
            lines.append(f"    [{i}] image={f.image} x={f.x} y={f.y} "
                         f"link={f.link} {tags}")
        for i, r in enumerate(self.records[:3]):
            lines.append(f"    rec[{i}] {r}")
        return "\n".join(lines)


def _header(data: bytes):
    if len(data) < 8:
        return None
    version, pad = struct.unpack_from("<HH", data, 0)
    if version > 0x40:
        return None
    path_len = struct.unpack_from("<I", data, 4)[0]
    if not (3 <= path_len <= 400) or 8 + path_len > len(data):
        return None
    path = data[8:8 + path_len]
    if not all(32 <= c < 127 for c in path):
        return None
    hdr = 8 + path_len
    if hdr + 2 > len(data):
        return None
    count = struct.unpack_from("<H", data, hdr)[0]
    return version, path.decode("ascii"), hdr, count


def _walk_frames(data: bytes, p: int, sizes: dict, ani: Ani) -> bool:
    n = len(data)
    while True:
        if p == n:
            ani.consumed = p
            return True
        if p + 12 > n:
            return False
        image = struct.unpack_from("<H", data, p)[0]
        x, y = struct.unpack_from("<ii", data, p + 2)
        ntags = struct.unpack_from("<H", data, p + 10)[0]
        if not (1 <= ntags <= 64):
            return False
        q = p + 12
        tags = []
        for _ in range(ntags):
            if q + 2 > n:
                return False
            t = struct.unpack_from("<H", data, q)[0]
            if t not in sizes:
                return False
            tags.append((t, data[q + 2:q + 2 + sizes[t]]))
            q += 2 + sizes[t]
            if q > n:
                return False
        if q == n:
            ani.frames.append(Frame(image, x, y, tags, 0))
            ani.consumed = q
            return True
        if q + 4 > n:
            return False
        link = struct.unpack_from("<I", data, q)[0]
        ani.frames.append(Frame(image, x, y, tags, link))
        if len(ani.frames) > MAX_FRAMES:
            return False
        p = q + 4


def _walk_records(data: bytes, p: int, sizes: dict, ani: Ani) -> bool:
    n = len(data)
    while True:
        if p + RECORD > n:
            return False
        vals = struct.unpack_from("<6i2H2i", data, p)       # 36 bytes
        q = p + 36
        ntags = struct.unpack_from("<H", data, q)[0]
        if not (1 <= ntags <= 16):
            return False
        q += 2
        tags = []
        for _ in range(ntags):
            if q + 2 > n:
                return False
            t = struct.unpack_from("<H", data, q)[0]
            if t not in sizes:
                return False
            tags.append((t, data[q + 2:q + 2 + sizes[t]]))
            q += 2 + sizes[t]
            if q > n:
                return False
        if q != p + RECORD:
            return False
        ani.records.append({"v": vals[:6], "a": vals[6], "b": vals[7],
                            "tail": vals[8:], "tags": tags})
        if len(ani.records) > MAX_FRAMES:
            return False
        p = q
        if p == n:
            ani.consumed = p
            return True
        if p + RECORD_MARKER > n:
            return False
        p += RECORD_MARKER


GROUP = 26          # u16 0x000E + 6 * i32


def _walk_groups(data: bytes, p: int, sizes: dict, ani: Ani) -> bool:
    """Third family: frames built from 26-byte `0x0E + 6*i32` groups.

    frame = [2-byte count | 24-byte prologue] + N groups
            + u16 a, u16 b, i32 x, i32 y, u16 nTags, tag*
    Verified by arithmetic on character/fighter/animation/attack2.ani:
      frame0 = 24 + 6*26 + 20 = 200,  frame1 = 2 + 3*26 + 20 = 100.
    """
    n = len(data)
    frames = 0
    while p < n:
        while p + 2 <= n and struct.unpack_from("<H", data, p)[0] == 0x000E:
            p += GROUP
            if p > n:
                return False
        if p + 14 > n:
            return False
        ntags = struct.unpack_from("<H", data, p + 12)[0]
        if not (1 <= ntags <= 16):
            return False
        q = p + 14
        for _ in range(ntags):
            if q + 2 > n:
                return False
            t = struct.unpack_from("<H", data, q)[0]
            if t not in sizes:
                return False
            q += 2 + sizes[t]
            if q > n:
                return False
        frames += 1
        ani.records.append({"frame": frames, "at": p - (frames - 1) * 0})
        p = q
        if frames > MAX_FRAMES:
            return False
    if p == n:
        ani.consumed = p
        return True
    return False


def _walk_chunks(data: bytes, p: int, sizes: dict, ani: Ani) -> bool:
    """Chunked family: `6*i32 [(0x0E) 6*i32]* a b x y nTags tag*`, 4-byte separators.

    A chunk with zero extra groups is 44 bytes (the "record family"); one with a
    group is 70.  Chunks are separated by a 4-byte `(index, type)` marker, so a
    single file can mix both shapes.
    """
    n = len(data)
    while p < n:
        if p + 24 > n:
            return False
        p += 24
        guard = 0
        while p + 2 <= n and struct.unpack_from("<H", data, p)[0] == 0x000E:
            p += 2 + 24
            guard += 1
            if guard > 200 or p > n:
                return False
        if p + 14 > n:
            return False
        ntags = struct.unpack_from("<H", data, p + 12)[0]
        if not (1 <= ntags <= 16):
            return False
        q = p + 14
        tags = []
        for _ in range(ntags):
            if q + 2 > n:
                return False
            t = struct.unpack_from("<H", data, q)[0]
            if t not in sizes:
                return False
            tags.append((t, data[q + 2:q + 2 + sizes[t]]))
            q += 2 + sizes[t]
            if q > n:
                return False
        ani.records.append({"tags": tags})
        if len(ani.records) > MAX_FRAMES:
            return False
        if q == n:
            ani.consumed = q
            return True
        if q + 4 > n:
            return False
        p = q + 4
    return False


def parse(data: bytes, tag_sizes=None) -> Ani | None:
    """Parse one .ani, trying the known prefix/body variants."""
    sizes = dict(TAG_SIZES if tag_sizes is None else tag_sizes)
    h = _header(data)
    if not h:
        return None
    version, path, hdr, count = h
    starts = []
    for base in (6, 4):
        s = hdr + base + count * 3
        starts.extend((s, s + 26))

    partial = None
    for start in starts:
        if not (0 <= start < len(data)):
            continue
        for family, walker in (("frames", _walk_frames), ("records", _walk_records)):
            ani = Ani(version=version, path=path, count=count,
                      body_at=start, family=family)
            if walker(data, start, sizes, ani):
                return ani
            if partial is None and (ani.frames or ani.records):
                partial = ani
    # chunked family: the chunk start sits a variable distance past the body start
    chunk_starts = hdr_base = hdr + 6 + count * 3
    for d in list(range(0, 13)) + [24, 26, 52]:
        start = hdr_base + d
        if not (0 < start < len(data)):
            continue
        ani = Ani(version=version, path=path, count=count,
                  body_at=start, family="chunks")
        if _walk_chunks(data, start, sizes, ani):
            return ani
    # third family: the frame start sits a variable distance past the body start
    for d in range(0, 41):
        start = hdr_base + d
        if not (0 < start < len(data)):
            break
        ani = Ani(version=version, path=path, count=count,
                  body_at=start, family="groups")
        if _walk_groups(data, start, sizes, ani):
            return ani
    return partial
