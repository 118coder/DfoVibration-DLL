"""Measure where the PVF parse/decode actually executes.

Stalker-follows the thread that finishes the index read and classifies every
executed basic block by section: ordinary code vs .tvmp (the VMProtect VM area).
If decode is native, nearly all blocks land in the normal sections.
"""
import os, sys, time, json, collections

import frida

CLI = r"<USERPROFILE>\Desktop\DNF一键包\client"
EXE = os.path.join(CLI, "DNF_unpacked.exe")
ARGS = "99?127.0.0.1?7005?1?1?01?1?0?0?0?0?1?9n2b1c8r3w8y?0?0?19847"
OUT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\stalker"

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

// ranges of interest (base is fixed for this image; ASLR of a PE keeps RVA layout)
var TVMP = { lo: null, hi: null };
function setTvmp() {
  var m = Process.enumerateModules().filter(function (x) { return /^DNF_unpacked\.exe$/i.test(x.name); })[0];
  if (!m) return false;
  TVMP.lo = m.base.add(0x1a06000);
  TVMP.hi = m.base.add(0x2285000);
  send({ kind: 'tvmp', lo: TVMP.lo.toString(), hi: TVMP.hi.toString() });
  return true;
}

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

var traced = false;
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
      send({ kind: 'read', pos: st.pos - got, size: got });
      if (!traced && got > (1 << 20)) {
        traced = true;
        setTvmp();
        var tid = Process.getCurrentThreadId();
        send({ kind: 'follow', tid: tid, afterRead: st.pos - got, size: got });
        Stalker.follow(tid, {
          events: { exec: true },
          onReceive: function (events) {
            var parsed = Stalker.parse(events, { annotate: false, stringify: false });
            var addrs = [];
            for (var i = 0; i < parsed.length; i++) {
              var e = parsed[i];
              // exec event: [type, location]
              if (e[0] === 'exec') addrs.push(e[1].toString());
            }
            if (addrs.length) send({ kind: 'blocks', n: addrs.length, a: addrs });
          }
        });
        setTimeout(function () {
          try { Stalker.unfollow(tid); Stalker.flush(); } catch (e) {}
          send({ kind: 'unfollow' });
        }, 250);
      }
    }
  });
}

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
    counts = collections.Counter()
    blocks = []
    tvmp = [None, None]
    info = []

    def on_msg(m, d):
        if m.get("type") != "send":
            print("  [msg]", str(m)[:200]); return
        p = m["payload"]
        k = p.get("kind")
        if k == "tvmp":
            tvmp[0] = int(p["lo"], 16); tvmp[1] = int(p["hi"], 16)
            print("tvmp range:", p["lo"], p["hi"])
        elif k in ("read", "follow", "unfollow"):
            info.append(p); print("  ", p)
        elif k == "blocks":
            blocks.extend(int(x, 16) for x in p["a"])

    sc.on("message", on_msg)
    sc.load()
    dev.resume(pid)
    time.sleep(8)
    try:
        dev.kill(pid)
    except Exception:
        pass

    print(f"\nexecuted blocks recorded: {len(blocks):,}")
    if tvmp[0] and blocks:
        lo, hi = tvmp
        in_vm = sum(1 for a in blocks if lo <= a < hi)
        print(f"  in .tvmp (VM area): {in_vm:,}  ({in_vm/len(blocks):.2%})")
        print(f"  elsewhere        : {len(blocks)-in_vm:,}")
        # histogram of hot addresses
        hot = collections.Counter(blocks).most_common(12)
        print("  hottest blocks:")
        for a, n in hot:
            tag = "TVMP" if lo <= a < hi else "code"
            print(f"     {a:#010x} x{n:<6} {tag}")
    with open(os.path.join(OUT, "blocks.json"), "w") as f:
        json.dump({"tvmp": tvmp, "n": len(blocks), "samples": blocks[:200000]}, f)
    print("saved")


main()
