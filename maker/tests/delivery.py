"""Restore the base as a sibling, then independently test modifications on a scratch copy."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

root=Path(__file__).resolve().parents[2]
base=json.loads((root/'maker/evidence/base.json').read_bytes())['files']
changed=[row.split('\t')[1] for row in (root/'maker/CHANGED.tsv').read_text().splitlines()[1:]]
def run(*args,fail=None):
    r=subprocess.run([sys.executable,'-I','-B','maker/verify_delivery.py',*args],
                     cwd=copy,timeout=30,capture_output=True,text=True)
    if fail is not None:
        assert r.returncode and fail in r.stderr,(args,r.stderr[-300:])
    else:
        assert r.returncode==0,r.stderr[-600:]
        return json.loads(r.stdout.splitlines()[0])

with TemporaryDirectory() as scratch:
    copy=Path(scratch).resolve()/'unpacked'
    for name in set(base)|set(changed):
        source=root/name
        assert source.resolve()==source and source.is_file() and source.is_relative_to(root)
        target=copy/name
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source,target)
    args=['--extract-base','../original-0298e7b']
    stats=run(*args)
    restored=copy.parent/'original-0298e7b'
    assert {p.relative_to(restored).as_posix() for p in restored.rglob('*') if p.is_file()}==set(base)
    for name,v in base.items():
        assert hashlib.sha256((restored/name).read_bytes()).hexdigest()==v['sha256']
    sentinel=restored/'keep'
    sentinel.write_text('retain')
    run(*args,fail='FileExistsError')
    assert sentinel.read_text()=='retain'
    run('--extract-base','inside',fail='outside the checkout')
    assert not (copy/'inside').exists()
    for name,reason in [('maker/launch/index.html','Bad checksum'),('maker/engine.mjs','Bad checksum'),
                        ('signal_lab/ui.js','Bad checksum'),('README.md','Base mismatch'),
                        ('ROSTER.md','Bad change'),('portable_unified/unified.py','Bad checksum')]:
        p=copy/name
        original=p.read_bytes()
        p.write_bytes(original+b'changed')
        run(fail=reason)
        p.write_bytes(original)
    assert stats==run()
    print(json.dumps(dict(restored=len(base),siblingPath=True,destinationRefusals=2,
                          modifiedFileRefusals=6,cleanRecheck=True)))
