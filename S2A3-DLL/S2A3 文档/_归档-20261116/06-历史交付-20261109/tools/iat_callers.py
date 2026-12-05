"""Find which DNF.exe code calls nengine's CNAni / CNAnimation methods.

DNF_unpacked.exe has a rebuilt import table (.idata), so every nengine API has an
IAT slot.  A `call dword ptr [slot]` (FF 15) scan finds the real callers, which is
far more reliable than chasing string references.
"""
from __future__ import annotations
import struct, sys, collections
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

EXE = r"<USERPROFILE>\Desktop\DNF一键包\client\DNF_unpacked.exe"


class PE:
    def __init__(self, path):
        self.d = open(path, "rb").read()
        e = struct.unpack_from("<I", self.d, 0x3C)[0]
        coff = e + 4
        nsec = struct.unpack_from("<H", self.d, coff + 2)[0]
        optsz = struct.unpack_from("<H", self.d, coff + 16)[0]
        opt = coff + 20
        self.base = struct.unpack_from("<I", self.d, opt + 28)[0]
        self.imp_rva, self.imp_size = struct.unpack_from("<II", self.d, opt + 0x68)[0:2] \
            if False else (struct.unpack_from("<I", self.d, opt + 0x68)[0],
                           struct.unpack_from("<I", self.d, opt + 0x6C)[0])
        sec = opt + optsz
        self.S = []
        for i in range(nsec):
            o = sec + i * 40
            nm = self.d[o:o + 8].rstrip(b"\0").decode("latin1")
            vs, va, rs, rp = struct.unpack_from("<IIII", self.d, o + 8)
            self.S.append((nm, va, vs, rp, rs))

    def va2off(self, va):
        rva = va - self.base
        for nm, sva, vs, srp, rs in self.S:
            if sva <= rva < sva + max(vs, rs) and (rva - sva) < rs:
                return srp + (rva - sva)
        return None

    def off2va(self, off):
        for nm, sva, vs, srp, rs in self.S:
            if srp <= off < srp + rs:
                return self.base + sva + (off - srp)
        return None

    def cstr(self, va):
        o = self.va2off(va)
        if o is None:
            return None
        end = self.d.find(b"\0", o)
        return self.d[o:end].decode("latin1", "replace")

    def imports(self):
        """Yield (dll, func_or_ord, iat_va)."""
        p = self.base + self.imp_rva
        while True:
            o = self.va2off(p)
            if o is None:
                return
            ilt, ts, fc, name_rva, iat = struct.unpack_from("<IIIII", self.d, o)
            if not (ilt or name_rva or iat):
                return
            dll = self.cstr(self.base + name_rva) or "?"
            t = self.base + (ilt or iat)
            slot = self.base + iat
            while True:
                oo = self.va2off(t)
                if oo is None:
                    break
                v = struct.unpack_from("<I", self.d, oo)[0]
                if v == 0:
                    break
                if v & 0x80000000:
                    name = f"#{v & 0xFFFF}"
                else:
                    name = self.cstr(self.base + v + 2) or "?"
                yield dll, name, slot
                t += 4
                slot += 4
            p += 20


def main():
    pe = PE(EXE)
    print(f"{EXE.split(chr(92))[-1]}  base={pe.base:#x}  imports rva={pe.imp_rva:#x}")
    targets = {}
    dlls = collections.Counter()
    for dll, name, slot in pe.imports():
        dlls[dll.lower()] += 1
        if any(k in name for k in ("CNAni", "CNAnimation", "CNFrame")):
            targets[slot] = (dll, name)
    print("imported dlls:", dict(dlls.most_common(12)))
    print(f"\nanimation-related imports: {len(targets)}")
    for slot, (dll, name) in list(targets.items())[:30]:
        print(f"   {slot:#010x}  {dll}:{name}")

    # scan .text for FF 15 <slot>
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    text = [(nm, va, vs, rp, rs) for nm, va, vs, rp, rs in pe.S if nm in (".text", "nsn", "nsnB") or True]
    hits = collections.defaultdict(list)
    want = set(targets)
    for nm, sva, vs, rp, rs in pe.S:
        if not (rs and vs):
            continue
        buf = pe.d[rp:rp + rs]
        base_va = pe.base + sva
        for i in range(len(buf) - 6):
            if buf[i] == 0xFF and buf[i + 1] == 0x15:
                slot = struct.unpack_from("<I", buf, i + 2)[0]
                if slot in want:
                    hits[slot].append(base_va + i)
    print("\ncall sites (call dword ptr [iat]):")
    for slot, sites in sorted(hits.items(), key=lambda kv: -len(kv[1])):
        dll, name = targets[slot]
        print(f"   {name}  ({len(sites)} sites)")
        for s in sites[:8]:
            print(f"       {s:#010x}")
    if not hits:
        print("   none found")


main()
