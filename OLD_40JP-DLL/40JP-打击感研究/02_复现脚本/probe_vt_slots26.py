import struct
pe = open("E:/Game/Arad40/ARAD.exe","rb").read()
def slot(off):
    v = struct.unpack_from("<I", pe, off - 0x400000 + 0x1000)[0]  # .text/.rdata 均在文件内
    return v
for name,off in [("vt+976",0x6CC7CC+976),("vt+980",0x6CC7CC+980),("vt+984",0x6CC7CC+984)]:
    print(name, hex(slot(off)))
