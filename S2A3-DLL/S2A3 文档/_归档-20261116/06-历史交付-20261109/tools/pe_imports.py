"""Parse the import table of a PE and locate `call dword ptr [IAT]` sites.

For the VMProtect-unpacked DNF image the section names are gone, so the import
directory is the reliable anchor: it tells us the IAT slot of every imported
function, and a raw `FF 15 <slot>` scan then finds every call site.
"""
from __future__ import annotations
import os, struct, sys, collections

sys.path.insert(0, __file__.rsplit("\\", 1)[0])
from pe_disasm import PE

PATH = os.environ.get(
    "PE_TARGET",
    r"<USERPROFILE>\Desktop\DNF一键包\client\DNF_unpacked.exe")


def imports(pe):
    """Return {iat_va: 'dll!func'}."""
    d = pe.data
    e_lfanew = struct.unpack_from("<I", d, 0x3C)[0]
    coff = e_lfanew + 4
    opt = coff + 20
    opt_size = struct.unpack_from("<H", d, coff + 16)[0]
    magic = struct.unpack_from("<H", d, opt)[0]
    dd = opt + (96 if magic == 0x10B else 112)
    imp_rva, imp_size = struct.unpack_from("<II", d, dd + 8)
    out = {}
    if not imp_rva:
        return out
    off = pe.rva_to_off(imp_rva)
    if off is None:
        return out
    idx = 0
    while True:
        desc = d[off + idx * 20: off + idx * 20 + 20]
        if len(desc) < 20:
            break
        oft, ts, fc, name_rva, ft = struct.unpack("<IIIII", desc)
        if not name_rva:
            break
        n_off = pe.rva_to_off(name_rva)
        name = d[n_off:d.index(b"\0", n_off)].decode("latin1") if n_off else "?"
        thunk = oft or ft
        t_off = pe.rva_to_off(thunk)
        i = 0
        while t_off is not None:
            ent = struct.unpack_from("<I", d, t_off + i * 4)[0]
            if ent == 0:
                break
            if not (ent & 0x80000000):
                fn_off = pe.rva_to_off(ent)
                if fn_off:
                    fn = d[fn_off + 2: d.index(b"\0", fn_off + 2)].decode("latin1")
                else:
                    fn = f"ord{ent}"
                out[pe.image_base + ft + i * 4] = f"{name}!{fn}"
            i += 1
        idx += 1
    return out


def call_sites(pe, iat_va):
    pat = b"\xff\x15" + struct.pack("<I", iat_va)
    out = []
    for name, sva, ssize, rawptr, rawsize in pe.sections:
        blob = pe.data[rawptr:rawptr + rawsize]
        i = 0
        while True:
            j = blob.find(pat, i)
            if j < 0:
                break
            out.append(pe.image_base + sva + j)
            i = j + 1
    return out


def main():
    pe = PE(PATH)
    table = imports(pe)
    print(f"imports: {len(table)}")
    dlls = collections.Counter(v.split("!")[0] for v in table.values())
    print("dlls:", dict(dlls.most_common(20)))

    want = [k for k, v in table.items()
            if any(s in v.lower() for s in ("readfile", "createfile", "fread",
                                            "fopen", "setfilepointer", "getfilesize"))]
    print(f"\nfile-api slots: {len(want)}")
    for slot in want:
        sites = call_sites(pe, slot)
        print(f"  {table[slot]:<45} IAT 0x{slot:08X}  call sites {len(sites)}"
              f"  {[hex(x) for x in sites[:6]]}")


if __name__ == "__main__":
    main()
