import frida, sys, time, json
pid = int(sys.argv[1])
session = frida.attach(pid)
res = {}
def on_msg(m, d): res.setdefault('msgs', []).append(m)
src = """
try {
  function u32(a){ return a.readU32(); }
  var g = ptr('0x1ABCA7C');
  var o1 = u32(g);
  var o2 = u32(ptr(o1).add(0xC));
  var vt = u32(ptr(o2));
  var vtp = ptr(vt);
  send({ok:true, global_obj:'0x'+o1.toString(16), obj2:'0x'+o2.toString(16),
        vtable:'0x'+vt.toString(16),
        v3C:'0x'+u32(vtp.add(0x3C)).toString(16),
        v40:'0x'+u32(vtp.add(0x40)).toString(16),
        v44:'0x'+u32(vtp.add(0x44)).toString(16),
        o2_30:'0x'+u32(ptr(o2).add(0x30)).toString(16),
        o2_34:u32(ptr(o2).add(0x34))});
} catch(e) { send({ok:false, err:String(e)}); }
"""
sc = session.create_script(src); sc.on('message', on_msg); sc.load()
time.sleep(1.5)
for m in res.get('msgs', []):
    print(json.dumps(m, ensure_ascii=False, indent=1))
session.detach()
