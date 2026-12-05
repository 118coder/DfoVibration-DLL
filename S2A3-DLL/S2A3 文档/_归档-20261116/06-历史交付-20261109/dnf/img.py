"""dnf.img - Neople IMG sprite container reader (reconstructed).

Layout (little-endian):
    0x00  char  magic[16] "Neople Img File\\0"
    0x10  u32   table_size    (byte length of the record table)
    0x14  u32   flag          (0 or 1)
    0x18  u32   version       (2)
    0x1C  u32   count         (records, links included)
    0x20  Record[count]       variable length, table_size bytes total
          pixel blobs, in record order

Record:
    0x11 link   -> 8 bytes  (type, target_index)
    image       -> 36 bytes (9 x u32)
        u32 type      0x0E=ARGB1555, 0x0F=ARGB4444, 0x10=ARGB8888
        u32 comp      6 = zlib/deflate, 5 = stored
        u32 width, height
        u32 length    stored byte length (see CURSOR note)
        u32 x, y      placement inside the canvas
        u32 canvas_w, canvas_h

CURSOR / length quirk (this is why naive walking drifts):
    ``length`` is *not* reliable for every record.  A 1x1 placeholder frame
    (comp=5, width=height=1) is declared ``length=4`` but actually occupies only
    2 bytes (one transparent ARGB1555 pixel), so every placeholder shifts the
    cursor 2 bytes forward and the error accumulates across the file.
    The payloads are otherwise standard zlib streams (``78 9C`` + deflate +
    adler32) or stored pixels, and deflate streams are self-terminating, so the
    reader advances by what the stream itself reports (``unused_data``) and only
    falls back to ``length`` when a stream cannot be located.
"""
from __future__ import annotations
import struct, zlib
from dataclasses import dataclass
from typing import List, Optional

MAGICS = (b"Neople Img File\x00", b"Neople Image File\x00")
BYTES_PER_PX = {0x0E: 2, 0x0F: 2, 0x10: 4}
TYPE_NAMES = {0x0E: "argb1555", 0x0F: "argb4444", 0x10: "argb8888"}
TYPE_LINK = 0x11
REC_LINK = 8        # type + target index
REC_IMAGE = 36      # 9 x u32

_ZLIB_HDR = (b"\x78\x01", b"\x78\x5e", b"\x78\x9c", b"\x78\xda")


def _probe_stream(data: bytes, p: int, expected: int, window: int = 1 << 16):
    """Inflate the stream at ``p`` and report (consumed, out).

    Returns ``(consumed, out)`` for the best candidate, or ``None``.  Candidates
    that decode to exactly ``expected`` bytes win; the stream's own
    ``unused_data`` gives the true consumed length, which defeats the
    ``length``-field drift.
    """
    if p >= len(data):
        return None
    chunk = data[p:p + window + 32]
    best = None
    for wbits in (15, -15):
        for skip in range(0, 5):
            if wbits == 15 and chunk[skip:skip + 2] not in _ZLIB_HDR:
                continue
            d = zlib.decompressobj(wbits)
            try:
                out = d.decompress(chunk[skip:])
            except zlib.error:
                continue
            consumed = skip + (len(chunk) - skip - len(d.unused_data))
            if expected and len(out) == expected:
                return consumed, out
            if best is None or len(out) > len(best[1]):
                best = (consumed, out)
    return best


def _inflate(blob: bytes, expected: int = 0) -> bytes:
    """Inflate a payload given as an exact byte slice (fallback path)."""
    r = _probe_stream(blob, 0, expected, window=len(blob))
    if r is None:
        return blob
    return r[1]


@dataclass
class Sprite:
    type: int
    comp: int
    width: int
    height: int
    length: int
    x: int
    y: int
    canvas_w: int
    canvas_h: int
    raw: bytes = b""

    @property
    def fmt(self) -> str:
        return TYPE_NAMES.get(self.type, f"0x{self.type:02X}")

    def rgba(self) -> bytes:
        """Return RGBA8888 bytes (len = w*h*4)."""
        w, h = self.width, self.height
        src = self.raw
        out = bytearray(w * h * 4)
        if self.type == 0x10:
            if len(src) < w * h * 4:
                src = src.ljust(w * h * 4, b"\0")
            # stored as B,G,R,A
            out[0::4] = src[2::4]
            out[1::4] = src[1::4]
            out[2::4] = src[0::4]
            out[3::4] = src[3::4]
        elif self.type in (0x0E, 0x0F):
            n = w * h
            if len(src) < n * 2:
                src = src.ljust(n * 2, b"\0")
            v = struct.unpack_from("<%dH" % n, src, 0)
            if self.type == 0x0E:
                for i, p in enumerate(v):
                    a = 0xFF if p & 0x8000 else 0x00
                    r = (p >> 10) & 0x1F
                    g = (p >> 5) & 0x1F
                    b = p & 0x1F
                    o = i * 4
                    out[o] = (r << 3) | (r >> 2)
                    out[o + 1] = (g << 3) | (g >> 2)
                    out[o + 2] = (b << 3) | (b >> 2)
                    out[o + 3] = a
            else:
                for i, p in enumerate(v):
                    o = i * 4
                    out[o] = ((p >> 8) & 0xF) * 17
                    out[o + 1] = ((p >> 4) & 0xF) * 17
                    out[o + 2] = (p & 0xF) * 17
                    out[o + 3] = ((p >> 12) & 0xF) * 17
        return bytes(out)


