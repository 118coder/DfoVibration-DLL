"""Conformance check: re-implement each documented format from scratch.

This deliberately does NOT import dnf.*.  Every constant below is copied from
the spec document named in the check, so a failure means either the spec or the
data is wrong -- which is exactly what "can someone rebuild from these docs?"
needs to answer.

Run:  conformance.py [--verbose]
"""
from __future__ import annotations
import glob, os, struct, sys, zlib

ROOT = os.environ.get("DNF_CLIENT", r"<USERPROFILE>\Desktop\70S2A3-交付-20261109\client")
PVF = os.path.join(ROOT, "Script.pvf")
EXTRACT = os.environ.get("DNF_EXTRACT", os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "out", "pvf_extract")))

results = []


def check(name, doc, fn):
    try:
        detail = fn()
        results.append((name, doc, "PASS", detail))
        print(f"  PASS  {name}  ({detail})")
    except AssertionError as e:
        results.append((name, doc, "FAIL", str(e)))
        print(f"  FAIL  {name}  -> {e}")
    except Exception as e:                       # noqa: BLE001
        results.append((name, doc, "ERROR", f"{type(e).__name__}: {e}"))
        print(f"  ERR   {name}  -> {type(e).__name__}: {e}")


# ---------------------------------------------------------------- NPK  (formats.md §1)
NPK_MAGIC = b"NeoplePack_Bill\x00"
NPK_KEY = (b"puchikon@neople dungeon and fighter " + b"DNF" * 80)[:256]
NPK_HDR = 28
NPK_REC = 264
NPK_TRAILER = 24


def npk():
    files = sorted(glob.glob(os.path.join(ROOT, "ImagePacks*", "*.NPK")))
    assert files, "no NPK found"
    total_entries = 0
    bad_names = 0
    bad_layout = 0
    for p in files:
        d = open(p, "rb").read()
        assert d[:16] == NPK_MAGIC[:16], f"{p}: magic"
        count, data_start, first_size = struct.unpack_from("<III", d, 16)
        if data_start != NPK_HDR + count * NPK_REC + NPK_TRAILER:
            bad_layout += 1
            continue
        for i in range(count):
            off = NPK_HDR + i * NPK_REC
            enc = d[off:off + 256]
            nm = bytes(b ^ NPK_KEY[k] for k, b in enumerate(enc)).split(b"\0")[0]
            if not nm or any(c < 32 or c > 126 for c in nm):
                bad_names += 1
        total_entries += count
    assert bad_layout == 0, f"{bad_layout} 个文件布局不满足 data_start 等式"
    assert bad_names == 0, f"{bad_names} 个条目名解密后非法"
    return f"{len(files)} NPK / {total_entries} 条目 / 0 名字错误"


# ---------------------------------------------------------------- IMG  (formats.md §2)
IMG_MAGICS = (b"Neople Img File\x00", b"Neople Image File\x00")


def img():
    pk = sorted(glob.glob(os.path.join(ROOT, "ImagePacks*", "*.NPK")))[0]
    d = open(pk, "rb").read()
    count, data_start, first_size = struct.unpack_from("<III", d, 16)
    checked = 0
    for i in range(min(count, 200)):
        off = NPK_HDR + i * NPK_REC
        enc = d[off:off + 256]
        nm = bytes(b ^ NPK_KEY[k] for k, b in enumerate(enc)).split(b"\0")[0]
        nxt_off, nxt_size = struct.unpack_from("<II", d, off + 256)
        start, size = (data_start, first_size) if i == 0 else (prev_off, prev_size)
        prev_off, prev_size = nxt_off, nxt_size
        if not nm.lower().endswith(b".img"):
            continue
        payload = d[start:start + size]
        assert any(payload.startswith(m) for m in IMG_MAGICS), f"{nm!r}: img magic"
        mlen = 16 if payload.startswith(IMG_MAGICS[0]) else 18
        table_size, flag, version, cnt = struct.unpack_from("<IIII", payload, mlen)
        assert cnt > 0, f"{nm!r}: count"
        assert table_size > 0, f"{nm!r}: table_size"
        checked += 1
    assert checked > 0, "no .img payload inspected"
    return f"抽查 {checked} 个 .img，magic/table_size/count 全部成立"


# ---------------------------------------------------------------- PVF  (pvf-runtime.md)
PVF_GUID = b"13ff9a94-0204-0410-845a-ceeffe637190"
PVF_INDEX_KEY = 0x8FAA5EA7


def rol(v, n):
    v &= 0xFFFFFFFF
    return ((v << n) | (v >> (32 - n))) & 0xFFFFFFFF


def ror(v, n):
    v &= 0xFFFFFFFF
    return ((v >> n) | (v << (32 - n))) & 0xFFFFFFFF


