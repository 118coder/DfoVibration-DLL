"""用 Frida 钩住目标进程的 Winsock 收发，把原始字节写成 JSONL。

用途：抓「台服真服务端 → 客户端」的下行字节。5.382 下行 = zlib + g7（无 AES），
      拿到原始字节后用 dnf 的 g7 解码 + zlib 解压即可读明文。

用法：
    python tools\\cap_recv.py <pid> <out.jsonl> [秒数=120] [--send]
依赖：frida（在 default-workspace\\.pylibs，运行时需 PYTHONPATH 指向它）
"""
import json
import sys
import time

import frida

JS = r"""
(function () {
  function log(dir, n, ptr) {
    try {
      var bytes = new Uint8Array(ptr.readByteArray(n));
      var hex = '';
      for (var i = 0; i < bytes.length; i++) {
        hex += ('0' + bytes[i].toString(16)).slice(-2);
      }
      send({ dir: dir, n: n, hex: hex });
    } catch (e) {
      send({ dir: dir, n: n, err: '' + e });
    }
  }

  function hookBuf(name, bufArg) {
    var p = Module.findExportByName(null, name);
    if (!p) return;
    Interceptor.attach(p, {
      onEnter: function (args) { this.buf = bufArg(args); },
      onLeave: function (ret) {
        var n = ret.toInt32();
        if (n > 0) log('in', Math.min(n, 65536), this.buf);
      }
    });
  }

  // 阻塞式接收
  hookBuf('recv', function (a) { return a[1]; });
  hookBuf('recvfrom', function (a) { return a[1]; });

  // WSABUF 版（注意：overlapped 时返回 WSA_IO_PENDING，取不到数据）
  function hookWsa(name) {
    var p = Module.findExportByName(null, name);
    if (!p) return;
    Interceptor.attach(p, {
      onEnter: function (args) { this.bl = args[1]; this.nb = args[3]; },
      onLeave: function (ret) {
        try {
          if (this.nb.isNull()) return;
          var n = this.nb.readU32();
          if (!n) return;
          var len = this.bl.readPointer().toInt32();
          var buf = this.bl.add(process.pointerSize).readPointer();
          log('in', Math.min(n, len, 65536), buf);
        } catch (e) {}
      }
    });
  }
  hookWsa('WSARecv');
  hookWsa('WSARecvFrom');

  if (SEND_HOOK) {
    var s = Module.findExportByName(null, 'send');
    if (s) {
      Interceptor.attach(s, {
        onEnter: function (a) {
          var n = a[2].toInt32();
          if (n > 0) log('out', Math.min(n, 65536), a[1]);
        }
      });
    }
    var ws = Module.findExportByName(null, 'WSASend');
    if (ws) {
      Interceptor.attach(ws, {
        onEnter: function (a) {
          try {
            var len = a[1].readPointer().toInt32();
            var buf = a[1].add(process.pointerSize).readPointer();
            if (len > 0) log('out', Math.min(len, 65536), buf);
          } catch (e) {}
        }
      });
    }
  }
})();
"""


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 1
    pid = int(sys.argv[1])
    out_path = sys.argv[2]
    dur = 120
    send_hook = '--send' in sys.argv
    for a in sys.argv[3:]:
        if a.isdigit():
            dur = int(a)

    session = frida.attach(pid)
    script = session.create_script(JS.replace('SEND_HOOK', 'true' if send_hook else 'false'))
    fh = open(out_path, 'a', encoding='utf-8')

    def on_message(msg, data):
        if msg.get('type') != 'send':
            return
        p = msg.get('payload') or {}
        p['t'] = int(time.time() * 1000)
        fh.write(json.dumps(p, ensure_ascii=False) + '\n')
        fh.flush()

    script.on('message', on_message)
    script.load()
    print('attached pid=%d for %ds -> %s (send_hook=%s)' % (pid, dur, out_path, send_hook))
    time.sleep(dur)
    session.detach()
    fh.close()
    print('done')
    return 0


if __name__ == '__main__':
    sys.exit(main())
