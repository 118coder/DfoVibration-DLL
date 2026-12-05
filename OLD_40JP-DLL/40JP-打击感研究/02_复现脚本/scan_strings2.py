# -*- coding: utf-8 -*-
"""字符串扫描：伤害数字/字体/资源名相关。"""
import re, sys
import pefile
PATH = sys.argv[1] if len(sys.argv) > 1 else r"<GAME_DIR>"
data = open(PATH, 'rb').read()
pe = pefile.PE(data=data, fast_load=True)
ib = pe.OPTIONAL_HEADER.ImageBase
secs = [(s.Name.rstrip(b'\x00').decode('latin1'), s.VirtualAddress, s.Misc_VirtualSize,
         s.PointerToRawData, s.SizeOfRawData) for s in pe.sections]
def off2va(off):
    for nm, sva, vs, pr, rs in secs:
        if pr <= off < pr + rs:
            return ib + sva + (off - pr)
    return None
def va2off(va):
    rva = va - ib
    for nm, sva, vs, pr, rs in secs:
        if sva <= rva < sva + max(vs, rs):
            return pr + (rva - sva)
    return None

print("### 定点字节 0x6CAF00..0x6CB120")
o = va2off(0x6CAF00)
b = data[o:o+0x220]
for k in range(0, len(b), 16):
    print("  %08X  %s  %s" % (0x6CAF00+k, b[k:k+16].hex(' '),
          ''.join(chr(x) if 32<=x<127 else '.' for x in b[k:k+16])))

print()
print("### 关键字串搜索 (ASCII, len>=4)")
KW = re.compile(rb"(?i)(number|damage|digit|font|shak|camera|hurt|hit|dmg)")
seen = set()
count = 0
for m in re.finditer(rb"[\x20-\x7e]{4,}", data):
    s = m.group()
    if KW.search(s):
        va = off2va(m.start())
        if va is None: continue
        key = s
        if key in seen: continue
        seen.add(key)
        nm = next((x[0] for x in secs if x[3] <= m.start() < x[3]+x[4]), '?')
        print("  %08X %-8s %r" % (va, nm, s[:70]))
        count += 1
        if count > 120: break
