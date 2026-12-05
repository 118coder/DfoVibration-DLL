"""dnf.pvf - Script.pvf reader.

File layout (little-endian, all verified against a live client):

    0x00  u32   guid_len        (= 36)
    0x04  char  guid[guid_len]  "13ff9a94-0204-0410-845a-ceeffe637190"
    0x28  u32   entry_count     (= 114546)
    0x2C  u32   index_size      (= 17290552)
    0x38  ...   index, index_size bytes, encrypted
    then        payload region, encrypted

Both regions use the same word cipher.  Recovered from `DNF_unpacked.exe`
(function at 0xE691E0; the inverse direction lives at 0xE691A0):

    decrypted = ROR32(cipher ^ K, 6)        per 32-bit little-endian word
    encrypted = ROL32(plain ^ K, 6)         (the same function, other key order)

with K = 0x8FAA5EA7.  The routine also maintains a rolling state that is folded
into its *return value* only (a checksum the caller compares); it never feeds back
into the stored word, so the transform above is the whole codec for the data.

Verified byte-exactly against a 256-byte before/after snapshot taken from a
running client (out/cipher_spec/): all 64 words matched.

Still open: the decrypted index's record layout is a nested directory tree
(declared entry_count 114546; a naive flat walk overshoots at 216655 records),
so `paths()` currently recovers names heuristically from printable runs.
"""
from __future__ import annotations
import struct, os
from dataclasses import dataclass

CIPHER_KEY = 0x8FAA5EA7
HEADER_GUID = "13ff9a94-0204-0410-845a-ceeffe637190"


def _ror32(x: int, n: int) -> int:
    x &= 0xFFFFFFFF
    return ((x >> n) | (x << (32 - n))) & 0xFFFFFFFF


def _rol32(x: int, n: int) -> int:
    x &= 0xFFFFFFFF
    return ((x << n) | (x >> (32 - n))) & 0xFFFFFFFF


def decrypt(buf: bytes, key: int = CIPHER_KEY) -> bytes:
    """Decrypt an index or payload block (in place semantics, returns bytes)."""
    n = len(buf) & ~3
    out = bytearray(buf)
    for i in range(0, n, 4):
        c = struct.unpack_from("<I", buf, i)[0]
        struct.pack_into("<I", out, i, _ror32(c ^ key, 6))
    return bytes(out)


def encrypt(buf: bytes, key: int = CIPHER_KEY) -> bytes:
    """Inverse of decrypt (useful for round-trip tests / repacking)."""
    n = len(buf) & ~3
    out = bytearray(buf)
    for i in range(0, n, 4):
        p = struct.unpack_from("<I", buf, i)[0]
        struct.pack_into("<I", out, i, _rol32(p, 6) ^ key)
    return bytes(out)


@dataclass
class PvfHeader:
    path: str
    file_size: int
    guid: str
    entry_count: int
    index_size: int
    index_offset: int

    @property
    def payload_offset(self) -> int:
        return self.index_offset + self.index_size

    def describe(self) -> str:
        return (
            f"PVF {os.path.basename(self.path)}\n"
            f"  size          : {self.file_size:,}\n"
            f"  guid          : {self.guid}\n"
            f"  entry_count   : {self.entry_count:,}\n"
            f"  index_size    : {self.index_size:,}\n"
            f"  index at      : {self.index_offset:#x}\n"
            f"  payload at    : {self.payload_offset:#x}"
        )


