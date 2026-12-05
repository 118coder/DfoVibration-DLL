import frida, sys, time, struct
pid = int(sys.argv[1]); addr = int(sys.argv[2], 16)
session = frida.attach(pid)
res = {}
def on_msg(m, d): res['m'] = m
src = """
var a = ptr('%d');
send(Array.from(new Uint8Array(a.sub(0x30).readByteArray(0xa0))));
""" % addr
sc = session.create_script(src); sc.on('message', on_msg); sc.load()
for _ in range(100):
    if 'm' in res: break
    time.sleep(0.05)
b = bytes(res['m']['payload'])
print('dump around 0x%08X (addr-0x30 .. +0x70):' % addr)
for i in range(0, len(b), 16):
    print(f'  {i-0x30:+04d}  {b[i:i+16].hex(" ")}  {"".join(chr(c) if 32<=c<127 else "." for c in b[i:i+16])}')
# 找 pathLen 形态：u16 ver<=0x40, u16 pad, u32 pathLen
for off in range(0, len(b)-8):
    ver, pad = struct.unpack_from('<HH', b, off)
    if 1 <= ver <= 0x40 and pad <= 8:
        plen = struct.unpack_from('<I', b, off+4)[0]
        if 3 <= plen <= 400 and off+8+plen <= len(b):
            seg = b[off+8:off+8+plen]
            if all(32 <= c < 127 for c in seg):
                print(f'  *** .ani header at offset {off-0x30:+d}: ver={ver} pad={pad} pathLen={plen} path={seg.decode()!r}')
session.detach()
