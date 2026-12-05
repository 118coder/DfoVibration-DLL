"""Dump the client's PVF index and data buffers, then diff them against the file.

The read watch showed the client slurps the whole PVF: a 17 MB index read and a
154 MB data read.  If it decrypts those buffers in place, the difference from the
on-disk bytes is the plaintext -- and that is the codec's output.
"""
import os, sys, time, json

import frida

CLI = r"<USERPROFILE>\Desktop\DNF一键包\client"
EXE = os.path.join(CLI, "DNF_unpacked.exe")
ARGS = "99?127.0.0.1?7005?1?1?01?1?0?0?0?0?1?9n2b1c8r3w8y?0?0?19847"
OUT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\pvf_buffers"

SCRIPT = r"""
function ex(n) {
  try { return Module.getGlobalExportByName(n); } catch (e) {}
  try { return Module.findGlobalExportByName(n); } catch (e) {}
  try { return Module.findExportByName('kernel32.dll', n); } catch (e) {}
  return null;
}
function w(p) { try { return p.readUtf16String(); } catch (e) { return null; } }
function a(p) { try { return p.readAnsiString(); } catch (e) { return null; } }
var handles = {};

function hookCreate(name, conv) {
  var fn = ex(name); if (!fn) return;
  Interceptor.attach(fn, {
    onEnter: function (args) { this.__p = conv(args[0]); },
    onLeave: function (retval) {
      var h = retval.toInt32();
      if (h !== -1 && this.__p) handles[h] = { path: this.__p, pos: 0 };
    }
  });
}
function hookRead(name) {
  var fn = ex(name); if (!fn) return;
  Interceptor.attach(fn, {
    onEnter: function (args) {
      this.h = args[0].toInt32(); this.buf = args[1];
      this.size = args[2].toInt32(); this.nptr = args[3];
    },
    onLeave: function () {
      var st = handles[this.h];
      if (!st || !/\.pvf$/i.test(st.path)) return;
      var got = 0; try { got = this.nptr.readU32(); } catch (e) {}
      send({ kind: 'read', pos: st.pos, size: got, buf: this.buf.toString() });
      st.pos += got;
    }
  });
}
hookCreate('CreateFileW', w);
hookCreate('CreateFileA', a);
hookRead('ReadFile');
send({ ready: true });
rpc.exports = {
  read: function (addr, len) { return ptr(addr).readByteArray(len); }
};
"""


def main():
    os.makedirs(OUT, exist_ok=True)
    dev = frida.get_local_device()
    pid = dev.spawn([EXE] + ARGS.split("?"), cwd=CLI)
    print("pid", pid)
    session = dev.attach(pid)
    sc = session.create_script(SCRIPT)
    reads = []

    def on_msg(m, data):
        if m.get("type") == "send" and m["payload"].get("kind") == "read":
            reads.append(m["payload"])
            p = m["payload"]
            print(f"  read pos={p['pos']:>12,} size={p['size']:>12,} buf={p['buf']}")

    sc.on("message", on_msg)
    sc.load()
    dev.resume(pid)
    time.sleep(6.0)
    print(f"\nreads: {len(reads)}")
    if not reads:
        print("no pvf reads seen"); return

    # biggest two reads = index and data
    big = sorted(reads, key=lambda r: -r["size"])[:2]
    for i, r in enumerate(big):
        addr = int(r["buf"], 16)
        size = r["size"]
        name = "index.bin" if i == 1 else "data.bin"
        path = os.path.join(OUT, name)
        print(f"dumping {name}: {addr:#x} size={size:,}")
        written = 0
        CH = 4 << 20
        with open(path, "wb") as f:
            while written < size:
                n = min(CH, size - written)
                try:
                    buf = sc.exports_sync.read(addr + written, n)
                except Exception as e:
                    print("  read failed at", written, e); break
                if not buf:
                    break
                f.write(buf)
                written += len(buf)
        print(f"  wrote {written:,} -> {path}")
        r["file"] = name
        r["written"] = written
    with open(os.path.join(OUT, "reads.json"), "w", encoding="utf-8") as f:
        json.dump(reads, f, indent=1)
    try:
        dev.kill(pid)
    except Exception:
        pass
    print("done")


main()
