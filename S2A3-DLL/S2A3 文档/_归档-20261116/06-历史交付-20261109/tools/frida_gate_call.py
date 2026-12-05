"""Independently reproduce the gate verdict by calling 0xE87AF0 from Frida.

The gate lives in VMP-generated heap code, so it cannot be disassembled, but it
can be *called*.  Stub (cdecl, takes opcode as its only argument):

    55                push ebp
    8B EC             mov  ebp, esp
    8B 45 08          mov  eax, [ebp+8]        ; opcode
    8B 0D 7C CA AB 01 mov  ecx, [0x001ABCA7C]  ; global object
    50                push eax
    B8 F0 7A E8 00    mov  eax, 0x00E87AF0
    FF D0             call eax                 ; callee ends with `ret 4`
    5D                pop  ebp
    C3                ret

The callee itself does `mov ecx,[ecx+0xC]`, so ecx must receive the *global*
object, not the impl object (otherwise every opcode returns 0).

Usage: frida_gate_call.py <pid> [op ...]
"""
import frida, sys, time, json

pid = int(sys.argv[1])
ops = [int(x, 0) for x in sys.argv[2:]] or [0, 1, 2, 3, 8, 13, 28, 40, 108, 382, 383, 384]

STUB = "55 8B EC 8B 45 08 8B 0D 7C CA AB 01 50 B8 F0 7A E8 00 FF D0 5D C3"

session = frida.attach(pid)
msgs = []
src = r"""
var ops = OPS;
var code = Memory.alloc(64);
var bytes = STUBHEX.split(' ').map(function (h) { return parseInt(h, 16); });
Memory.patchCode(code, bytes.length, function (p) {
  var b = new Uint8Array(bytes);
  p.writeByteArray(Array.from(b));
});
var fn = new NativeFunction(code, 'int', ['int']);
var out = {};
ops.forEach(function (op) {
  try { out[op] = fn(op); } catch (e) { out[op] = 'EXC:' + e; }
});
send(out);
""".replace("OPS", json.dumps(ops)).replace("STUBHEX", json.dumps(STUB))

sc = session.create_script(src)
sc.on("message", lambda m, d: msgs.append(m))
sc.load()
for _ in range(120):
    if msgs:
        break
    time.sleep(0.1)

if not msgs:
    print("no message")
else:
    m = msgs[0]
    print("raw:", json.dumps(m, ensure_ascii=False)[:400])
    p = m.get("payload")
    if isinstance(p, dict):
        for k, v in p.items():
            print(f"  op {k:>4} -> {v}")
        BLK = [2, 3, 4, 9, 13, 14, 15, 19, 21, 27, 28, 29, 31, 32, 33, 34, 35, 37, 38, 40,
               65, 76, 83, 85, 127]
        hit = [o for o in BLK if o in ops and p.get(str(o)) == 0]
        probed = [o for o in BLK if o in ops]
        print(f"\nblacklist entries probed: {probed}")
        print(f"of those returning 0   : {hit}")
session.detach()

