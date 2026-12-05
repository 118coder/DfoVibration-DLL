"""Catch .ani loads during the client's own boot flow.

The client never keeps raw .ani bytes resident (1,147 MB scanned with a
character on screen: zero buffers), so the only window is the moment of load.
This attaches an RtlAllocateHeap hook and simply waits while the client runs its
normal login -> character -> town flow.

Usage: frida_ani_boot.py <pid> [seconds]
"""
import frida, json, sys, time

pid = int(sys.argv[1])
seconds = float(sys.argv[2]) if len(sys.argv) > 2 else 60.0

session = frida.attach(pid)
msgs = []

src = r"""
var ntdll = Process.getModuleByName('ntdll.dll');
var alloc = ntdll.findExportByName('RtlAllocateHeap');
var hits = [];
var seen = 0;
Interceptor.attach(alloc, {
  onEnter: function (args) { this.size = args[2].toUInt32(); },
  onLeave: function (ret) {
    if (ret.isNull() || hits.length > 60) return;
    seen++;
    var ver, pad, plen;
    try {
      ver = ret.readU16(); pad = ret.add(2).readU16(); plen = ret.add(4).readU32();
    } catch (e) { return; }
    if (ver < 1 || ver > 0x40) return;
    if (pad > 0x40) return;
    if (plen < 3 || plen > 400) return;
    var tail = '';
    try { tail = ret.add(8 + plen - 4).readUtf8String(4); } catch (e) { return; }
    if (tail !== '.img') return;
    hits.push({ ptr: ret.toString(), size: this.size, ver: ver,
                pathLen: plen, caller: this.returnAddress.toString() });
    send({ kind: 'ani', hit: hits[hits.length - 1] });
  }
});
send({ kind: 'armed', alloc: alloc.toString() });
"""

sc = session.create_script(src)
sc.on("message", lambda m, d: msgs.append(m))
sc.load()

armed = [m for m in msgs if m.get("payload", {}).get("kind") == "armed"]
print("armed:", bool(armed), armed[0]["payload"]["alloc"] if armed else "")

deadline = time.time() + seconds
while time.time() < deadline:
    time.sleep(1.0)

session.detach()
hits = [m["payload"]["hit"] for m in msgs if m.get("payload", {}).get("kind") == "ani"]
print(f".ani allocations: {len(hits)}")
callers = {}
for h in hits:
    callers.setdefault(h["caller"], 0)
    callers[h["caller"]] += 1
for h in hits[:20]:
    print(f"  ptr={h['ptr']} size={h['size']} ver={h['ver']} pathLen={h['pathLen']} caller={h['caller']}")
print("distinct callers:")
for c, n in sorted(callers.items(), key=lambda kv: -kv[1]):
    print(f"  {c}  x{n}")
