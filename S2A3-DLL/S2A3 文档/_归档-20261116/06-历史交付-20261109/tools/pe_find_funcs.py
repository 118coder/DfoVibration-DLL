"""Map .rdata strings to the functions that reference them (x64, .pdata-driven).

Linear sweeping desyncs on x64, so decoding is restricted to the exact function
ranges the exception directory provides.  For every ASCII string in .rdata that
matches one of the given substrings, we report which function references it.

Usage:
    pe_find_funcs.py damage critical defense
    pe_find_funcs.py --exact "[on damage]"
"""
import struct
import sys

import capstone

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

EXE = r"<USERPROFILE>\Desktop\台服windows服务端\neople\game\df_game_r.exe"


class PE:
    def __init__(self, path):
        self.d = open(path, "rb").read()
        d = self.d
        e = struct.unpack_from("<I", d, 0x3C)[0]
        nsec = struct.unpack_from("<H", d, e + 6)[0]
        opt_size = struct.unpack_from("<H", d, e + 20)[0]
        opt = e + 24
        self.base = struct.unpack_from("<Q", d, opt + 24)[0]
        sec = opt + opt_size
        self.sections = []
        for i in range(nsec):
            o = sec + i * 40
            nm = d[o:o + 8].rstrip(b"\0").decode("latin1")
            vs, va, rs, rp = struct.unpack_from("<IIII", d, o + 8)
            self.sections.append({"name": nm, "va": va, "vsize": vs, "raw": rp, "rawsize": rs})

    def sec(self, name):
        for s in self.sections:
            if s["name"] == name:
                return s
        return None

    def va_to_off(self, va):
        rva = va - self.base
        for s in self.sections:
            if s["va"] <= rva < s["va"] + s["rawsize"]:
                return s["raw"] + (rva - s["va"])
        return None

    def functions(self):
        pd = self.sec(".pdata")
        raw = self.d[pd["raw"]:pd["raw"] + pd["rawsize"]]
        out = []
        for i in range(len(raw) // 12):
            begin, end, _ = struct.unpack_from("<III", raw, i * 12)
            if begin and end > begin:
                out.append((self.base + begin, self.base + end))
        return out

    def ascii_strings(self, minlen=4):
        """Yield (va, text) for printable NUL-terminated runs in .rdata."""
        rd = self.sec(".rdata")
        raw = self.d[rd["raw"]:rd["raw"] + rd["rawsize"]]
        cur = bytearray()
        start = 0
        for i, b in enumerate(raw):
            if 32 <= b < 127:
                if not cur:
                    start = i
                cur.append(b)
            else:
                if len(cur) >= minlen:
                    yield self.base + rd["va"] + start, cur.decode("ascii")
                cur = bytearray()
        if len(cur) >= minlen:
            yield self.base + rd["va"] + start, cur.decode("ascii")


def decode_functions(pe, funcs, targets):
    """Return {string_va: [(func_begin, insn_va)]}."""
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    md.detail = True
    out = {}
    for begin, end in funcs:
        size = end - begin
        if size > 0x8000 or size <= 0:
            continue
        off = pe.va_to_off(begin)
        if off is None:
            continue
        code = pe.d[off:off + size]
        for ins in md.disasm(code, begin):
            for op in ins.operands:
                if op.type == capstone.x86.X86_OP_MEM and op.mem.base == capstone.x86.X86_REG_RIP:
                    tgt = ins.address + ins.size + op.mem.disp
                    if tgt in targets:
                        out.setdefault(tgt, []).append((begin, ins.address))
                    break
    return out


def main():
    pe = PE(EXE)
    if "--exact" in sys.argv:
        wanted = {sys.argv[sys.argv.index("--exact") + 1]}
        exact = True
    else:
        wanted = set(sys.argv[1:]) or {"damage"}
        exact = False

    hits = []
    for va, txt in pe.ascii_strings():
        if exact:
            if txt == list(wanted)[0]:
                hits.append((va, txt))
        elif any(w.lower() in txt.lower() for w in wanted):
            hits.append((va, txt))
    print(f".rdata 命中字符串: {len(hits)}")
    for va, txt in hits[:30]:
        print(f"  0x{va:016X}  {txt[:70]!r}")

    funcs = pe.functions()
    targets = {va for va, _ in hits}
    print(f"\n函数数 {len(funcs):,}，开始逐函数解码（只看 <=32KB 的函数）…")
    refs = decode_functions(pe, funcs, targets)

    # invert: function -> strings
    by_fn = {}
    for sva, lst in refs.items():
        for fn, at in lst:
            by_fn.setdefault(fn, []).append(sva)
    text = {va: t for va, t in hits}
    print(f"\n引用这些字符串的函数: {len(by_fn)} 个")
    for fn in sorted(by_fn):
        ss = by_fn[fn]
        print(f"  函数 0x{fn:016X}  引用 {len(ss)} 个字符串")
        for s in ss[:5]:
            print(f"      0x{s:016X} {text.get(s,'?')[:60]!r}")


main()
