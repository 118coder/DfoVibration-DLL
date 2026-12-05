"""Diagnose why the Frida memory read fails: try several chunk sizes and print errors."""
import os, sys, time, traceback

import frida

ROOT = r"E:\BaiduNetdiskDownload\70S2A3-5.382客户端\地下城与勇士"
EXE = os.path.join(ROOT, "DNF.exe")
MANIFEST = os.path.join(ROOT, "DNF.exe.manifest")
BAK = MANIFEST + ".bak"

ASINV = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<assembly xmlns="urn:schemas-microsoft-com:asm.v1" manifestVersion="1.0">
<assemblyIdentity name="TENCENT GAME" processorArchitecture="x86" version="1.0.0.0" type="win32"/>
<description>TENCENT GAME</description>
<trustInfo xmlns="urn:schemas-microsoft-com:asm.v3">
<security><requestedPrivileges><requestedExecutionLevel level="asInvoker" uiAccess="false"/></requestedPrivileges></security>
</trustInfo></assembly>
"""

SCRIPT = r"""
rpc.exports = {
  mod: function () {
    var m = Process.enumerateModules().filter(function (x) { return /^DNF\.exe$/i.test(x.name); })[0];
    return m ? { base: m.base.toString(), size: m.size } : null;
  },
  readlen: function (addr, len) {
    try {
      var b = Memory.readByteArray(ptr(addr), len);
      if (b === null) return { ok: false, why: 'null' };
      return { ok: true, len: b.byteLength };
    } catch (e) { return { ok: false, why: String(e) }; }
  },
  ranges: function () { return Process.enumerateRanges('r--').length; }
};
"""

def main():
    dev = frida.get_local_device()
    if not os.path.exists(BAK):
        import shutil; shutil.copy2(MANIFEST, BAK)
    open(MANIFEST, "w", encoding="utf-8").write(ASINV)
    pid = None
    try:
        pid = dev.spawn([EXE], cwd=ROOT)
        s = dev.attach(pid)
        sc = s.create_script(SCRIPT)
        sc.on("message", lambda m, d: print("  [msg]", str(m)[:300]))
        sc.load()
        print("pid", pid, "resumed")
        dev.resume(pid)

        t0 = time.time()
        for settle in (0.10, 0.20, 0.30, 0.50, 0.80, 1.2, 1.8):
            while time.time() - t0 < settle:
                time.sleep(0.02)
            try:
                mod = sc.exports_sync.mod()
            except Exception as e:
                print(f"t+{time.time()-t0:.2f} mod() failed: {type(e).__name__}: {e}")
                continue
            if not mod:
                print(f"t+{time.time()-t0:.2f} no module"); continue
            base = int(mod["base"], 16)
            line = [f"t+{time.time()-t0:.2f} base={mod['base']}"]
            for n in (4096, 65536, 262144, 1048576, 4194304):
                try:
                    r = sc.exports_sync.readlen(base, n)
                except Exception as e:
                    line.append(f"{n//1024}K=EXC({type(e).__name__})")
                    continue
                line.append(f"{n//1024}K={'ok' if r['ok'] else r['why'][:40]}")
            print("  ".join(line))
    finally:
        if pid:
            try: dev.kill(pid)
            except Exception: pass
        import shutil
        if os.path.exists(BAK):
            shutil.copy2(BAK, MANIFEST); os.remove(BAK)
        print("restored")

main()
