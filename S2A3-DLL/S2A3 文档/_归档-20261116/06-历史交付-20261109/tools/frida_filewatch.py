"""Does DNF.exe ever open Script.pvf (or any NPK) before it exits?

Hooks the Win32 file APIs at the export level and logs interesting paths.
No unpacking, no anti-cheat interaction: pure observation.
"""
import os, sys, time, shutil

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
function ex(name) {
    try { return Module.getGlobalExportByName(name); } catch (e) {}
    try { return Module.findGlobalExportByName(name); } catch (e) {}
    try { return Module.findExportByName('kernel32.dll', name); } catch (e) {}
    return null;
}
function wide(p) { try { return p.readUtf16String(); } catch (e) { return null; } }
function ansi(p) { try { return p.readAnsiString(); } catch (e) { return null; } }

var seen = [];

function hook(name, idx, conv) {
    var a = ex(name);
    if (!a) return name + ':MISSING';
    Interceptor.attach(a, {
        onEnter: function (args) {
            var s = conv(args[idx]);
            if (s && /\.(pvf|npk|vfs|dat|ini)$/i.test(s)) {
                if (seen.indexOf(s) < 0 && seen.length < 64) {
                    seen.push(s);
                    send({ t: Date.now(), api: name, path: s });
                }
            }
        }
    });
    return name + ':ok';
}

var st = [];
st.push(hook('CreateFileW', 0, wide));
st.push(hook('CreateFileA', 0, ansi));
st.push(hook('CreateFileW', 0, wide));
st.push(hook('GetFileAttributesW', 0, wide));
st.push(hook('GetFileAttributesA', 0, ansi));
send({ install: st });
"""

def main():
    dev = frida.get_local_device()
    if not os.path.exists(BAK):
        shutil.copy2(MAN, BAK)
    open(MAN, "w", encoding="utf-8").write(ASINV)
    pid = None
    events = []
    try:
        pid = dev.spawn([EXE], cwd=ROOT)
        s = dev.attach(pid)
        sc = s.create_script(SCRIPT)

        def on_msg(msg, data):
            if msg.get("type") == "send":
                p = msg["payload"]
                if "install" in p:
                    print("hooks:", p["install"])
                elif "path" in p:
                    events.append(p)
                    print(f"  [open] {p['api']:18} {p['path']}")
            elif msg.get("type") == "error":
                print("  [err]", str(msg)[:200])

        sc.on("message", on_msg)
        sc.load()
        print("pid", pid, "resumed")
        t0 = time.time()
        dev.resume(pid)
        for _ in range(40):
            time.sleep(0.1)
            if not any(p.pid == pid for p in dev.enumerate_processes()):
                print(f"process exited at t+{time.time()-t0:.2f}s")
                break
        print(f"total interesting opens: {len(events)}")
        for e in events:
            print("   ", e["path"])
    finally:
        if pid:
            try: dev.kill(pid)
            except Exception: pass
        if os.path.exists(BAK):
            shutil.copy2(BAK, MAN); os.remove(BAK)
        print("restored")

main()
