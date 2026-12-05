"""Correct fault probe: report the ACCESSED address (d.memory), not d.address.

Last run printed address == pc because for an access violation d.address is the
faulting instruction.  The memory operand is in d.memory.  This version tells us
(1) whether the fault really hit the PVF buffer, and (2) the exact instruction
that first touches it -- which may well be native code.
"""
import os, sys, time, json

import frida

CLI = r"<USERPROFILE>\Desktop\DNF一键包\client"
EXE = os.path.join(CLI, "DNF_unpacked.exe")
ARGS = "99?127.0.0.1?7005?1?1?01?1?0?0?0?0?1?9n2b1c8r3w8y?0?0?19847"
OUT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\faultprobe2"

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
var armed = [];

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
      st.pos += got;
      if (got > (1 << 20)) {
        var tag = got > (100 << 20) ? 'data' : 'index';
        try {
          // Protect a page *inside* the buffer.  Protecting the page that holds
          // buf itself also disables the tail of the preceding allocation, which
          // faults first and gives a false positive.
          var probeAt = this.buf.add(0x100000).and(ptr('0xfffff000'));
          Memory.protect(probeAt, 4096, '---');
          armed.push({ page: probeAt, buf: this.buf, tag: tag, size: got });
          send({ kind: 'armed', tag: tag, buf: this.buf.toString(),
                 probe: probeAt.toString(), probeOff: probeAt.sub(this.buf).toString(),
                 size: got });
        } catch (e) { send({ kind: 'arm_fail', msg: String(e) }); }
      }
    }
  });
}

Process.setExceptionHandler(function (d) {
  try {
    var pc = d.context.pc;
    var mem = null;
    try { mem = d.memory ? d.memory.address : null; } catch (e) {}
    var tag = 'other', idx = -1;
    if (mem) {
      var memPage = mem.and(ptr('0xfffff000'));
      for (var i = 0; i < armed.length; i++) {
        if (memPage.equals(armed[i].page)) { tag = armed[i].tag; idx = i; break; }
      }
    }
    send({ kind: 'fault', type: d.type, pc: pc.toString(),
           mem: mem ? mem.toString() : null, tag: tag,
           offInBuf: (idx >= 0) ? mem.sub(armed[idx].buf).toString() : null,
           insn: Instruction.parse(pc).toString() });
    if (idx >= 0) {
      Memory.protect(armed[idx].page, 4096, 'rw-');
      armed.splice(idx, 1);
      return true;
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
    ev = []

    def on_msg(m, d):
        if m.get("type") != "send":
            print("  [msg]", str(m)[:160]); return
        p = m["payload"]
        ev.append(p)
        print("  ", {k: v for k, v in p.items() if k != "kind"})

    sc.on("message", on_msg)
    sc.load()
    dev.resume(pid)
    time.sleep(12)
    with open(os.path.join(OUT, "faults.json"), "w", encoding="utf-8") as f:
        json.dump(ev, f, indent=1)
    try:
        dev.kill(pid)
    except Exception:
        pass
    print("saved")


main()
