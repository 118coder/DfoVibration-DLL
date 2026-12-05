"""Capture the PVF cipher's inputs/outputs at 0xe691e0 and derive the key.

That function is the one that touched the index buffer (fault PC 0xe69218).
We snapshot the first 16 bytes on entry and on leave; if the buffer is
transformed in place, K = ROL32(C0, 6) XOR P0 falls out directly.
"""
import os, sys, time, json, struct

import frida

CLI = r"<USERPROFILE>\Desktop\DNF一键包\client"
EXE = os.path.join(CLI, "DNF_unpacked.exe")
ARGS = "99?127.0.0.1?7005?1?1?01?1?0?0?0?0?1?9n2b1c8r3w8y?0?0?19847"
OUT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\cipher_calls"
TARGET_RVA = 0xe691e0 - 0x400000      # second cipher function (handled the index)
GLOBAL_RVA = 0x1abb1ac - 0x400000

SCRIPT = r"""
var TARGET = null, GLOBAL = null;
function mod() {
  return Process.enumerateModules().filter(function (x) {
    return /^DNF_unpacked\.exe$/i.test(x.name);
  })[0];
}
function setup() {
  var m = mod(); if (!m) return false;
  TARGET = m.base.add(%d);
  GLOBAL = m.base.add(%d);
  send({ kind: 'setup', base: m.base.toString(), target: TARGET.toString(),
         global: GLOBAL.toString(), key: GLOBAL.readU32() });
  return true;
}
setup();

var calls = 0, maxCalls = 60;
Interceptor.attach(TARGET, {
  onEnter: function (args) {
    this.ebp = this.context.ebp;
    this.eax = this.context.eax;
    this.ecx = this.context.ecx;
    try {
      this.len = this.ebp.add(0x10).readU32();
      this.buf = this.ebp.add(0xc).readPointer();
    } catch (e) { this.len = 0; this.buf = null; }
    if (this.buf && this.len > 0x100000 && calls < maxCalls) {
      this.interesting = true; calls++;
      try { this.head = this.buf.readByteArray(16); } catch (e) { this.head = null; }
      send({ kind: 'enter', eax: this.eax.toString(), ecx: this.ecx.toString(),
             buf: this.buf.toString(), len: this.len,
             global: GLOBAL.readU32(),
             head: this.head ? Array.from(new Uint8Array(this.head)) : null });
    }
  },
  onLeave: function (retval) {
    if (!this.interesting) return;
    var after = null;
    try { after = this.buf.readByteArray(16); } catch (e) {}
    send({ kind: 'leave', ret: retval.toString(),
           head: after ? Array.from(new Uint8Array(after)) : null });
  }
});
"""


def rol32(x, n):
    x &= 0xFFFFFFFF
    return ((x << n) | (x >> (32 - n))) & 0xFFFFFFFF


def main():
    os.makedirs(OUT, exist_ok=True)
    dev = frida.get_local_device()
    pid = dev.spawn([EXE] + ARGS.split("?"), cwd=CLI)
    print("pid", pid)
    sess = dev.attach(pid)
    sc = sess.create_script(SCRIPT % (TARGET_RVA, GLOBAL_RVA))
    ev = []

    def on_msg(m, d):
        if m.get("type") != "send":
            print("  [msg]", str(m)[:200]); return
        p = m["payload"]
        ev.append(p)
        k = p.get("kind")
        if k == "setup":
            print("base", p["base"], "target", p["target"], "global", p["global"],
                  "key@global", hex(p["key"]))
        elif k == "enter":
            print(f"  ENTER eax={p['eax']} ecx={p['ecx']} len={p['len']:,} "
                  f"global={p['global']:#x} buf={p['buf']}")
            print("        head:", bytes(p["head"]).hex(" ") if p["head"] else None)
        elif k == "leave":
            print("        ret =", p["ret"], " after:",
                  bytes(p["head"]).hex(" ") if p["head"] else None)

    sc.on("message", on_msg)
    sc.load()
    dev.resume(pid)
    time.sleep(10)
    try:
        dev.kill(pid)
    except Exception:
        pass

    with open(os.path.join(OUT, "calls.json"), "w", encoding="utf-8") as f:
        json.dump(ev, f, indent=1)

    # derive K from first enter/leave pair
    ent = next((e for e in ev if e.get("kind") == "enter"), None)
    lv = next((e for e in ev if e.get("kind") == "leave"), None)
    if ent and lv and ent.get("head") and lv.get("head"):
        c = bytes(ent["head"]); p = bytes(lv["head"])
        c0 = struct.unpack_from("<I", c, 0)[0]
        p0 = struct.unpack_from("<I", p, 0)[0]
        k_known = rol32(c0, 6) ^ p0
        seed = int(ent["ecx"], 16) & 0xFFFFFFFF
        eax = int(ent["eax"], 16) & 0xFFFFFFFF
        g = ent["global"] & 0xFFFFFFFF
        print("\n--- derive ---")
        print(f"  C0={c0:#010x}  P0={p0:#010x}  K={k_known:#010x}")
        print(f"  ecx={seed:#010x}  eax={eax:#010x}  global={g:#010x}")
        for name, v in (("ecx^g", seed ^ g), ("~ecx^g", (~seed & 0xFFFFFFFF) ^ g),
                        ("eax^g", eax ^ g), ("~eax^g", (~eax & 0xFFFFFFFF) ^ g)):
            print(f"  {name:8} = {v:#010x}   match={v == k_known}")
    print("saved")


main()
