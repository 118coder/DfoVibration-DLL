# -*- coding: utf-8 -*-
"""打击感/hit stop 课题字符串扫描：
1) 枚举 exe 内全部 [xxx] 技能脚本标签（[shake screen] 同族）
2) stop/pause/freeze/hold/slow 等关键词字符串
3) 与 shake 相关的字符串全量（对照）
"""
import re, sys
import pefile
PATH = sys.argv[1] if len(sys.argv) > 1 else r"E:\DOF LX\DfoVibration_OLD_40JP\work\ida\ARAD.exe"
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

print("### 1) 全部 [tag] 样式字符串（ASCII）")
seen = {}
for m in re.finditer(rb"\[[a-zA-Z][a-zA-Z0-9 _/]{2,40}\]", data):
    va = off2va(m.start())
    if va is None: continue
    s = m.group().decode('latin1')
    seen.setdefault(s, []).append(va)
for s, vas in sorted(seen.items()):
    print("  %-46r  x%d  first @ %08X" % (s, len(vas), vas[0]))

print()
print("### 2) stop/pause/freeze/hold/slow/wait 关键词字符串（len>=5）")
KW = re.compile(rb"(?i)(\bstop\b|\bpause\b|freez|frozen|\bhold\b|\bslow\b|hitstop|hit.?stop|stopframe|stop frame)")
seen2 = {}
for m in re.finditer(rb"[\x20-\x7e]{5,}", data):
    s = m.group()
    if KW.search(s):
        va = off2va(m.start())
        if va is None: continue
        seen2.setdefault(s, []).append(va)
for s, vas in sorted(seen2.items()):
    print("  %-60r  x%d  first @ %08X" % (s[:60], len(vas), vas[0]))

print()
print("### 3) shake/hit/crit 相关字符串（对照组，应含已知 [shake screen]）")
KW3 = re.compile(rb"(?i)(shake|crit|hit\s|hit$|\bhit\b)")
seen3 = {}
for m in re.finditer(rb"[\x20-\x7e]{5,}", data):
    s = m.group()
    if KW3.search(s):
        va = off2va(m.start())
        if va is None: continue
        seen3.setdefault(s, []).append(va)
for s, vas in sorted(seen3.items()):
    print("  %-60r  x%d  first @ %08X" % (s[:60], len(vas), vas[0]))
