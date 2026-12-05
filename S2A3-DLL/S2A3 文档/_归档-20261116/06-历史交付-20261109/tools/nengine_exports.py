"""Dump nengine.dll's export table (real C++ mangled names) and filter interesting ones."""
import os, struct, re

ROOT = r"E:\BaiduNetdiskDownload\70S2A3-5.382客户端\地下城与勇士"
P = os.path.join(ROOT, "nengine.dll")
d = open(P, "rb").read()

e_lfanew = struct.unpack_from("<I", d, 0x3C)[0]
coff = e_lfanew + 4
opt = coff + 20
optsz = struct.unpack_from("<H", d, coff + 16)[0]
magic = struct.unpack_from("<H", d, opt)[0]
pe32p = magic == 0x20B
base = struct.unpack_from("<Q" if pe32p else "<I", d, opt + 24 if pe32p else opt + 28)[0]
ndd_off = opt + (108 if pe32p else 92)
ddoff = opt + (112 if pe32p else 96)
ndd = struct.unpack_from("<I", d, ndd_off)[0]
dirs = [struct.unpack_from("<II", d, ddoff + 8 * i) for i in range(ndd)]

nsec = struct.unpack_from("<H", d, coff + 2)[0]
sec = opt + optsz
sections = []
for i in range(nsec):
    o = sec + i * 40
    nm = d[o:o+8].rstrip(b"\0").decode("latin1")
    vs, va, rs, rp = struct.unpack_from("<IIII", d, o + 8)
    sections.append((nm, va, vs, rp, rs))

def r2o(rva):
    for nm, va, vs, rp, rs in sections:
        if va <= rva < va + max(vs, rs):
            return rp + (rva - va)
    return None

exp_rva, exp_size = dirs[0]
print(f"export dir rva={exp_rva:#x} size={exp_size:#x}")
o = r2o(exp_rva)
if o is None:
    o = exp_rva
_name_rva, _base, n_funcs, n_names = struct.unpack_from("<IIII", d, o + 0x0C)
a_funcs, a_names, a_ords = struct.unpack_from("<III", d, o + 0x1C)
print(f"dll_name_rva={_name_rva:#x} functions={n_funcs} names={n_names}")

funcs = []
name_off = r2o(a_names)
ord_off = r2o(a_ords)
addr_off = r2o(a_funcs)
names = []
for i in range(n_names):
    nr = struct.unpack_from("<I", d, name_off + 4 * i)[0]
    no = r2o(nr)
    end = d.index(b"\0", no)
    names.append((d[no:end].decode("latin1"), struct.unpack_from("<H", d, ord_off + 2 * i)[0]))
for i in range(n_funcs):
    fr = struct.unpack_from("<I", d, addr_off + 4 * i)[0]
    funcs.append(fr)

print(f"named exports: {len(names)}")
print("\n--- exports whose name mentions script/string/pack/file/crypt/compress ---")
KEY = ("Script", "script", "String", "Pack", "File", "Crypt", "crypt", "Compress", "compress",
       "Load", "Save", "Decrypt", "Parse", "Token", "Table", "Tree")
hits = [(n, o_) for n, o_ in names if any(k in n for k in KEY)]
print(f"matched: {len(hits)}")
for n, ordv in sorted(hits)[:200]:
    va = base + funcs[ordv] if ordv < len(funcs) else 0
    print(f"  {funcs[ordv]:#08x} va={va:#010x}  {n}")

with open(os.path.join(os.path.dirname(__file__), "..", "out", "nengine_exports.txt"), "w", encoding="utf-8") as f:
    for n, ordv in names:
        f.write(f"{funcs[ordv]:#010x}\t{n}\n")
print("\nall exports written to out/nengine_exports.txt")
