import frida, sys, time, json
pid = int(sys.argv[1])
session = frida.attach(pid)
res = {}
def on_msg(m, d):
    res['m'] = m
src = r"""
var hits = [];
var pats = ["Character/Swordman", "Character/Fighter", "Monster/", "Effect/", ".img"]; 
var ranges = Process.enumerateRanges('r--');
var found = {};
ranges.forEach(function (r) {
  if (found.done) return;
  if (r.size > 64*1024*1024) return;
  try {
    pats.forEach(function (p) {
      if (found[p]) return;
      var m = Memory.scanSync(r.base, r.size, p.split('').map(function(c){
        return ('0' + c.charCodeAt(0).toString(16)).slice(-2);
      }).join(' '));
      if (m.length > 0) { found[p] = m.slice(0,3).map(function(x){return x.address.toString();}); }
    });
  } catch (e) {}
});
send(found);
"""
sc = session.create_script(src)
sc.on('message', on_msg)
sc.load()
for _ in range(300):
    if 'm' in res: break
    time.sleep(0.1)
print(json.dumps(res.get('m', {}), ensure_ascii=False, indent=1))
session.detach()
