"""Watch when (if ever) DNF.exe's packed sections change, and look for RWX regions."""
import os, sys, time, shutil, json

import frida

ROOT = r"E:\BaiduNetdiskDownload\70S2A3-5.382客户端\地下城与勇士"
EXE = os.path.join(ROOT, "DNF.exe")
MAN = os.path.join(ROOT, "DNF.exe.manifest")
BAK = MAN + ".bak"

ASINV = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<assembly xmlns="urn:schemas-microsoft-com:asm.v1" manifestVersion="1.0">
<assemblyIdentity name="TENCENT GAME" processorArchitecture="x86" version="1.0.0.0" type="win32"/>
<description>TENCENT GAME</description>
<trustInfo xmlns="urn:schemas-microsoft-com:asm.v3">
<security><requestedPrivileges><requestedExecutionLevel level="asInvoker" uiAccess="false"/></requestedPrivileges></security>
</trustInfo></assembly>
"""

SCRIPT = r"""
function mod() {
  return Process.enumerateModules().filter(function (x) { return /^DNF\.exe$/i.test(x.name); })[0];
}
rpc.exports = {
  base: function () { var m = mod(); return m ? m.base.toString() : null; },
  peek: function (addr, len) { return ptr(addr).readByteArray(len); },
  rwx: function () {
    var out = [];
    Process.enumerateRanges('rwx').forEach(function (r) {
      out.push([r.base.toString(), r.size, r.protection]);
    });
    return out;
  },
  ranges: function () {
    var out = [];
    Process.enumerateRanges('r--').forEach(function (r) {
      out.push([r.base.toString(), r.size, r.protection]);
    });
    return out;
  }
};
"""

def main():
    dev = frida.get_local_device()
    if not os.path.exists(BAK):
        shutil.copy2(MAN, BAK)
    open(MAN, "w", encoding="utf-8").write(ASINV)
    disk = open(EXE, "rb").read()
    pid = None
    try:
        pid = dev.spawn([EXE], cwd=ROOT)
        s = dev.attach(pid)
        sc = s.create_script(SCRIPT)
        sc.on("message", lambda m, d: print("  [msg]", str(m)[:200]))
        sc.load()
        t0 = time.time()
        dev.resume(pid)
        base_s = sc.exports_sync.base()
        base = int(base_s, 16)
        print("base", hex(base), "resumed")

        W = 1 << 20
        for target in (0.15, 0.35, 0.60, 0.90, 1.30, 1.80):
            while time.time() - t0 < target:
                time.sleep(0.01)
            try:
                live = sc.exports_sync.peek(base + 0x1000, W)
            except Exception as e:
                print(f"t+{time.time()-t0:.2f} read failed: {type(e).__name__}")
                break
            ref = disk[0x1000:0x1000 + W]
            d = sum(1 for a, b in zip(live, ref) if a != b)
            print(f"  t+{time.time()-t0:.2f} section0[0:1MB] differs from disk: {d/len(ref):.2%}")

        try:
            rwx = sc.exports_sync.rwx()
            print(f"\nRWX regions ({len(rwx)}):")
            for a, n, p in sorted(rwx, key=lambda r: -r[1])[:12]:
                print(f"  {a}  {n:>10,}  {p}")
        except Exception as e:
            print("rwx query failed:", type(e).__name__)

        try:
            rg = sc.exports_sync.ranges()
            tot = sum(r[1] for r in rg)
            print(f"\nreadable regions: {len(rg)}  total {tot:,}")
            for a, n, p in sorted(rg, key=lambda r: -r[1])[:10]:
                print(f"  {a}  {n:>10,}  {p}")
        except Exception as e:
            print("range query failed:", type(e).__name__)
    finally:
        if pid:
            try: dev.kill(pid)
            except Exception: pass
        if os.path.exists(BAK):
            shutil.copy2(BAK, MAN); os.remove(BAK)
        print("restored")

main()
