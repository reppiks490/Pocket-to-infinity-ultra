"""Offline Maker acceptance tests. The --full option also runs reference and browser checks."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--full', action='store_true')
parser.add_argument('--isolated', action='store_true',
                    help='Bring up loopback inside a fresh Linux network namespace for the Home Screen test.')
args = parser.parse_args()
if not __debug__ or sys.flags.optimize:
    raise SystemExit("Run without -O so Python checks remain enabled.")
if args.isolated and not args.full:
    parser.error('--isolated requires --full')
py = [sys.executable, '-I', '-B']
env = {k: os.environ[k] for k in ('PATH','HOME','TMPDIR','LANG','SystemRoot') if k in os.environ}
env['OPENBLAS_NUM_THREADS'] = '1'
def run(*cmd):
    return subprocess.check_output(cmd, cwd=ROOT, env=env, timeout=180, text=True).strip()

report = {
    'runtime': {'node': run('node', '--version'), 'python': platform.python_version()},
    'checks': {}, 'full': args.full, 'isolatedLoopback': args.isolated,
    'build': run(*py, 'build.py', '--check').splitlines(),
    'sha256': {p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in
               ('Pocket-Maker.html', 'launch/index.html', 'launch/sw.js', 'manifest.json', 'home-entry.json')}
}
def suite(name,*cmd):
    print('Checking', name, file=sys.stderr, flush=True)
    report['checks'][name] = json.loads(run(*cmd))
for name in ('sketch','solid','shop','letter','reference','projects','glyphs','marks','transport'):
    suite(name,'node','tests/'+name+'.mjs',*(['--reference'] if args.full and name=='sketch' else []))
suite('examples','node','examples/smoke.mjs')
report['stockReplay'] = run('node','tests/stock_bench.mjs','--check')
if args.full:
    suite('formats',*py,'tests/files.py')
    suite('glyphGeometry',*py,'tests/glyph_reference.py')
    suite('touch',*py,'tests/touch.py')
    suite('editor',*py,'tests/editor.py')
    suite('sheets',*py,'tests/sheets.py')
    suite('home',*py,'tests/home.py',*(['--isolated'] if args.isolated else []))
    assert report['checks']['touch']['exampleCalls']==len(json.loads((ROOT/'manifest.json').read_bytes()))
    assert report['checks']['home']['homeTools']==len(json.loads((ROOT/'home-entry.json').read_bytes())['tools'])
print(json.dumps(report, indent=2, ensure_ascii=False))
