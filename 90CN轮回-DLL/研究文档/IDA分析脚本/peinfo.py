# -*- coding: utf-8 -*-
"""PE 分析工具：导出表 / 导入表 / 节区信息"""
import sys, struct, os

def read_cstr(data, off):
    end = data.find(b'\x00', off)
    return data[off:end] if end != -1 else b''

def pe_info(path):
    print("=" * 70)
    print("FILE:", path)
    with open(path, 'rb') as f:
        data = f.read()
    if data[:2] != b'MZ':
        print("  not PE"); return
    pe_off = struct.unpack('<I', data[0x3c:0x40])[0]
    sig = data[pe_off:pe_off+4]
    if sig != b'PE\x00\x00':
        print("  bad PE sig"); return
    machine, nsect = struct.unpack('<HH', data[pe_off+4:pe_off+8])
    opt_size = struct.unpack('<H', data[pe_off+20:pe_off+22])[0]
    opt_off = pe_off + 24
    magic = struct.unpack('<H', data[opt_off:opt_off+2])[0]
    if magic == 0x10b:
        bits = 32
        num_rva_sz = struct.unpack('<I', data[opt_off+92:opt_off+96])[0]
        dd_off = opt_off + 96
    else:
        bits = 64
        num_rva_sz = struct.unpack('<I', data[opt_off+108:opt_off+112])[0]
        dd_off = opt_off + 112
    print("  Machine: 0x%04X (%s), bits=%d, sections=%d" % (machine, "x86" if machine==0x14c else "x64", bits, nsect))

    def get_dd(idx):
        if idx < num_rva_sz:
            rva, sz = struct.unpack('<II', data[dd_off+idx*8:dd_off+idx*8+8])
            return rva, sz
        return 0, 0

    sect_off = opt_off + opt_size
    sections = []
    for i in range(nsect):
        s = sect_off + i * 40
        name = data[s:s+8].rstrip(b'\x00').decode('ascii', 'replace')
        vsize, vaddr = struct.unpack('<II', data[s+8:s+16])
        rsize, raddr = struct.unpack('<II', data[s+16:s+24])
        sections.append((name, vaddr, vsize, raddr, rsize))
    def rva2off(rva):
        for name, vaddr, vsize, raddr, rsize in sections:
            if vaddr <= rva < vaddr + max(vsize, rsize):
                return raddr + (rva - vaddr)
        return None

    # Exports
    er, esz = get_dd(0)
    if er:
        off = rva2off(er)
        n_names = struct.unpack('<I', data[off+24:off+28])[0]
        names_rva = struct.unpack('<I', data[off+32:off+36])[0]
        ords_rva = struct.unpack('<I', data[off+36:off+40])[0]
        funcs_rva = struct.unpack('<I', data[off+28:off+32])[0]
        noff = rva2off(names_rva); ooff = rva2off(ords_rva); foff = rva2off(funcs_rva)
        print("  [Exports] %d names" % n_names)
        for i in range(min(n_names, 200)):
            name_rva = struct.unpack('<I', data[noff+i*4:noff+i*4+4])[0]
            name = read_cstr(data, rva2off(name_rva)).decode('ascii', 'replace')
            ord_ = struct.unpack('<H', data[ooff+i*2:ooff+i*2+2])[0]
            frva = struct.unpack('<I', data[foff+(ord_-1)*4:foff+(ord_-1)*4+4])[0]
            print("      ord=%3d rva=0x%08X %s" % (ord_, frva, name))
    else:
        print("  [Exports] none")

    # Imports
    ir, isz = get_dd(1)
    if ir:
        off = rva2off(ir)
        print("  [Imports]")
        while True:
            oft = struct.unpack('<I', data[off:off+4])[0]
            name_rva = struct.unpack('<I', data[off+12:off+16])[0]
            if name_rva == 0:
                break
            dll = read_cstr(data, rva2off(name_rva)).decode('ascii', 'replace')
            funcs = []
            thunk = rva2off(oft) if bits == 32 else rva2off(oft)
            print("      %s" % dll)
            off += 20
    else:
        print("  [Imports] none")

for p in sys.argv[1:]:
    pe_info(p)
