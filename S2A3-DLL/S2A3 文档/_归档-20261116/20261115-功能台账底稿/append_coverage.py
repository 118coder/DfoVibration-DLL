"""把「覆盖率（脚本输出）」块重建并追加到台账末尾（幂等：先截掉旧块）。"""
import io
import subprocess
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

LEDGER = (r'<USERPROFILE>\Desktop\DNF-5.382-完整打包-20261109-141404'
          r'\07-当前配置\功能台账-模拟服与5.382客户端.md')
MARK = '\n## 覆盖率（脚本输出'

with open(LEDGER, encoding='utf-8') as fh:
    text = fh.read()
if MARK in text:
    text = text.split(MARK)[0].rstrip() + '\n'

out = subprocess.run([sys.executable, r'tools\ledger_stats_server.py', LEDGER],
                     capture_output=True, text=True, encoding='utf-8').stdout.strip()

fence = '`' * 3
block = [
    '',
    '## 覆盖率（脚本输出，2026-11-15 21:2x）',
    '',
    '命令：' + '`python tools\\ledger_stats_server.py "07-当前配置\\功能台账-模拟服与5.382客户端.md"`',
    '',
    fence + 'text',
    out,
    fence,
    '',
    '> 口径提醒：这是**系统面 + 协议面行**的加权覆盖（✅=1、🟡=0.5、⬜=0），不是"客户端行为等价度"；',
    '> 与引擎台账（78.9%）不可直接比较。',
    '',
]
text += '\n'.join(block)
with open(LEDGER, 'w', encoding='utf-8') as fh:
    fh.write(text)
print('rebuilt, total chars =', len(text))
