"""Spawn the launcher with child gating and take over the DNF.exe child.

If DNFchina.exe is what gives DNF.exe a valid environment, the child will get
past init and actually open Script.pvf.  We log file opens in the child.
"""
import os, sys, time, shutil, threading

import frida

ROOT = r"E:\BaiduNetdiskDownload\70S2A3-5.382客户端\地下城与勇士"
LAUNCHER = os.path.join(ROOT, "start", "DNFchina.exe")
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

WATCH = r"""
function ex(n) {
  try { return Module.getGlobalExportByName(n); } catch (e) {}
  try { return Module.findGlobalExportByName(n); } catch (e) {}
  try { return Module.findExportByName('kernel32.dll', n); } catch (e) {}
  return null;
}
var seen = [];
function hook(n, wide) {
  var a = ex(n); if (!a) return n + ':missing';
  Interceptor.attach(a, { onEnter: function (args) {
    var s = null;
    try { s = wide ? args[0].readUtf16String() : args[0].readAnsiString(); } catch (e) {}
    if (s && /\.(pvf|npk|vfs)$/i.test(s) && seen.indexOf(s) < 0 && seen.length < 40) {
      seen.push(s); send({ path: s, api: n });
    }
  }});
  return n + ':ok';
}
send({ install: [hook('CreateFileW', true), hook('CreateFileA', false)] });
"""

def main():
    dev = frida.get_local_device()
    swapped = False
    if os.path.exists(MAN) and not os.path.exists(BAK):
        shutil.copy2(MAN, BAK); swapped = True
    import atexit
    atexit.register(lambda: (shutil.copy2(BAK, MAN), os.remove(BAK)) if os.path.exists(BAK) else None)
    open(MAN, "w", encoding="utf-8").write(ASINV)

    try:
        dev.enable_spawn_gating()
    except frida.NotSupportedError as e:
        print("spawn gating unavailable on this OS:", e)
        return
    events = []
    children = []

    def on_child(child):
        children.append(child)
        print(f"[child-added] pid={child.pid} path={child.path}")

    dev.on("child-added", on_child)

    pid = None
    sessions = []
    try:
        print("spawning launcher", LAUNCHER)
        pid = dev.spawn([LAUNCHER], cwd=os.path.dirname(LAUNCHER))
        print("launcher pid", pid)
        dev.resume(pid)

        t0 = time.time()
        watched = set()
        while time.time() - t0 < 25:
            time.sleep(0.3)
            for ch in children:
                if ch.pid in watched:
                    continue
                watched.add(ch.pid)
                print(f"  attaching to child {ch.pid} ({ch.path})")
                try:
                    sess = dev.attach(ch.pid)
                    sc = sess.create_script(WATCH)
                    sc.on("message", lambda m, d: (events.append(m["payload"]) if m.get("type") == "send" else None))
                    sc.load()
                    sessions.append(sess)
                    dev.resume(ch.pid)
                    print("   child resumed")
                except Exception as e:
                    print("   attach failed:", type(e).__name__, e)
            if children and not any(p.pid in watched for p in dev.enumerate_processes()):
                pass
        print(f"\nchildren: {[c.pid for c in children]}")
        pvf = [e for e in events if "path" in e]
        print(f"asset opens in children: {len(pvf)}")
        for e in pvf[:20]:
            print("   ", e["api"], e["path"])
        if not pvf:
            print("(no .pvf/.npk/.vfs opened by children within the window)")
    finally:
        for sess in sessions:
            try: sess.detach()
            except Exception: pass
        for ch in children:
            try: dev.kill(ch.pid)
            except Exception: pass
        if pid:
            try: dev.kill(pid)
            except Exception: pass
        dev.disable_spawn_gating()
        if swapped and os.path.exists(BAK):
            shutil.copy2(BAK, MAN); os.remove(BAK)
        print("cleaned up; manifest restored:", swapped)

main()
