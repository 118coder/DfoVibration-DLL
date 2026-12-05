# -*- coding: utf-8 -*-
"""由 RTTI 类名反解 vftable：name -> type_info -> COL -> vftable -> 方法表。"""
import struct, sys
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

def rd_dword(va):
    o = va2off(va)
    return struct.unpack_from('<I', data, o)[0] if o is not None else None

def find_dword_refs(value):
    """在可写数据段里找等于 value 的 dword 的 VA。"""
    pat = struct.pack('<I', value)
    out = []
    for nm, sva, vs, pr, rs in secs:
        if nm not in ('.rdata', '.data', '.data1'):
            continue
        blob = data[pr:pr + rs]
        st = 0
        while True:
            k = blob.find(pat, st)
            if k < 0: break
            st = k + 1
            out.append(ib + sva + k)
    return out

def resolve(vt_name_va, label):
    print("=" * 72)
    print("### %s  name_string@%08X" % (label, vt_name_va))
    tis = [v - 8 for v in find_dword_refs(vt_name_va)]
    print("   type_info 候选:", ["%08X" % t for t in tis[:5]])
    for ti in tis:
        cols = [v - 12 for v in find_dword_refs(ti)]
        for col in cols[:3]:
            print("   ti=%08X COL=%08X sig=%08X td=%08X chd=%08X" % (
                ti, col, rd_dword(col), rd_dword(col + 12), rd_dword(col + 16)))
            vts = [v + 4 for v in find_dword_refs(col)]
            for vt in vts[:2]:
                print("   vftable %08X 方法表:" % vt)
                for k in range(0, 28):
                    fn = rd_dword(vt + 4 * k)
                    if not fn or not (0x401000 <= fn < 0x9FC000):
                        break
                    print("      [%2d] %08X" % (k, fn))

resolve(0x77F9B4, "Camera")
resolve(0x793F2C, "CNWindShaker")
