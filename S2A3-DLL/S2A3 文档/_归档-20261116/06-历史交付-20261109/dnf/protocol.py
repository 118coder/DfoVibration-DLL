"""dnf.protocol - the game server wire format, consolidated.

Sources: the protocol research shipped in DNF一键包/docs (协议规格.md,
密钥与算法总览.md) plus independent checks here (key-size sum, round trips).

Two servers are involved:
  * entry server (7001): plain sessions, AES for a few replies
  * game server (10011/7005 shim): header + custom CRC + one of 14 ciphers

C->S header is 13 bytes, S->C header is 15 bytes:

    C->S: class(1) opcode(u16 le) length(i32 le) check(1) session(3) seq(u16 le)
    S->C: class(1) opcode(u16 le) length(i32 le) seq/check(4) ...
"""
from __future__ import annotations
import struct
from dataclasses import dataclass

C2S_HEADER = 13
S2C_HEADER = 15
SESSION_LEN = 3

# 14 graph ciphers, in Cipher::Cipher() order.  Sizes sum to 334 = the master key
# length carried in CHANNELINFO.
GRAPHS = [
    # (index, name, key_len, block)
    (0, "CNCryptoShift", 8, 4),
    (1, "CNCryptoRijndael", 16, 16),
    (2, "CNCryptoBlowFish", 56, 8),
    (3, "CNCryptoRc6", 60, 16),
    (4, "CNCryptoTwoFish", 32, 16),
    (5, "CNCryptoTea", 16, 16),
    (6, "CNCryptoKasumi", 16, 8),
    (7, "CNCryptoXTea", 16, 8),
    (8, "CNCryptoNoekeon", 16, 16),
    (9, "CNCryptoKhazad", 16, 8),
    (10, "CNCryptoCast5", 16, 8),
    (11, "CNCryptoSkipjack", 10, 8),
    (12, "CNCryptoMulti2", 40, 8),
    (13, "CNCryptoAnubis", 16, 16),
]
MASTER_KEY_LEN = sum(g[2] for g in GRAPHS)          # 334

G7_XOR = 0xB5
CRC_POLY = 0x4DB89129
CHECK_FOLD_XOR = 0x18
CLIENT_AES_KEY = b"7:;:78675;51;385"                # fixed in the 5.382 client


# ---- header ------------------------------------------------------------
@dataclass
class Packet:
    cls: int
    opcode: int
    length: int
    body: bytes
    check: int = 0
    session: bytes = b"\x00" * SESSION_LEN
    seq: int = 0


def parse_c2s(data: bytes) -> Packet | None:
    if len(data) < C2S_HEADER:
        return None
    cls = data[0]
    opcode = struct.unpack_from("<H", data, 1)[0]
    length = struct.unpack_from("<i", data, 3)[0]
    check = data[7]
    session = data[8:11]
    seq = struct.unpack_from("<H", data, 11)[0]
    return Packet(cls, opcode, length, data[C2S_HEADER:length], check, session, seq)


def parse_s2c(data: bytes) -> Packet | None:
    if len(data) < S2C_HEADER:
        return None
    cls = data[0]
    opcode = struct.unpack_from("<H", data, 1)[0]
    length = struct.unpack_from("<i", data, 3)[0]
    return Packet(cls, opcode, length, data[S2C_HEADER:length])


def build_c2s(opcode: int, body: bytes, seq: int, session: bytes = b"\x00" * 3,
              cls: int = 1) -> bytes:
    if len(session) != SESSION_LEN:
        raise ValueError(f"session must be {SESSION_LEN} bytes")
    total = C2S_HEADER + len(body)
    hdr = bytearray(C2S_HEADER)
    hdr[0] = cls
    struct.pack_into("<H", hdr, 1, opcode)
    struct.pack_into("<i", hdr, 3, total)
    hdr[7] = checksum(seq, body)
    hdr[8:11] = session
    struct.pack_into("<H", hdr, 11, seq)
    return bytes(hdr) + body


# ---- checksum ----------------------------------------------------------
def _crc_table(poly: int = CRC_POLY):
    table = [0] * 256
    c, n = 1, 0x80
    while n:
        c = (c >> 1) ^ (poly if c & 1 else 0)
        for k in range(0, 0x100, n << 1):
            table[n + k] = c ^ table[k]
        n >>= 1
    return table


_TABLE = _crc_table()


def crc32(seed: int, data: bytes) -> int:
    crc = (~seed) & 0xFFFFFFFF
    for b in data:
        crc = (crc >> 8) ^ _TABLE[(crc ^ b) & 0xFF]
    return (~crc) & 0xFFFFFFFF


def checksum(seq: int, plaintext: bytes) -> int:
    """The one-byte check at header[7]; covers seq + the *decrypted* body."""
    c = crc32(0, struct.pack("<H", seq) + plaintext)
    fold = ((c & 0xFF) ^ ((c >> 8) & 0xFF) ^ ((c >> 16) & 0xFF)
            ^ ((c >> 24) & 0xFF) ^ CHECK_FOLD_XOR)
    return fold & 0xFF


# ---- G7 (channel-info / downstream obfuscation) ------------------------
def _rol2(x: int) -> int:
    return ((x << 2) | (x >> 6)) & 0xFF


def _ror2(x: int) -> int:
    return ((x >> 2) | (x << 6)) & 0xFF


def g7_decode(data: bytes) -> bytes:
    return bytes(_ror2(b) ^ G7_XOR for b in data)


def g7_encode(data: bytes) -> bytes:
    return bytes(_rol2(b ^ G7_XOR) for b in data)


# ---- cipher selection --------------------------------------------------
def pick_graph(opcode: int):
    idx = opcode % len(GRAPHS)
    return GRAPHS[idx]


def key_slices(master: bytes) -> list[tuple[str, int, int, bytes]]:
    """Split the 334-byte master key into the per-graph keys."""
    if len(master) < MASTER_KEY_LEN:
        raise ValueError(f"master key must be {MASTER_KEY_LEN} bytes, got {len(master)}")
    out, off = [], 0
    for idx, name, klen, block in GRAPHS:
        out.append((name, idx, block, master[off:off + klen]))
        off += klen
    return out
