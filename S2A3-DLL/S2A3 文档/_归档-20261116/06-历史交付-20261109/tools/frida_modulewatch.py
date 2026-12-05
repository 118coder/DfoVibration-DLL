"""Watch which modules the client loads over time, to find when nengine appears."""
import os, sys, time, json

import frida

CLI = r"<USERPROFILE>\Desktop\DNF一键包\client"
EXE = os.path.join(CLI, "DNF_unpacked.exe")
ARGS = "99?127.0.0.1?7005?1?1?01?1?0?0?0?0?1?9n2b1c8r3w8y?0?0?19847"

SCRIPT = r"""
var seen = {};
var t0 = Date.now();
setInterval(function () {
  var list = Process.enumerateModules();
  for (var i = 0; i < list.length; i++) {
    var n = list[i].name;
    if (!seen[n]) {
      seen[n] = 1;
      send({ kind: 'load', name: n, base: list[i].base.toString(),
             t: Math.round((Date.now() - t0) / 100) / 10 });
    }
  }
}, 250);
"""


def main():
    dev = frida.get_local_device()
    pid = dev.spawn([EXE] + ARGS.split("?"), cwd=CLI)
    print("pid", pid)
    sess = dev.attach(pid)
    sc = sess.create_script(SCRIPT)
    ev = []

    def on_msg(m, d):
        if m.get("type") != "send":
            return
        p = m["payload"]
        ev.append(p)
        print(f"  t+{p['t']:>5}s  {p['name']}")

    sc.on("message", on_msg)
    sc.load()
    dev.resume(pid)
    dur = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    time.sleep(dur)
    try:
        dev.kill(pid)
    except Exception:
        pass
    names = [e["name"] for e in ev]
    print(f"\ntotal modules seen: {len(names)}")
    print("nengine loaded:", any('nengine' in n.lower() for n in names))
    print("rs.dll loaded:", any(n.lower() == 'rs.dll' for n in names))
    print("d3d/ddraw:", [n for n in names if 'd3d' in n.lower() or 'ddraw' in n.lower()])


main()
