"""Locate the PVF parser/decoder by faulting on first access.

After the client reads the PVF index (or the data region) we remove read access
from the buffer's first page.  The next instruction that touches it raises an
access violation; Process.setExceptionHandler reports that PC, which is inside
the code that parses/decodes the PVF.  We restore access and let the client
continue.
"""
import os, sys, time, json

import frida

CLI = r"<USERPROFILE>\Desktop\DNF一键包\client"
EXE = os.path.join(CLI, "DNF_unpacked.exe")
ARGS = "99?127.0.0.1?7005?1?1?01?1?0?0?0?0?1?9n2b1c8r3w8y?0?0?19847"
OUT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\faultprobe"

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
var armed = [];      // [{base, size, tag}]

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
      if (got > (1 << 20)) {
        var tag = got > (100 << 20) ? 'data' : 'index';
        try {
          Memory.protect(this.buf, 4096, '---');
          armed.push({ base: this.buf, tag: tag, size: got });
          send({ kind: 'armed', tag: tag, buf: this.buf.toString(), size: got });
        } catch (e) { send({ kind: 'arm_fail', msg: String(e) }); }
      }
    }
  });
}

Process.setExceptionHandler(function (d) {
  try {
    var pc = d.context.pc;
    var addr = d.address;
    var hit = null, idx = -1;
    for (var i = 0; i < armed.length; i++) {
      var lo = armed[i].base, hi = armed[i].base.add(armed[i].size);
      if (addr.compare(lo) >= 0 && addr.compare(hi) < 0) { hit = armed[i]; idx = i; break; }
    }
    send({ kind: 'fault', pc: pc.toString(), addr: addr.toString(),
           tag: hit ? hit.tag : 'other',
           base: hit ? hit.base.toString() : null,
           insn: Instruction.parse(pc).toString() });
    if (hit) {
      Memory.protect(hit.base, 4096, 'rw-');
      armed.splice(idx, 1);
      return true;             // handled: retry after restoring access
    }
  } catch (e) { send({ kind: 'handler_err', msg: String(e) }); }
  return false;
});

hookCreate('CreateFileW', w);
hookCreate('CreateFileA', a);
hookRead('ReadFile');
send({ ready: true });
"""


def main():
    os.makedirs(OUT, exist_ok=True)
    dev = frida.get_local_device()
    pid = dev.spawn([EXE] + ARGS.split("?"), cwd=CLI)
    print("pid", pid)
    sess = dev.attach(pid)
    sc = sess.create_script(SCRIPT)
    events = []

    def on_msg(m, d):
        if m.get("type") != "send":
            print("  [msg]", str(m)[:160]); return
        p = m["payload"]
        k = p.get("kind")
        if k in ("read", "armed", "fault", "arm_fail", "handler_err"):
            events.append(p)
            print("  ", {kk: vv for kk, vv in p.items() if kk != "kind"})

    sc.on("message", on_msg)
    sc.load()
    dev.resume(pid)
    time.sleep(12)
    with open(os.path.join(OUT, "faults.json"), "w", encoding="utf-8") as f:
        json.dump(events, f, indent=1)
    try:
        dev.kill(pid)
    except Exception:
        pass
    print("\nsaved", os.path.join(OUT, "faults.json"))


main()
