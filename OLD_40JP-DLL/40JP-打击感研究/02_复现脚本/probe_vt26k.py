import struct
pe = open("E:/Game/Arad40/ARAD.exe","rb").read()
def rd(va):
    off = va - 0x400000
    if 0x1000 <= off < len(pe): return struct.unpack_from("<I", pe, off)[0]
    return None
for nm, off in [("vt+476", 0x6CC7CC+476), ("vt+472", 0x6CC7CC+472), ("creature vt+160", 0x6CB000+160), ("creature vt+164", 0x6CB000+164)]:
    v = rd(off)
    print(nm, hex(v) if v else None)
# 全虚表区找 +160/+164 都指向 493D00/498B70 的表
for base in range(0x6CB000, 0x6CE000, 4):
    pass
