"""Hook nengine's animation entry points to see how .ani files are consumed.

Targets (RVAs into nengine.dll):
    0x2830  CNAni::Create(CNImagePack*, unsigned frameCount)
    0x2580  CNAni::SetFrame(unsigned index, unsigned image, unsigned delay)
    0x4ef0  CNAnimation::Load(FILE*)
    0x4d50  CNAnimation::AddKeyFrame(unsigned)
    0x38b0  CNAnimation::GetKeyFrame(unsigned layer, unsigned kf)

The DLL loads late, so we poll for it and install hooks the moment it appears.
"""
import os, sys, time, json

import frida

CLI = r"<USERPROFILE>\Desktop\DNF一键包\client"
EXE = os.path.join(CLI, "DNF_unpacked.exe")
ARGS = "99?127.0.0.1?7005?1?1?01?1?0?0?0?0?1?9n2b1c8r3w8y?0?0?19847"
OUT = r"<USERPROFILE>\Documents\deepseek-harness\default-workspace\dnf-re\out\ani_hook"

SCRIPT = r"""
var RVA = {
  create: 0x2830,
  setframe: 0x2580,
  load: 0x4ef0,
  addkf: 0x4d50,
  getkf: 0x38b0
};
var installed = false;
var M = null;

function findMod(name) {
  var list = Process.enumerateModules();
  for (var i = 0; i < list.length; i++) {
    if (list[i].name.toLowerCase() === name) return list[i];
  }
  return null;
}
var polled = 0;
function tryInstall() {
  if (installed) return;
  var m = findMod('nengine.dll');
  if (!m) {
    if (polled++ % 20 === 0) {
      var names = Process.enumerateModules().map(function (x) { return x.name; });
      send({ kind: 'modules', n: names.length, has_nengine: false,
             sample: names.slice(0, 40) });
    }
    return;
  }
  installed = true;
  M = m;
  send({ kind: 'module', base: m.base.toString(), size: m.size });

  function hook(name, rva, kind) {
    var addr = m.base.add(rva);
    try {
      Interceptor.attach(addr, {
        onEnter: function (args) {
          var rec = { kind: kind, this: this.context.ecx.toString() };
          if (kind === 'create') {
            rec.pack = args[0].toString();
            rec.count = args[1].toInt32();
          } else if (kind === 'setframe') {
            rec.index = args[0].toInt32();
            rec.image = args[1].toInt32();
            rec.delay = args[2].toInt32();
          } else if (kind === 'load') {
            rec.fp = args[0].toString();
          }
          send(rec);
        },
        onLeave: function (retval) {
          if (kind === 'create' || kind === 'load') {
            var rec = { kind: kind + '_ret', ret: retval.toString() };
            if (kind === 'create') {
              try {
                var th = ptr(this.context.ecx);
                rec.frameCount = th.add(0x1c).readU32();
                rec.frames = th.add(0x40).readPointer().toString();
                var n = Math.min(rec.frameCount, 8);
                var arr = [];
                for (var i = 0; i < n; i++) {
                  var p = th.add(0x40).readPointer().add(i * 8);
                  arr.push([p.readU32(), p.add(4).readU32()]);
                }
                rec.head = arr;
              } catch (e) { rec.err = String(e); }
            }
            send(rec);
          }
        }
      });
      send({ kind: 'hooked', name: name, va: addr.toString() });
    } catch (e) {
      send({ kind: 'hookfail', name: name, err: String(e) });
    }
  }
  hook('CNAni::Create', RVA.create, 'create');
  hook('CNAni::SetFrame', RVA.setframe, 'setframe');
  hook('CNAnimation::Load', RVA.load, 'load');
}

setInterval(tryInstall, 100);
tryInstall();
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
        events.append(p)
        k = p.get("kind")
        if k in ("module", "hooked", "hookfail"):
            print(" ", p)
        elif len([e for e in events if e.get("kind") == k and e is not p]) < 12:
            print(" ", {kk: vv for kk, vv in p.items()})

    sc.on("message", on_msg)
    sc.load()
    dev.resume(pid)
    time.sleep(14)
    with open(os.path.join(OUT, "events.json"), "w", encoding="utf-8") as f:
        json.dump(events, f, indent=1)
    try:
        dev.kill(pid)
    except Exception:
        pass
    import collections
    c = collections.Counter(e.get("kind") for e in events)
    print("\nevent counts:", dict(c))
    print("wrote", os.path.join(OUT, "events.json"))


main()
