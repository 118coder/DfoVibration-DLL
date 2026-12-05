"""Self-check: after walking an IMG's records the payload cursor must land exactly
on the end of the file. That invariant is what the length-field quirk broke.
"""
import os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dnf.npk import Npk, is_npk
from dnf.client import PACK_DIRS
from dnf.img import Img, BYTES_PER_PX, TYPE_LINK

ROOT = r"E:\BaiduNetdiskDownload\70S2A3-5.382客户端\地下城与勇士"

# re-walk with explicit cursor tracking to compare against file length
import zlib
def walk_end(im, data):
    p = im.data_start
    for s in im.sprites:
        if s.type == TYPE_LINK or s.length == 0:
            continue
        bpp = BYTES_PER_PX.get(s.type, 2)
        want = s.width * s.height * bpp
        if s.comp == 6:
            from dnf.img import _probe_stream
            r = _probe_stream(data, p, want, window=s.length + 8192)
            if r and r[0] > 0:
                p += r[0]
            else:
                p += s.length
        else:
            p += want if want else s.length
    return p

stats = collections.Counter()
slack = collections.Counter()
offenders = []
files = 0
for d in PACK_DIRS:
    root = os.path.join(ROOT, d)
    if not os.path.isdir(root): continue
    for f in sorted(os.listdir(root)):
        fp = os.path.join(root, f)
        if not is_npk(fp): continue
        a = Npk(fp)
        for e in a.entries:
            if not e.name.endswith(".img"): continue
            data = a.read(e)
            try: im = Img(data)
            except Exception:
                stats["parse_fail"] += 1; continue
            files += 1
            end = walk_end(im, data)
            delta = len(data) - end
            slack[delta] += 1
            if delta == 0:
                stats["exact_end"] += 1
            elif 0 <= delta <= 16:
                stats["end_within_16"] += 1
            else:
                stats["end_mismatch"] += 1
                if len(offenders) < 10:
                    offenders.append((e.name, len(data), end, delta))
        a.close()

print(f"img files checked: {files:,}")
print(f"  cursor lands exactly on EOF : {stats['exact_end']:,}")
print(f"  within 16 bytes             : {stats['end_within_16']:,}")
print(f"  mismatch                    : {stats['end_mismatch']:,}")
print(f"  parse failures              : {stats['parse_fail']:,}")
print("\ntop EOF deltas:", slack.most_common(6))
for o in offenders:
    print("  offender:", o)
