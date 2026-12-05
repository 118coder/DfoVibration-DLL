"""Capture everything needed to reimplement the PVF cipher.

At 0xe691e0 the function signature (after prologue ebp) is
    [ebp+0x0c] = buffer, [ebp+0x10] = length
and the two 32-bit keys arrive in eax and ecx.  On entry esp still points at the
return address, so the stack args are esp+8 / esp+0xc.

We snapshot 256 bytes of the buffer before and after the first big call, plus the
256-entry table at 0x1abb270 and the global at 0x1abb1ac.
"""
import os, sys, time, json

import frida

CLI = r"<USERPROFILE>\Desktop\DNF一键包\client"
EXE = os.path.join(CLI, "DNF_unpacked.exe")
ARGS = "99?127.0.0.1?7005?1?1?01?1?0?0?0?0?1?9n2b1c8r3w8y?0?0?19847"
OUT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\cipher_spec"
TARGET_RVA = 0xe691e0 - 0x400000
TABLE_RVA = 0x1abb270 - 0x400000
GLOBAL_RVA = 0x1abb1ac - 0x400000
SNAP = 256

SCRIPT = r"""
var m = Process.enumerateModules().filter(function (x) {
  return /^DNF_unpacked\.exe$/i.test(x.name);
})[0];
var TARGET = m.base.add(%d);
var TABLE = m.base.add(%d);
var GLOBAL = m.base.add(%d);
send({ kind: 'setup', base: m.base.toString() });

var done = false;
Interceptor.attach(TARGET, {
  onEnter: function (args) {
    if (done) return;
    var esp = this.context.esp;
    var buf = esp.add(8).readPointer();
    var len = esp.add(0xc).readU32();
    if (len < 0x100000) return;                 // only the big buffers
    done = true;
    this.buf = buf; this.len = len;
    this.eax = this.context.eax;
    this.ecx = this.context.ecx;
    this.before = buf.readByteArray(%d);
    send({ kind: 'enter', eax: this.eax.toString(), ecx: this.ecx.toString(),
           buf: buf.toString(), len: len,
           global: GLOBAL.readU32(),
           table: Array.from(new Uint8Array(TABLE.readByteArray(1024))),
           data: Array.from(new Uint8Array(this.before)) });
  },
  onLeave: function (retval) {
    if (!this.buf) return;
    var after = null;
    try { after = this.buf.readByteArray(%d); } catch (e) {}
    send({ kind: 'leave', ret: retval.toString(),
           data: after ? Array.from(new Uint8Array(after)) : null });
    this.buf = null;
  }
});
"""


def main():
    os.makedirs(OUT, exist_ok=True)
    dev = frida.get_local_device()
    pid = dev.spawn([EXE] + ARGS.split("?"), cwd=CLI)
    print("pid", pid)
    sess = dev.attach(pid)
    sc = sess.create_script(SCRIPT % (TARGET_RVA, TABLE_RVA, GLOBAL_RVA, SNAP, SNAP))
    got = {}

    def on_msg(m, d):
        if m.get("type") != "send":
            print("  [msg]", str(m)[:200]); return
        p = m["payload"]
        k = p.get("kind")
        if k == "setup":
            print("base", p["base"])
            return
        print(f"  {k}:", {x: p[x] for x in ("eax", "ecx", "buf", "len", "global", "ret")
                          if x in p})
        got[k] = p

    sc.on("message", on_msg)
    sc.load()
    dev.resume(pid)
    time.sleep(10)
    try:
        dev.kill(pid)
    except Exception:
        pass

    if "enter" in got:
        with open(os.path.join(OUT, "spec.json"), "w") as f:
            json.dump(got["enter"], f)
        if got.get("leave", {}).get("data"):
            with open(os.path.join(OUT, "pair.json"), "w") as f:
                json.dump(got["leave"], f)
        print("\nsaved spec.json / pair.json")
        print("table nonzero:", sum(1 for x in got["enter"]["table"] if x))
    else:
        print("\nno big call captured")


main()
