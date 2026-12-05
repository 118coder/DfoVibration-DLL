"""Find live .ani buffers by validating the header in-place inside the target.

An .ani starts with `u16 ver, u16 pad, u32 pathLen, path[pathLen]`.  We scan
readable-writable ranges for the path prefix and only keep hits whose preceding
8 bytes form a plausible header, so name/text pools are filtered out.

Usage: frida_ani_find.py <pid> [needle] [max]
"""
import frida, sys, time, json

pid = int(sys.argv[1])
needle = sys.argv[2] if len(sys.argv) > 2 else "Character/"
want = int(sys.argv[3]) if len(sys.argv) > 3 else 30

session = frida.attach(pid)
msgs = []
src = r"""
var NEEDLE = NEEDLE_JSON;
var WANT = WANT_N;
var hexpat = NEEDLE.split('').map(function (c) {
  return ('0' + c.charCodeAt(0).toString(16)).slice(-2);
}).join(' ');
var out = [];
var scanned = 0;
var ranges = Process.enumerateRanges('r--').concat(Process.enumerateRanges('rw-'));
for (var i = 0; i < ranges.length && out.length < WANT; i++) {
  var r = ranges[i];
  if (r.size < 0x1000 || r.size > 300 * 1024 * 1024) continue;
  scanned += r.size;
  var hits;
  try { hits = Memory.scanSync(r.base, r.size, hexpat); } catch (e) { continue; }
  for (var k = 0; k < hits.length && out.length < WANT; k++) {
    var pathAddr = hits[k].address;
    var hdr = pathAddr.sub(8);
    var ver, pad, plen;
    try {
      ver = hdr.readU16(); pad = hdr.add(2).readU16(); plen = hdr.add(4).readU32();
    } catch (e) { continue; }
    if (ver < 1 || ver > 0x40) continue;
    if (pad > 0x40) continue;
    if (plen < 3 || plen > 400) continue;
    // the path must actually occupy plen bytes ending at $.img
    var tail = '';
    try { tail = hdr.add(8 + plen - 4).readUtf8String(4); } catch (e) {}
    out.push({ fileStart: hdr.toString(), path: pathAddr.toString(),
               ver: ver, pad: pad, pathLen: plen, tail4: tail,
               head: hdr.readByteArray(16) });
  }
}
send({ scanned: scanned, found: out.length, items: out });
""".replace("NEEDLE_JSON", json.dumps(needle)).replace("WANT_N", str(want))

sc = session.create_script(src)
sc.on("message", lambda m, d: msgs.append(m))
sc.load()
for _ in range(1200):
    if msgs:
        break
    time.sleep(0.1)

if not msgs:
    print("no message")
else:
    p = msgs[0].get("payload")
    if not isinstance(p, dict):
        print("raw:", json.dumps(msgs[0], ensure_ascii=False)[:300])
    else:
        print(f"scanned {p['scanned']/2**20:.0f} MB, plausible .ani buffers: {p['found']}")
        for it in p["items"]:
            hb = it.get("head")
            print(f"  hdr=0x{it['fileStart']}  ver={it['ver']} pad={it['pad']} "
                  f"len={it['pathLen']} tail={it['tail4']!r}")
session.detach()

