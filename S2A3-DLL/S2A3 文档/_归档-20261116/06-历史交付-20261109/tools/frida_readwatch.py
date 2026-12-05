"""Hook the unpacked client's file I/O to pair PVF ciphertext with decoded text.

DNF_unpacked.exe has no manifest requirement and no anti-cheat driver loads, so
Frida can attach cleanly.  We log every read of Script.pvf (handle -> path,
sequential offset, size, first bytes) so the decode step can be located and a
ciphertext/plaintext pair recovered.
"""
import os, sys, time, json, collections

import frida

CLI = r"<USERPROFILE>\Desktop\DNF一键包\client"
EXE = os.path.join(CLI, "DNF_unpacked.exe")
ARGS = "99?127.0.0.1?7005?1?1?01?1?0?0?0?0?1?9n2b1c8r3w8y?0?0?19847"
OUT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\readwatch"

SCRIPT = r"""
function ex(n) {
  try { return Module.getGlobalExportByName(n); } catch (e) {}
  try { return Module.findGlobalExportByName(n); } catch (e) {}
  try { return Module.findExportByName('kernel32.dll', n); } catch (e) {}
  return null;
}
function w(p) { try { return p.readUtf16String(); } catch (e) { return null; } }
function a(p) { try { return p.readAnsiString(); } catch (e) { return null; } }

var handles = {};      // handle value -> {path, pos}
var serial = 0;

function hookCreate(name, conv) {
  var fn = ex(name); if (!fn) return name + ':missing';
  Interceptor.attach(fn, {
    onLeave: function (retval) {
      try {
        var h = retval.toInt32();
        var path = this.__p;
        if (h !== -1 && path) handles[h] = { path: path, pos: 0 };
      } catch (e) {}
    },
    onEnter: function (args) { this.__p = conv(args[0]); }
  });
  return name + ':ok';
}

function hookRead(name) {
  var fn = ex(name); if (!fn) return name + ':missing';
  Interceptor.attach(fn, {
    onEnter: function (args) {
      this.h = args[0].toInt32();
      this.buf = args[1];
      this.size = args[2].toInt32();
      this.nptr = args[3];
    },
    onLeave: function (retval) {
      try {
        var st = handles[this.h];
        if (!st) return;
        if (!/\.pvf$/i.test(st.path)) return;
        var got = 0;
        try { got = this.nptr.readU32(); } catch (e) {}
        var head = '';
        try { head = hexdump(this.buf, { length: Math.min(32, got), header: false, ansi: false }); } catch (e) {}
        send({ kind: 'read', path: st.path, pos: st.pos, size: got,
               buf: this.buf.toString(), head: head });
        st.pos += got;
      } catch (e) { send({ kind: 'err', msg: String(e) }); }
    }
  });
  return name + ':ok';
}

var st = [];
st.push(hookCreate('CreateFileW', w));
st.push(hookCreate('CreateFileA', a));
st.push(hookRead('ReadFile'));
send({ install: st });
"""


def main():
    os.makedirs(OUT, exist_ok=True)
    dev = frida.get_local_device()
    print("spawning", EXE)
    pid = dev.spawn([EXE] + ARGS.split("?"), cwd=CLI)
    print("pid", pid, "args:", ARGS)
    session = dev.attach(pid)
    script = session.create_script(SCRIPT)
    reads = []

    def on_msg(m, data):
        if m.get("type") != "send":
            print("  [msg]", str(m)[:200]); return
        p = m["payload"]
        if "install" in p:
            print("hooks:", p["install"]); return
        if p.get("kind") == "read":
            reads.append(p)
            print(f"  read pos={p['pos']:>10,} size={p['size']:>9,} buf={p['buf']}")

    script.on("message", on_msg)
    script.load()
    dev.resume(pid)
    t0 = time.time()
    while time.time() - t0 < 20:
        time.sleep(0.5)
        if not any(p.pid == pid for p in dev.enumerate_processes()):
            print(f"exited at t+{time.time()-t0:.1f}s"); break

    print(f"\ntotal pvf reads: {len(reads)}")
    if reads:
        tot = sum(r["size"] for r in reads)
        print(f"total bytes read: {tot:,}")
        print("pattern (first 20):", [(r["pos"], r["size"]) for r in reads[:20]])
    with open(os.path.join(OUT, "reads.json"), "w", encoding="utf-8") as f:
        json.dump(reads[:2000], f, indent=1)
    try:
        dev.kill(pid)
    except Exception:
        pass
    print("done")


main()
