import frida, sys, time
pid = int(sys.argv[1])
session = frida.attach(pid)
out = {}
def on_msg(msg, data):
    out['m'] = msg
src = """
var res = [];
Process.enumerateModules().forEach(function(m){
  res.push({n: m.name, b: m.base.toString(), s: m.size});
});
send(res);
"""
sc = session.create_script(src)
sc.on('message', on_msg)
sc.load()
for _ in range(50):
    if 'm' in out: break
    time.sleep(0.1)
mods = out['m']['payload']
print('modules:', len(mods))
for m in mods:
    print(f"  {m['n']:<28} {m['b']:<14} {m['s']}")
session.detach()