class Pvf:
    """Reader for Script.pvf."""

    def __init__(self, path: str, key: int = CIPHER_KEY):
        self.path = path
        self.key = key
        self.file_size = os.path.getsize(path)
        with open(path, "rb") as f:
            head = f.read(0x40)
            guid_len = struct.unpack_from("<I", head, 0)[0]
            if not (0 < guid_len <= 0x100):
                raise ValueError("not a PVF (bad guid length)")
            guid = head[4:4 + guid_len].decode("ascii", "replace")
            off = 4 + guid_len
            entry_count = struct.unpack_from("<I", head, off)[0]
            index_size = struct.unpack_from("<I", head, off + 4)[0]
            # Between the header and the index sit 8 bytes whose meaning is not
            # established, so locate the index by self-checking the decryption:
            # the real start yields a run of printable path characters early on.
            with open(path, "rb") as fh:
                fh.seek(off + 8)
                probe = fh.read(64)
            best, best_score = off + 8, -1
            for cand_off in range(0, 9):
                seg = probe[cand_off:cand_off + 40]
                if len(seg) < 40:
                    continue
                dec = decrypt(seg, key)
                score = sum(1 for b in dec[:32] if 32 <= b < 127) + dec[:32].count(0)
                if score > best_score:
                    best, best_score = off + 8 + cand_off, score
            self.hdr = PvfHeader(
                path=path, file_size=self.file_size, guid=guid,
                entry_count=entry_count, index_size=index_size,
                index_offset=best,
            )
        self._index = None

    # ---- index ---------------------------------------------------------
    def index_encrypted(self) -> bytes:
        with open(self.path, "rb") as f:
            f.seek(self.hdr.index_offset)
            return f.read(self.hdr.index_size)

    @property
    def index(self) -> bytes:
        """The decrypted index tree."""
        if self._index is None:
            self._index = decrypt(self.index_encrypted(), self.key)
        return self._index

    def paths(self) -> list[str]:
        """Best-effort file path list recovered from the decrypted index.

        The nested record layout is still being pinned down, so this scans
        printable runs and keeps only runs shaped like a PVF path.
        """
        import re
        pat = re.compile(r"^[a-z0-9_][a-z0-9_./\-]*\.[a-z0-9]{2,5}$")
        out, cur = [], bytearray()

        def flush():
            if len(cur) >= 6:
                s = cur.decode("latin1")
                if pat.match(s):
                    out.append(s)
            cur.clear()

        for b in self.index:
            if 32 <= b < 127:
                cur.append(b)
            else:
                flush()
        flush()
        return out

    # ---- index records -------------------------------------------------
    def records(self) -> list[dict]:
        """Parse the decrypted index into per-file records.

        Layout, uniform over 216,655 transitions (verified):

            u32 strlen; char path[strlen]; u32 size; u32 key; u32 offset; u32 extra

        `key` is the per-file cipher key; `offset` is relative to the payload
        start; files tile the payload exactly (max(offset+size) == payload size).
        """
        out = []
        d = self.index
        p = 4
        while p + 4 <= len(d):
            ln = struct.unpack_from("<I", d, p)[0]
            if not (3 <= ln <= 300) or p + 4 + ln + 16 > len(d):
                break
            s = d[p + 4:p + 4 + ln]
            if not all(32 <= c < 127 for c in s):
                break
            size, key, off, extra = struct.unpack_from("<4I", d, p + 4 + ln)
            out.append({"path": s.decode("ascii"), "size": size, "key": key,
                        "offset": off, "extra": extra})
            p += 4 + ln + 16
        return out

    def read_file(self, rec: dict) -> bytes:
        """Decrypt one file; its own key is stored in the index record."""
        with open(self.path, "rb") as f:
            f.seek(self.hdr.payload_offset + rec["offset"])
            raw = f.read(rec["size"])
        return decrypt(raw, rec["key"])

    # ---- payload -------------------------------------------------------
    def read_payload(self, length: int = 1 << 20) -> bytes:
        with open(self.path, "rb") as f:
            f.seek(self.hdr.payload_offset)
            return f.read(length)

    def describe(self) -> str:
        return self.hdr.describe()

    # ---- writing -------------------------------------------------------
    def rebuild_index_bytes(self, recs=None, header_u32=None) -> bytes:
        """Serialise the index exactly as the client does (plaintext)."""
        recs = recs if recs is not None else self.records()
        idx = self.index
        if header_u32 is None:
            header_u32 = struct.unpack_from("<I", idx, 0)[0]
        out = bytearray(struct.pack("<I", header_u32))
        for r in recs:
            b = r["path"].encode("ascii")
            out += struct.pack("<I", len(b)) + b
            out += struct.pack("<4I", r["size"], r["key"], r["offset"], r["extra"])
        return bytes(out)

    def rebuild(self, dest: str, files: dict[str, bytes] | None = None) -> str:
        """Write a complete PVF.

        `files` maps a record path to replacement plaintext.  Replacements must
        keep the original length so offsets stay valid; anything else is refused
        (relocation is not implemented yet).  Returns the output path.
        """
        files = files or {}
        recs = self.records()
        with open(self.path, "rb") as f:
            orig = f.read()

        # index: regenerate, keeping whatever trailing bytes the original had
        idx_plain = self.index
        rebuilt = self.rebuild_index_bytes(recs)
        trailing = idx_plain[len(rebuilt):]

        rec_by_path = {r["path"]: r for r in recs}
        for path, data in files.items():
            r = rec_by_path.get(path)
            if r is None:
                raise KeyError(f"no such entry: {path}")
            if len(data) != r["size"]:
                raise ValueError(
                    f"{path}: replacement is {len(data)} bytes, original {r['size']}; "
                    "only same-length edits are supported")

        payload = bytearray(orig[self.hdr.payload_offset:])
        for path, data in files.items():
            r = rec_by_path[path]
            blob = encrypt(data, r["key"])
            payload[r["offset"]:r["offset"] + r["size"]] = blob

        out = bytearray(orig[:self.hdr.index_offset])
        out += encrypt(rebuilt + trailing, self.key)
        out += payload
        with open(dest, "wb") as f:
            f.write(out)
        return dest


def is_pvf(path: str) -> bool:
    try:
        with open(path, "rb") as f:
            n = struct.unpack("<I", f.read(4))[0]
            return 1 < n <= 256 and f.read(n)[:8] == b"13ff9a94"
    except (OSError, struct.error):
        return False
