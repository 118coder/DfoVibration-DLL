# -*- coding: utf-8 -*-
"""PE 侦察：识别 40JP 客户端本体 / 位数 / 保护壳 / 段表 / 导入表。"""
import sys, os, hashlib, math
import pefile

def entropy(data):
    if not data:
        return 0.0
    freq = [0]*256
    for b in data:
        freq[b] += 1
    e = 0.0
    n = len(data)
    for f in freq:
        if f:
            p = f/n
            e -= p*math.log2(p)
    return e

TARGETS = sys.argv[1:]
for path in TARGETS:
    print("="*100)
    print("FILE:", path, "size=", os.path.getsize(path))
    try:
        with open(path, 'rb') as fh:
            md5 = hashlib.md5(fh.read()).hexdigest()
        print("md5:", md5)
        pe = pefile.PE(path, fast_load=True)
        pe.parse_data_directories()
    except Exception as e:
        print("  !! not a PE or parse error:", e)
        continue
    print("machine: 0x%04X (%s)" % (pe.FILE_HEADER.Machine,
          {0x14c:'i386', 0x8664:'amd64'}.get(pe.FILE_HEADER.Machine, '?')))
    print("timestamp:", pe.FILE_HEADER.TimeDateStamp, "chars:0x%04X" % pe.FILE_HEADER.Characteristics)
    print("ImageBase: 0x%08X  EntryPoint(RVA): 0x%08X" % (pe.OPTIONAL_HEADER.ImageBase, pe.OPTIONAL_HEADER.AddressOfEntryPoint))
    print("Subsystem:", pe.OPTIONAL_HEADER.Subsystem, "(2=GUI,3=CUI)")
    print("sections:")
    for s in pe.sections:
        nm = s.Name.rstrip(b'\x00').decode('latin1')
        data = s.get_data()
        print("  %-10s VA=0x%08X VS=%9d RAW=%9d ent=%.2f fl=0x%08X" % (nm, s.VirtualAddress, s.Misc_VirtualSize, s.SizeOfRawData, entropy(data), s.Characteristics))
    # imports
    try:
        print("imports:")
        for entry in pe.DIRECTORY_ENTRY_IMPORT:
            dll = entry.dll.decode('latin1')
            names = []
            for imp in entry.imports:
                if imp.name:
                    names.append(imp.name.decode('latin1'))
                else:
                    names.append("ord#%s" % imp.ordinal)
            print("  %-20s n=%3d  %s" % (dll, len(names), ", ".join(names[:25])))
    except Exception as e:
        print("  imports: none/err", e)
    # exports
    try:
        exps = [e.name.decode('latin1') if e.name else 'ord#%s'%e.ordinal for e in pe.DIRECTORY_ENTRY_EXPORT.symbols]
        print("exports n=%d: %s" % (len(exps), ", ".join(exps[:40])))
    except Exception:
        pass
    pe.close()
