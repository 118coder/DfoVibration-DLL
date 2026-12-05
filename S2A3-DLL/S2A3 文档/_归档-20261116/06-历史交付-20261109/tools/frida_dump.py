"""Runtime dump of DNF.exe via Frida.

DNF.exe has no embedded manifest with requestedExecutionLevel; the external
DNF.exe.manifest asks for highestAvailable, which makes CreateProcess fail with
ERROR_ELEVATION_REQUIRED (740) from a medium-integrity host.  This tool swaps
that external file for an asInvoker one for the duration of the run, so the
binary itself is never touched, then restores it.

It then spawns the client suspended, resumes it so VMProtect can restore the
original sections, and writes the main module's readable ranges to a sparse
image file for offline analysis.
"""
import os, shutil, sys, time, json

import frida

ROOT = r"E:\BaiduNetdiskDownload\70S2A3-5.382客户端\地下城与勇士"
EXE = os.path.join(ROOT, "DNF.exe")
MANIFEST = os.path.join(ROOT, "DNF.exe.manifest")
MANIFEST_BAK = os.path.join(ROOT, "DNF.exe.manifest.bak")

ASINVOKER = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<assembly xmlns="urn:schemas-microsoft-com:asm.v1" manifestVersion="1.0">
<assemblyIdentity name="TENCENT GAME" processorArchitecture="x86" version="1.0.0.0" type="win32"/>
<description>TENCENT GAME</description>
<trustInfo xmlns="urn:schemas-microsoft-com:asm.v3">
  <security>
    <requestedPrivileges>
      <requestedExecutionLevel level="asInvoker" uiAccess="false"/>
    </requestedPrivileges>
  </security>
</trustInfo>
</assembly>
"""

SCRIPT = r"""
var MODNAME = /^DNF\.exe$/i;

function mainModule() {
    var ms = Process.enumerateModules();
    for (var i = 0; i < ms.length; i++) if (MODNAME.test(ms[i].name)) return ms[i];
    return null;
}

rpc.exports = {
    module: function () {
        var m = mainModule();
        if (!m) return null;
        return { name: m.name, base: m.base.toString(), size: m.size,
                 arch: Process.arch, ptr: Process.pointerSize };
    },
    ranges: function () {
        var m = mainModule();
        if (!m) return [];
        var lo = m.base, hi = m.base.add(m.size);
        var out = [];
        Process.enumerateRanges('r--').forEach(function (r) {
            var rs = r.base;
            var re = r.base.add(r.size);
            if (re.compare(lo) <= 0 || rs.compare(hi) >= 0) return;
            var s = rs.compare(lo) < 0 ? lo : rs;
            var e = re.compare(hi) > 0 ? hi : re;
            out.push([s.toString(), e.sub(s).toInt32(), r.protection]);
        });
        return out;
    },
    read: function (addr, len) {
        // Frida 17 dropped Memory.readByteArray; the reader lives on NativePointer
        return ptr(addr).readByteArray(len);
    }
};
"""


def swap_manifest(to_asinvoker: bool):
    if to_asinvoker:
        if os.path.exists(MANIFEST) and not os.path.exists(MANIFEST_BAK):
            shutil.copy2(MANIFEST, MANIFEST_BAK)
        with open(MANIFEST, "w", encoding="utf-8") as f:
            f.write(ASINVOKER)
        return True
    if os.path.exists(MANIFEST_BAK):
        shutil.copy2(MANIFEST_BAK, MANIFEST)
        os.remove(MANIFEST_BAK)
        return True
    return False


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\dnf_runtime.img"
    settle = float(sys.argv[2]) if len(sys.argv) > 2 else 0.4

    dev = frida.get_local_device()
    # belt and braces: restore the client's manifest no matter how we exit
    import atexit
    atexit.register(lambda: swap_manifest(False))
    swapped = swap_manifest(True)
    print("manifest -> asInvoker:", swapped)

    pid = None
    session = None
    try:
        print("spawning", EXE)
        pid = dev.spawn([EXE], cwd=ROOT)
        print("pid", pid)
        session = dev.attach(pid)
        script = session.create_script(SCRIPT)
        msgs = []
        script.on("message", lambda m, d: msgs.append(m))
        script.load()
        t0 = time.time()
        dev.resume(pid)
        print("resumed; settling %.2fs (client exits by itself after ~2.4s)" % settle)
        time.sleep(settle)

        mod = script.exports_sync.module()
        print("module:", json.dumps(mod))
        if not mod:
            print("main module not found"); return
        base = int(mod["base"], 16)
        size = mod["size"]
        ranges = script.exports_sync.ranges()
        ranges.sort(key=lambda r: int(r[0], 16))
        print(f"readable ranges in module: {len(ranges)}  total {sum(r[1] for r in ranges):,} bytes")

        os.makedirs(os.path.dirname(out), exist_ok=True)
        written = 0
        dead_at = None
        with open(out, "wb") as f:
            f.truncate(size)
            for addr_s, length, prot in ranges:
                addr = int(addr_s, 16)
                off = addr - base
                if off < 0 or off + length > size:
                    continue
                chunk = 4 << 20
                p = 0
                while p < length:
                    n = min(chunk, length - p)
                    try:
                        buf = script.exports_sync.read(addr + p, n)
                    except Exception:
                        dead_at = time.time() - t0
                        buf = None
                    if buf is None:
                        break
                    f.seek(off + p)
                    f.write(buf)
                    p += n
                    written += n
                if dead_at is not None:
                    break
        print(f"wrote {out}  ({written:,} bytes of {size:,})")
        if dead_at:
            print(f"process died mid-dump at t+{dead_at:.2f}s")
        else:
            print(f"full module captured at t+{time.time()-t0:.2f}s")

        alive = any(p.pid == pid for p in dev.enumerate_processes())
        print("process alive after dump:", alive)
    finally:
        if pid is not None:
            try:
                dev.kill(pid); print("killed", pid)
            except Exception as e:
                print("kill failed:", e)
        if session is not None:
            try: session.detach()
            except Exception: pass
        restored = swap_manifest(False)
        print("manifest restored:", restored)


if __name__ == "__main__":
    main()
