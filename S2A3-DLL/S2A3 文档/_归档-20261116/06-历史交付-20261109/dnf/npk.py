"""dnf.npk - Neople NPK archive reader/writer (format reconstructed from client data)."""
from __future__ import annotations
import struct, os, io
from dataclasses import dataclass
from typing import Iterator, List, Optional

NPK_MAGIC = b"NeoplePack_Bill\x00"
# 256-byte index keystream: "puchikon@neople dungeon and fighter " + "DNF" repeated.
KEY = (b"puchikon@neople dungeon and fighter " + b"DNF" * 80)[:256]
assert len(KEY) == 256

REC_SIZE = 264          # name[256] + u32 + u32
HEADER_SIZE = 28        # 16 magic + u32 count + u32 dataStart + u32 firstSize
TRAILER_SIZE = 24


@dataclass
class Entry:
    name: str
    offset: int
    size: int

    @property
    def ext(self) -> str:
        return os.path.splitext(self.name)[1].lower()

    def __repr__(self):
        return f"<Entry {self.name} {self.offset}+{self.size}>"


class Npk:
    """Reads the Neople NPK container.

    Layout (little-endian):
        char magic[16]       "NeoplePack_Bill\\0"
        u32  count
        u32  data_start      absolute file offset of the first payload
        u32  first_size      payload size of entry 0
        { char name[256] ^ KEY[i]; u32 next_off; u32 next_size }[count]   (264 B each)
        u8   trailer[24]
        payloads...
    Entry i>=1 payload bounds come from record i-1 (forward lookahead).
    """

    def __init__(self, path: str):
        self.path = path
        self._fh = open(path, "rb")
        h = self._fh.read(HEADER_SIZE)
        if len(h) < HEADER_SIZE or h[:16] != NPK_MAGIC:
            raise ValueError(f"not an NPK: {path}")
        self.count, self.data_start, self.first_size = struct.unpack_from("<III", h, 16)
        self.file_size = os.path.getsize(path)
        expect = HEADER_SIZE + self.count * REC_SIZE + TRAILER_SIZE
        if self.data_start != expect:
            raise ValueError(f"unexpected layout: data_start={self.data_start} expect={expect}")
        self._fh.seek(HEADER_SIZE)
        idx = self._fh.read(self.count * REC_SIZE)
        self.trailer = self._fh.read(TRAILER_SIZE)
        self.entries: List[Entry] = []
        prev = None
        for i in range(self.count):
            rec = idx[i * REC_SIZE:(i + 1) * REC_SIZE]
            name = bytes(rec[j] ^ KEY[j] for j in range(256)).split(b"\x00", 1)[0]
            nxt = struct.unpack_from("<II", rec, 256)
            self.entries.append(Entry(name.decode("latin1"), 0, 0))
            prev = nxt
        # bounds: entry 0 from header, entry i from record i-1
        self.entries[0].offset, self.entries[0].size = self.data_start, self.first_size
        for i in range(1, self.count):
            rec = idx[(i - 1) * REC_SIZE:(i) * REC_SIZE]
            off, size = struct.unpack_from("<II", rec, 256)
            self.entries[i].offset, self.entries[i].size = off, size

    # -- access -------------------------------------------------------
    def __len__(self):
        return len(self.entries)

    def __iter__(self) -> Iterator[Entry]:
        return iter(self.entries)

    def find(self, needle: str) -> List[Entry]:
        n = needle.lower()
        return [e for e in self.entries if n in e.name.lower()]

    def read(self, entry) -> bytes:
        if isinstance(entry, str):
            m = [e for e in self.entries if e.name == entry]
            if not m:
                raise KeyError(entry)
            entry = m[0]
        self._fh.seek(entry.offset)
        return self._fh.read(entry.size)

    def extract(self, outdir: str, pattern: Optional[str] = None) -> int:
        n = 0
        for e in self.entries:
            if pattern and pattern.lower() not in e.name.lower():
                continue
            dst = os.path.join(outdir, e.name.replace("/", os.sep))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, "wb") as f:
                f.write(self.read(e))
            n += 1
        return n

    def close(self):
        self._fh.close()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


def is_npk(path: str) -> bool:
    try:
        with open(path, "rb") as f:
            return f.read(16) == NPK_MAGIC
    except OSError:
        return False
