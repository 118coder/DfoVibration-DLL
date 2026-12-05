import frida, sys, time, json
pid = int(sys.argv[1]); pathex = sys.argv[2]
session = frida.attach(pid)
res = {}
def on_msg(m, d): res['m'] = m
src = """
var pat = '%s';
var hits = [];
var ranges = Process.enumerateRanges('r--');
for (var i = 0; i < ranges.length; i++) {
  var r = ranges[i];
  if (r.size > 200*1024*1024) continue;
  try {
    var m = Memory.scanSync(r.base, r.size, pat);
    for (var k = 0; k < m.length && hits.length < 20; k++) hits.push(m[k].address.toString());
  } catch (e) {}
  if (hits.length >= 20) break;
}
send(hits);
""" % pathex
sc = session.create_script(src); sc.on('message', on_msg); sc.load()
for _ in range(600):
    if 'm' in res: break
    time.sleep(0.1)
print('hits:', json.dumps(res.get('m', {}).get('payload'), ensure_ascii=False))
session.detach()
