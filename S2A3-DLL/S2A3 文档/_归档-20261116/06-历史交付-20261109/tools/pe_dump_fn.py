"""Dump one function from df_game_r.exe: span, strings, calls, and disassembly.

Usage: _dump_fn.py 0x140274A30 [max_insns]
"""
import struct
import sys

import capstone

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

EXE = r"<USERPROFILE>\Desktop\台服windows服务端\neople\game\df_game_r.exe"
MAP = r"<USERPROFILE>\Desktop\台服windows服务端\neople\game\df_game_r.map"

want = int(sys.argv[1], 16) if len(sys.argv) > 1 else 0x140274A30
limit = int(sys.argv[2]) if len(sys.argv) > 2 else 120

d = open(EXE, "rb").read()
e = struct.unpack_from("<I", d, 0x3C)[0]
nsec = struct.unpack_from("<H", d, e + 6)[0]
opt_size = struct.unpack_from("<H", d, e + 20)[0]
opt = e + 24
base = struct.unpack_from("<Q", d, opt + 24)[0]
sec = opt + opt_size
secs = []
for i in range(nsec):
    o = sec + i * 40
    nm = d[o:o + 8].rstrip(b"\0").decode("latin1")
    vs, va, rs, rp = struct.unpack_from("<IIII", d, o + 8)
    secs.append((nm, va, vs, rp, rs))


def va_to_off(va):
    rva = va - base
    for nm, sva, svs, srp, srs in secs:
        if sva <= rva < sva + srs:
            return srp + (rva - sva)
    return None


# span from .pdata
pd = [s for s in secs if s[0] == ".pdata"][0]
pd_raw = d[pd[3]:pd[3] + pd[4]]
begin = end = None
for i in range(len(pd_raw) // 12):
    b, en, _u = struct.unpack_from("<III", pd_raw, i * 12)
    if base + b == want:
        begin, end = base + b, base + en
        break
if begin is None:
    print(f"{want:#x} 不在 .pdata 里")
    sys.exit(1)
print(f"函数 {want:#x}  span=0x{end-begin:X} ({end-begin} B)")

# nearest map symbol (map addresses are off, but names hint at the obj)
txt = open(MAP, encoding="utf-8", errors="replace").read()

off = va_to_off(begin)
code = d[off:off + (end - begin)]
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
md.detail = True

strs = []
calls = []
lines = []
for ins in md.disasm(code, begin):
    if len(lines) < limit:
        lines.append(f"  {ins.address:016X}  {ins.bytes.hex():<20} {ins.mnemonic} {ins.op_str}")
    if ins.mnemonic == "call" and ins.op_str.startswith("0x"):
        calls.append(int(ins.op_str, 16))
    for op in ins.operands:
        if op.type == capstone.x86.X86_OP_MEM and op.mem.base == capstone.x86.X86_REG_RIP:
            tgt = ins.address + ins.size + op.mem.disp
            to = va_to_off(tgt)
            if to is not None:
                raw = d[to:to + 64]
                s = raw.split(b"\0")[0]
                if 4 <= len(s) <= 60 and all(32 <= c < 127 for c in s):
                    strs.append((ins.address, s.decode("ascii")))

print("\n引用到的字符串:")
seen = set()
for at, s in strs:
    if s in seen:
        continue
    seen.add(s)
    print(f"  {at:016X}  {s!r}")

print(f"\n调用的函数（去重，{len(set(calls))} 个）:")
for c in sorted(set(calls))[:20]:
    print(f"  0x{c:016X}")

print(f"\n前 {limit} 条指令:")
print("\n".join(lines))
