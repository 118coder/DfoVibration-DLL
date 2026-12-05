# -*- coding: utf-8 -*-
"""解析 minidump 的模块表与异常流。"""
import struct, sys, os

for path in sys.argv[1:]:
    d = open(path, 'rb').read()
    print("=" * 72)
    print(path, "size", len(d))
    if d[:4] != b'MDMP':
        print("  非 minidump sig=%r" % d[:4]); continue
    nstreams, = struct.unpack_from('<I', d, 8)
    dir_off, = struct.unpack_from('<I', d, 12)
    print("  streams", nstreams)
    for i in range(nstreams):
        stype, dsize, rva = struct.unpack_from('<III', d, dir_off + 12 * i)
        if stype == 4:
            nmods, = struct.unpack_from('<I', d, rva)
            print("  模块数: %d" % nmods)
            for k in range(nmods):
                off = rva + 4 + 108 * k
                base, = struct.unpack_from('<Q', d, off)
                size, = struct.unpack_from('<I', d, off + 8)
                ts, = struct.unpack_from('<I', d, off + 12)
                name_rva, = struct.unpack_from('<I', d, off + 20)
                ln, = struct.unpack_from('<I', d, name_rva)
                nm = d[name_rva + 4:name_rva + 4 + ln].decode('utf-16-le', errors='replace')
                print("     %08X-%08X ts=%08X  %s" % (base & 0xFFFFFFFF, (base & 0xFFFFFFFF) + size, ts, nm))
        elif stype == 6:
            tid, = struct.unpack_from('<I', d, rva)
            code, = struct.unpack_from('<I', d, rva + 8)
            addr, = struct.unpack_from('<Q', d, rva + 8 + 16)
            print("  异常: code=0x%08X addr=0x%08X tid=%d" % (code, addr, tid))
