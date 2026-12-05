"""Locate string xrefs in df_game_r.exe by decoding function-by-function.

Linear sweep desyncs on x64 (it hits data/padding and skips real code), so we
use the PE exception directory (.pdata): each RUNTIME_FUNCTION gives an exact
BeginAddress/EndAddress.  Decoding only inside those ranges keeps us on real
instructions.

Usage:
    _fn_xref.py --string "[module damage rate]"
    _fn_xref.py --list-functions          # summary only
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

    def off_to_va(self, off):
        for s in self.sections:
            if s["raw"] <= off < s["raw"] + s["rawsize"]:
                return self.base + s["va"] + (off - s["raw"])
        return None

    def find_str(self, lit):
        return [self.off_to_va(k) for k in self._find(lit.encode())]

    def _find(self, needle):
        out, start = [], 0
        while True:
            k = self.d.find(needle, start)
            if k < 0:
                return out
            out.append(k)
            start = k + 1

    def functions(self):
        """Parse .pdata RUNTIME_FUNCTION entries -> [(begin_va, end_va)]."""
        pd = self.sec(".pdata")
        if not pd:
            return []
        raw = self.d[pd["raw"]:pd["raw"] + pd["rawsize"]]
        out = []
        for i in range(len(raw) // 12):
            begin, end, _unwind = struct.unpack_from("<III", raw, i * 12)
            if begin == 0 or end <= begin:
                continue
            out.append((self.base + begin, self.base + end))
        # IMPORTANT: .pdata addresses are RVAs
        return out


def main():
    pe = PE(EXE)
    funcs = pe.functions()
    print(f"函数（来自 .pdata）: {len(funcs):,}")

    if "--list-functions" in sys.argv:
        sizes = sorted(b - a for a, b in funcs)
        print(f"最小 {sizes[0]} B  中位 {sizes[len(sizes)//2]} B  最大 {sizes[-1]} B")
        return

    lit = sys.argv[sys.argv.index("--string") + 1] if "--string" in sys.argv else "[module damage rate]"
    targets = set(pe.find_str(lit))
    print(f"字符串 {lit!r} 命中 {len(targets)} 处: " + ", ".join(f"0x{t:016X}" for t in sorted(targets)))
    if not targets:
        return

    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    md.detail = True

    hits = []
    for begin, end in funcs:
        size = end - begin
        if size > 0x8000:
            continue
        rva = begin - pe.base
        # find file offset
        off = None
        for s in pe.sections:
            if s["va"] <= rva < s["va"] + s["rawsize"]:
                off = s["raw"] + (rva - s["va"])
                break
        if off is None:
            continue
        code = pe.d[off:off + size]
        for ins in md.disasm(code, begin):
            done = False
            for op in ins.operands:
                if op.type == capstone.x86.X86_OP_MEM and op.mem.base == capstone.x86.X86_REG_RIP:
                    if ins.address + ins.size + op.mem.disp in targets:
                        hits.append((begin, ins.address, ins.mnemonic, ins.op_str))
                        done = True
                        break
            if done:
                break

    print(f"\n引用该字符串的函数: {len(hits)} 个")
    for fn, at, mn, ops in hits[:12]:
        print(f"  函数 0x{fn:016X}  引用点 0x{at:016X}  {mn} {ops}")


main()
