"""统计任意「功能台账」类 markdown 的覆盖率（✅=1, 🟡=0.5, ⬜/❓=0）。

与 tools/ledger_stats.py 同一套规则，但接受路径参数、按 "-- 分节" 或 "## 标题" 分组。
用法： python tools\\ledger_stats_server.py <台账.md> [--by-opcode]
"""
import io
import re
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    path = sys.argv[1]
    text = open(path, encoding='utf-8').read()
    # 只统计到「覆盖率」或「附录」之前，避免把附录表格算进去
    for cut in ('## 附录', '## 覆盖率', '## 五、覆盖率'):
        if cut in text:
            text = text.split(cut)[0]
            break

    section, stats = '', {}
    for line in text.splitlines():
        m = re.match(r'^##\s+(.+)', line)
        if m:
            section = m.group(1).split('（')[0].strip()
            continue
        if not line.startswith('|'):
            continue
        cells = [c.strip() for c in line.split('|')]
        if len(cells) < 4 or cells[2] not in ('✅', '🟡', '⬜', '❓'):
            continue
        stats.setdefault(section, {'✅': 0, '🟡': 0, '⬜': 0, '❓': 0})[cells[2]] += 1

    total = {'✅': 0, '🟡': 0, '⬜': 0, '❓': 0}
    for k, v in stats.items():
        for s in total:
            total[s] += v[s]
        t = sum(v.values())
        print('%-28s ✅%-3d 🟡%-3d ⬜%-3d ❓%-3d  小计%-3d  %5.1f%%'
              % (k, v['✅'], v['🟡'], v['⬜'], v['❓'], t,
                 (v['✅'] + 0.5 * v['🟡']) / max(1, t) * 100))
    t = sum(total.values())
    print('-' * 72)
    print('%-28s ✅%-3d 🟡%-3d ⬜%-3d ❓%-3d  小计%-3d  %5.1f%%'
          % ('合计', total['✅'], total['🟡'], total['⬜'], total['❓'], t,
             (total['✅'] + 0.5 * total['🟡']) / max(1, t) * 100))
    return 0


if __name__ == '__main__':
    sys.exit(main())
