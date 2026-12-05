"""Catch .ani buffers at free time, when they still hold plaintext.

Hooking the allocator cannot work: the block is allocated *before* the PVF layer
decrypts into it, so at RtlAllocateHeap return the bytes are still ciphertext.
At RtlFreeHeap the block still holds the decrypted .ani, so validating there
finds exactly the buffers we want -- and the free's caller is the resource layer
that owns them.

Usage: frida_ani_free.py <pid> [seconds]
"""
import frida, json, sys, time

pid = int(sys.argv[1])
seconds = float(sys.argv[2]) if len(sys.argv) > 2 else 45.0

session = frida.attach(pid)
msgs = []

src = r"""
var ntdll = Process.getModuleByName('ntdll.dll');
var freeFn = ntdll.findExportByName('RtlFreeHeap');
var hits = [];
var checked = 0;
Interceptor.attach(freeFn, {
  onEnter: function (args) {
    var p = args[2];
    if (p.isNull() || hits.length > 80) return;
    checked++;
    var ver, pad, plen;
    try {
      ver = p.readU16(); pad = p.add(2).readU16(); plen = p.add(4).readU32();
    } catch (e) { return; }
    if (ver < 1 || ver > 0x40) return;
    if (pad > 0x40) return;
    if (plen < 3 || plen > 400) return;
    var path = '';
    try { path = p.add(8).readUtf8String(plen); } catch (e) { return; }
    if (!/\.(img|ani)$/i.test(path)) return;
    hits.push({ ptr: p.toString(), ver: ver, pathLen: plen,
                path: path, caller: this.returnAddress.toString() });
    send({ kind: 'ani', hit: hits[hits.length - 1] });
  }
});
send({ kind: 'armed', freeFn: freeFn.toString() });
"""

sc = session.create_script(src)
sc.on("message", lambda m, d: msgs.append(m))
sc.load()

armed = [m for m in msgs if m.get("payload", {}).get("kind") == "armed"]
print("armed:", bool(armed), armed[0]["payload"]["freeFn"] if armed else "")

deadline = time.time() + seconds
while time.time() < deadline:
    time.sleep(1.0)

session.detach()
hits = [m["payload"]["hit"] for m in msgs if m.get("payload", {}).get("kind") == "ani"]
print(f".ani/.img buffers observed at free: {len(hits)}")
for h in hits[:25]:
    print(f"  ver={h['ver']} len={h['pathLen']:>3} path={h['path']!r} caller={h['caller']}")
callers = {}
for h in hits:
    callers[h["caller"]] = callers.get(h["caller"], 0) + 1
print("distinct free-callers:")
for c, n in sorted(callers.items(), key=lambda kv: -kv[1])[:8]:
    print(f"  {c}  x{n}")
