"""Minimal Frida probe: can we spawn DNF.exe and keep it alive?

Spawns suspended, attaches, resumes, then reports module state and whether the
process survives. Everything is killed at the end.
"""
import sys, time, json

import frida

ROOT = r"E:\BaiduNetdiskDownload\70S2A3-5.382客户端\地下城与勇士"
EXE = ROOT + r"\DNF.exe"

def main():
    dev = frida.get_local_device()
    print("device:", dev, "frida", frida.__version__)

    # is it already running?
    for p in dev.enumerate_processes():
        if "DNF" in p.name:
            print("already running:", p.pid, p.name)

    print("spawning", EXE)
    pid = dev.spawn([EXE], cwd=ROOT)
    print("spawned pid", pid)

    session = dev.attach(pid)
    script = session.create_script(r"""
    rpc.exports = {
      info: function () {
        var m = Process.enumerateModules();
        var main = null;
        for (var i = 0; i < m.length; i++) if (/^DNF\.exe$/i.test(m[i].name)) main = m[i];
        var out = { count: m.length, names: m.slice(0, 12).map(function (x) { return x.name; }) };
        if (main) {
          out.main = { name: main.name, base: main.base.toString(), size: main.size };
          out.protection = main.enumerateRanges('---').slice(0, 8).map(function (r) {
            return r.base.toString() + ' ' + r.size + ' ' + r.protection;
          });
        }
        out.arch = Process.arch;
        out.ptrSize = Process.pointerSize;
        return out;
      }
    };
    """)
    script.on("message", lambda m, d: print("  [msg]", m))
    script.load()
    print("script loaded")

    dev.resume(pid)
    print("resumed")
    for t in (1, 2, 4):
        time.sleep(t if t == 1 else 1)
        try:
            info = script.exports_sync.info()
            print(f"  after ~{t}s:", json.dumps(info)[:600])
        except Exception as e:
            print(f"  after ~{t}s: RPC failed: {e}")
            break

    # did it survive?
    alive = any(p.pid == pid for p in dev.enumerate_processes())
    print("alive:", alive)
    try:
        dev.kill(pid)
        print("killed")
    except Exception as e:
        print("kill failed:", e)

if __name__ == "__main__":
    main()