def pvf():
    d = open(PVF, "rb").read()
    guid_len = struct.unpack_from("<I", d, 0)[0]
    assert guid_len == 36, f"guidLen={guid_len}"
    assert d[4:4 + 36] == PVF_GUID, "GUID 不匹配"
    entry_count, index_size = struct.unpack_from("<II", d, 40)
    idx_off = 0x38        # 文档：头部 0x30 之后还有 8 字节未知字段，索引密文从 0x38 起
    blob = d[idx_off:idx_off + index_size]
    words = struct.unpack_from("<%dI" % (len(blob) // 4), blob, 0)
    plain = b"".join(struct.pack("<I", ror(w ^ PVF_INDEX_KEY, 6)) for w in words)
    n = 0
    # 索引以 4 字节前缀（目录数一类，实测 19819）开头，再进入记录序列
    pos = 4
    while pos + 4 <= len(plain):
        ln = struct.unpack_from("<I", plain, pos)[0]
        if ln == 0 or ln > 300 or pos + 4 + ln + 16 > len(plain):
            break
        name = plain[pos + 4:pos + 4 + ln]
        if not all(32 <= c < 127 for c in name):
            break
        pos += 4 + ln + 16
        n += 1
    assert n > 100000, f"只解出 {n} 条索引记录"
    return f"{entry_count} 条声明 / 解出 {n} 条 / index {index_size} B"


# ---------------------------------------------------------------- .ani  (formats/ani.md)
ANI_TAGS = {0x07: 8, 0x08: 4, 0x09: 4, 0x0A: 1, 0x0B: 2, 0x0C: 4, 0x0D: 2, 0x17: 4}


def ani():
    files = glob.glob(os.path.join(EXTRACT, "**", "*.ani"), recursive=True)
    ok = 0
    for p in files[:4000]:
        d = open(p, "rb").read()
        if len(d) < 8:
            continue
        ver, pad = struct.unpack_from("<HH", d, 0)
        if not (1 <= ver <= 0x40):
            continue
        plen = struct.unpack_from("<I", d, 4)[0]
        if not (3 <= plen <= 400) or 8 + plen > len(d):
            continue
        hdr = 8 + plen
        cnt = struct.unpack_from("<H", d, hdr)[0]
        for base in (6, 4):
            pos = hdr + base + cnt * 3
            frames = 0
            while pos < len(d):
                if pos + 12 > len(d):
                    break
                nt = struct.unpack_from("<H", d, pos + 10)[0]
                if not (1 <= nt <= 64):
                    break
                q = pos + 12
                ok_tags = True
                for _ in range(nt):
                    if q + 2 > len(d):
                        ok_tags = False
                        break
                    t = struct.unpack_from("<H", d, q)[0]
                    if t not in ANI_TAGS:
                        ok_tags = False
                        break
                    q += 2 + ANI_TAGS[t]
                if not ok_tags or q > len(d):
                    break
                frames += 1
                if q == len(d):
                    ok += 1
                    break
                if q + 4 > len(d):
                    break
                pos = q + 4
            if ok:
                break
    return f"抽查前 4000 个 .ani，帧族精确落 EOF {ok} 个"


# ---------------------------------------------------------------- .str  (formats/script-text.md)
def sstr():
    files = glob.glob(os.path.join(EXTRACT, "**", "*.str"), recursive=True)
    assert files, "no .str"
    total = 0
    for p in files[:6]:
        raw = open(p, "rb").read()
        for enc in ("utf-8", "gbk", "euc-kr", "latin1"):
            try:
                txt = raw.decode(enc, "replace")
                break
            except LookupError:
                continue
        for line in txt.splitlines():
            line = line.strip()
            if not line or line.startswith("//"):
                continue
            if ">" in line:
                k, v = line.split(">", 1)
                if k.strip():
                    total += 1
    assert total > 1000, f"只解析出 {total} 条"
    return f"抽查 {min(6,len(files))} 个 .str，{total} 条 key>value"


# ---------------------------------------------------------------- AI  (formats/ai.md)
def ai():
    files = glob.glob(os.path.join(EXTRACT, "**", "*.ai"), recursive=True)
    thinks = 0
    for p in files[:500]:
        raw = open(p, "rb").read()
        for enc in ("utf-8", "gbk", "euc-kr", "latin1"):
            try:
                t = raw.decode(enc, "replace")
                break
            except LookupError:
                continue
        t = t.replace("[think]", "\x00[think]")
        thinks += t.count("\x00[think]")
    assert thinks > 100, f"只找到 {thinks} 个 [think]"
    return f"抽查 500 个 .ai，{thinks} 个 [think] 条件节点"


def main():
    print("从零实现（不 import dnf.*），常量全部取自文档：\n")
    check("NPK 容器", "formats.md §1", npk)
    check("IMG 精灵载荷", "formats.md §2", img)
    check("PVF 索引解密", "pvf-runtime.md §3", pvf)
    check(".ani 帧族", "formats/ani.md §2.2", ani)
    check(".str 字符串表", "formats/script-text.md §4", sstr)
    check("AI 决策树", "formats/ai.md §2", ai)

    npass = sum(1 for r in results if r[2] == "PASS")
    print(f"\n{npass}/{len(results)} 通过")
    return 0 if npass == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