class Img:
    def __init__(self, data: bytes):
        self.data = data
        self.magic_len = 16
        for m in MAGICS:
            if data.startswith(m):
                self.magic_len = len(m)
                break
        else:
            raise ValueError("not a Neople IMG: %r" % data[:16])
        self.table_size, self.flag, self.version, self.count = struct.unpack_from("<4I", data, 0x10)
        # The 18-byte magic variant ("Neople Image File\0") overruns the 16-byte
        # magic field, so `table_size` picks up the trailing 'e' and is garbage.
        # The record count at 0x1C stays valid, so fall back to count*36.
        if self.table_size != self.count * REC_IMAGE or 0x20 + self.table_size > len(data):
            self.table_size = self.count * REC_IMAGE

        self.sprites = self._walk(data, 0x20 + self.table_size)
        if self._end != len(data):
            # A few malformed files (18-byte magic) carry fewer table records than
            # the count suggests.  Recover by trying every shorter table and keep
            # the one whose payload walk lands closest to EOF (exact wins).
            best = None
            best_delta = abs(len(data) - self._end)
            for k in range(1, min(self.count, (len(data) - 0x20) // REC_IMAGE) + 1):
                sprites = self._walk(data, 0x20 + k * REC_IMAGE, nrec=k)
                delta = abs(len(data) - self._end)
                if delta == 0:
                    best = (sprites, self._end, k * REC_IMAGE)
                    break
                if delta < best_delta:
                    best_delta = delta
                    best = (sprites, self._end, k * REC_IMAGE)
            if best and (best_delta < abs(len(data) - self._end) or best[1] == len(data)):
                self.sprites, self._end, self.table_size = best
                self.data_start = 0x20 + best[2]

    def _walk(self, data: bytes, data_start: int, nrec: Optional[int] = None):
        """Parse records up to data_start and decode payloads.

        Records past ``nrec`` (or with an unknown type) repeat the previous
        record's parameters; a filler slot in the table means "same sprite".
        Returns the sprite list; ``self._end`` gets the final cursor.
        """
        sprites: List[Sprite] = []
        links: dict = {}
        pos = 0x20
        limit = min(data_start, len(data))
        last = None
        while pos + 8 <= limit and len(sprites) < self.count:
            t = struct.unpack_from("<I", data, pos)[0]
            if t == TYPE_LINK:
                links[len(sprites)] = struct.unpack_from("<I", data, pos + 4)[0]
                sprites.append(Sprite(t, 0, 0, 0, 0, 0, 0, 0, 0))
                pos += REC_LINK
            else:
                f = struct.unpack_from("<9I", data, pos)
                if t not in BYTES_PER_PX and last is not None:
                    f = last
                else:
                    last = f
                sprites.append(Sprite(*f))
                pos += REC_IMAGE
        # fewer table slots than sprites: the tail repeats the last record
        while last is not None and len(sprites) < self.count and nrec is not None:
            sprites.append(Sprite(*last))
        self.links = links
        p = pos
        for s in sprites:
            if s.type == TYPE_LINK or s.length == 0:
                continue
            bpp = BYTES_PER_PX.get(s.type, 2)
            want = s.width * s.height * bpp
            if s.comp == 6:
                res = _probe_stream(data, p, want, window=s.length + 8192)
                if res is not None:
                    consumed, out = res
                    s.raw = out
                    p += consumed if consumed > 0 else s.length
                else:
                    s.raw = data[p:p + s.length]
                    p += s.length
            else:
                n = want if want else s.length
                s.raw = data[p:p + n]
                p += n
        self._end = p
        return sprites

    def __len__(self):
        return len(self.sprites)

    # ------------------------------------------------------------------
    def frame(self, index: int, canvas: bool = True):
        """Compose sprite #index onto its canvas. Returns a PIL Image."""
        from PIL import Image
        seen = set()
        while index in self.links and index not in seen:
            seen.add(index)
            index = self.links[index]
        s = self.sprites[index]
        im = Image.frombytes("RGBA", (max(s.width, 1), max(s.height, 1)), s.rgba())
        if not canvas:
            return im
        cw = max(s.canvas_w, s.x + s.width, 1)
        ch = max(s.canvas_h, s.y + s.height, 1)
        out = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        out.paste(im, (s.x, s.y), im)
        return out

    def save_png(self, index: int, path: str, canvas: bool = True):
        self.frame(index, canvas).save(path)


def is_img(data: bytes) -> bool:
    return any(data.startswith(m) for m in MAGICS)
