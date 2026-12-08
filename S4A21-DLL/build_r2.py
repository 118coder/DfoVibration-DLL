"""Build S4A21 R2 DLL. All intermediate/output files stay on E:; no C: writes."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent          # .../S4A21-DLL
SRC = HERE / 'src'
OUT_DIR = HERE / 'release_r2'
TEMP = OUT_DIR / 'compiler_temp'
TOOL = Path('C:/Users/12290/AppData/Local/Microsoft/WinGet/Packages/'
            'MartinStorsjo.LLVM-MinGW.UCRT_Microsoft.Winget.Source_8wekyb3d8bbwe/'
            'llvm-mingw-20260908-ucrt-x86_64/bin/i686-w64-mingw32-gcc.exe')

if str(HERE).upper()[0] != 'E':
    raise SystemExit('workspace must stay on E:')

OUT_DIR.mkdir(exist_ok=True)
if TEMP.exists():
    shutil.rmtree(TEMP)
TEMP.mkdir()

out = OUT_DIR / 'DfoVibrationS4A21.dll'
env = os.environ.copy()
for k in ('TEMP', 'TMP', 'TMPDIR'):
    env[k] = str(TEMP)

cmd = [str(TOOL), '-m32', '-O2', '-Wall', '-Wextra', '-Wno-unused-parameter',
       '-o', str(out),
       str(SRC / 'dfovib.c'), str(SRC / 'hooks.c'), str(SRC / 'vib_crash.c'),
       str(SRC / 'hooks_asm.s'),
       '-shared', '-luser32', '-lkernel32']

try:
    ver = subprocess.run([str(TOOL), '--version'], capture_output=True, text=True,
                         encoding='utf-8', errors='replace').stdout
    p = subprocess.run(cmd, cwd=HERE, env=env, capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    log = (p.stdout or '') + (p.stderr or '')
    (OUT_DIR / 'build.log').write_text(log, encoding='utf-8')
    print(log)
    p.check_returncode()

    shutil.copyfile(SRC / 'DfoVibrationS4A21.ini', OUT_DIR / 'DfoVibrationS4A21.ini')
    manifest = {
        'compiler': ver.strip().splitlines()[0] if ver else '',
        'command': cmd,
        'inputs': {f.name: hashlib.sha256(f.read_bytes()).hexdigest()
                   for f in sorted(SRC.iterdir()) if f.is_file()},
        'dll': {
            'path': str(out),
            'bytes': out.stat().st_size,
            'md5': hashlib.md5(out.read_bytes()).hexdigest(),
            'sha256': hashlib.sha256(out.read_bytes()).hexdigest(),
        },
    }
    (OUT_DIR / 'build_manifest.json').write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(manifest['dll'], ensure_ascii=False))
finally:
    shutil.rmtree(TEMP, ignore_errors=True)
