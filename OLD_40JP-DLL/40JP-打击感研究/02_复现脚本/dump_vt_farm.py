# -*- coding: utf-8 -*-
"""纯 Python 直读 ARAD.exe：鉴定 sub_4E82B0/sub_4D5170 的 ~94 处 .rdata 引用是什么表。
1. 在各引用点前后 dump 24 dwords，判断是否虚表（连续 .text 指针）
2. 统计 0x6CBCA0 一带的表边界与相邻槽位
3. 扫 .text 中 E9 跳转到 0x4D71B0 的 thunk 数量（判定子类是否经 thunk 继承 hit master）
"""
import struct
import pefile

PATH = r"<GAME_DIR>"
data = open(PATH, 'rb').read()
pe = pefile.PE(data=data, fast_load=True)
ib = pe.OPTIONAL_HEADER.ImageBase
secs = [(s.Name.rstrip(b'\x00').decode('latin1'), s.VirtualAddress, s.Misc_VirtualSize,
         s.PointerToRawData, s.SizeOfRawData) for s in pe.sections]

def va2off(va):
    rva = va - ib
    for nm, sva, vs, pr, rs in secs:
        if sva <= rva < sva + max(vs, rs):
            return pr + (rva - sva)
    return None

def rd(va, n=24):
    o = va2off(va)
    if o is None:
        return []
    return list(struct.unpack_from('<%dI' % n, data, o))

def is_text(v):
    return 0x401000 <= v < 0x6C1000

print("### 1. 引用点上下文 dump（判断表型）")
for va in (0x6CBCA0, 0x6CBD94, 0x6CC1D8, 0x6CC708, 0x6CC9A8, 0x6D1164):
    dws = rd(va - 0x20, 24)
    print("  --- around %08X ---" % va)
    for i, v in enumerate(dws):
        a = va - 0x20 + i * 4
        tag = ''
        if is_text(v):
            tag = 'TEXT'
        elif 0x6C0000 <= v < 0x7A0000:
            tag = 'DATA'
        print("    %08X: %08X %s%s" % (a, v, tag, '  <-- 目标' if a == va else ''))

print()
print("### 2. 表边界探测：0x6CBC80..0x6CBE00 连续文本指针段")
o = va2off(0x6CBC60)
vals = struct.unpack_from('<96I', data, o)
run = 0
for i, v in enumerate(vals):
    if is_text(v):
        run += 1
    else:
        if run:
            print("    run %2d..%2d (len %d) 结束于 %08X" % (i - run, i - 1, run, 0x6CBC60 + i * 4))
        run = 0

print()
print("### 3. .text 中 E9 jmp 0x4D71B0 / jmp 0x4E82B0 thunk 扫描")
for target in (0x4D71B0, 0x4E82B0, 0x4D5170):
    cnt = 0
    sites = []
    for nm, sva, vs, pr, rs in secs:
        if nm != '.text':
            continue
        base = ib + sva
        blob = data[pr:pr + rs]
        k = 0
        while True:
            k = blob.find(b'\xE9', k)
            if k < 0 or k + 5 > len(blob):
                break
            rel = struct.unpack_from('<i', blob, k + 1)[0]
            if base + k + 5 + rel == target:
                cnt += 1
                sites.append(base + k)
            k += 1
    print("    jmp %08X: %d 个 thunk, 首5: %s" % (target, cnt, ','.join('%08X' % x for x in sites[:5])))
