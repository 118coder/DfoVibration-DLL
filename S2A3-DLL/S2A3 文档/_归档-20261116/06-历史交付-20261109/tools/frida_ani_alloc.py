"""Catch the moment an .ani file is decrypted/parsed.

The client does not keep raw .ani buffers around (a 476 MB scan of rw- memory
found none), so we intercept the allocation instead: hook RtlAllocateHeap and
check the first bytes of every new block for a valid .ani header.  When one
matches we get the buffer address *and* the allocating caller.

Input is driven from the same script (right-clicks make the character walk,
which loads new animations).

Usage: frida_ani_alloc.py <pid> [seconds]
"""
import ctypes
import ctypes.wintypes as wt
import frida, json, sys, time

pid = int(sys.argv[1])
seconds = float(sys.argv[2]) if len(sys.argv) > 2 else 8.0

session = frida.attach(pid)
msgs = []

src = r"""
var ntdll = Process.getModuleByName('ntdll.dll');
var alloc = ntdll.findExportByName('RtlAllocateHeap');
var hits = [];
Interceptor.attach(alloc, {
  onEnter: function (args) { this.size = args[2].toUInt32(); },
  onLeave: function (ret) {
    if (ret.isNull() || hits.length > 40) return;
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
    hits.push({ ptr: ret.toString(), size: this.size, ver: ver, pad: pad,
                pathLen: plen, caller: this.returnAddress.toString() });
    send({ kind: 'ani-alloc', hit: hits[hits.length - 1] });
  }
});
send({ kind: 'armed', alloc: alloc.toString() });
"""

sc = session.create_script(src)
sc.on("message", lambda m, d: msgs.append(m))
sc.load()
time.sleep(0.8)

# drive input: right-clicks make the character walk / change animation
u32 = ctypes.WinDLL("user32", use_last_error=True)


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", ctypes.c_long), ("dy", ctypes.c_long),
                ("mouseData", wt.DWORD), ("dwFlags", wt.DWORD),
                ("time", wt.DWORD), ("dwExtraInfo", ctypes.c_void_p)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wt.DWORD), ("mi", MOUSEINPUT)]


def rclick(x, y):
    u32.SetCursorPos(x, y)
    arr = (INPUT * 2)()
    arr[0].type = 0
    arr[0].mi.dwFlags = 0x0008
    arr[1].type = 0
    arr[1].mi.dwFlags = 0x0010
    u32.SendInput(2, arr, ctypes.sizeof(INPUT))


deadline = time.time() + seconds
spots = [(300, 300), (360, 330), (250, 260), (400, 200), (200, 380)]
i = 0
while time.time() < deadline:
    rclick(*spots[i % len(spots)])
    i += 1
    time.sleep(0.6)

time.sleep(0.5)
session.detach()

kinds = [m.get("payload", {}).get("kind") for m in msgs]
print(f"messages: {len(msgs)}  kinds={set(kinds)}")
hits = [m["payload"]["hit"] for m in msgs
        if m.get("payload", {}).get("kind") == "ani-alloc"]
print(f".ani allocations caught: {len(hits)}")
seen = set()
for h in hits:
    k = (h["caller"], h["ver"], h["pathLen"])
    print(f"  ptr={h['ptr']} size={h['size']} ver={h['ver']} pathLen={h['pathLen']} caller={h['caller']}")
    seen.add(h["caller"])
print("distinct allocating callers:", len(seen))
for c in sorted(seen):
    print("  ", c)
