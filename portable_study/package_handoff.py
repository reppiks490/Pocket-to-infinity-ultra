"""Package the committed study source and demonstration in a standard ZIP.

Run in a trusted full checkout with the Office packages and git. The output
is a new file outside the worktree. No network access or installation occurs.
"""
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import subprocess
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from deliver import bundle, pack
from study import decode, verify

START = '3b0f7444344d7afb2483d341b60ccd6e434c5c94'
BASE = '3d31488e7d2bbeea858283c94666c7dd11d162d0'
PICK = ['pocket.py','activation.py','offline_cli.py','readiness.py','skill_audit.py','restore.py',
        'reports/OFFLINE-SWEEP.json','reports/REPORT-ACTIVATION-WAVE-U2.md',
        'offline','tests','examples','portable_study','lanes/study.md','ROSTER.md','TASKS.md','README.md']


def git(*args):
    return subprocess.check_output(['git',*args],cwd=ROOT)


def build(target):
    if ROOT in target.parents or target.exists():
        raise ValueError('Choose an unused output path outside the checkout')
    head = git('rev-parse','HEAD').decode().strip()
    if git('status','--porcelain','--',*PICK):
        raise ValueError('Commit the source and evidence first')
    files = {}
    for line in git('ls-tree','-r','-z',head,'--',*PICK).decode().split('\0'):
        if not line:
            continue
        spec, name = line.split('\t',1)
        mode, kind, oid = spec.split()
        if kind!='blob' or mode not in ('100644','100755') or '..' in Path(name).parts:
            raise ValueError('Unexpected source entry')
        raw = git('cat-file','blob',oid)
        if re.search(rb'https://muse\.ai/files/|gh[pousr]_[\w-]{25,}|github_pat_[\w-]{25,}|sk-[\w-]{24,}',raw):
            raise ValueError(f'Review file {name}')
        files[name] = raw
    sample = bundle(decode(files["portable_study/example.json"]),office=True)
    verify(sample)
    with ZipFile(io.BytesIO(sample)) as z:
        for name in z.namelist():
            files['sample/'+name] = z.read(name)
    files['CHANGED-FILES.txt'] = git('diff','--name-status',BASE,head)
    files['COMMITS.txt'] = git('log','--format=%H %s',BASE+'..'+head)
    files['HANDOFF.md'] = f"""# Pocket to Infinity Ultra · Study

Open **sample/report.html** in a browser. All sample data is synthetic.
The other editable files are next to the report. From this folder, run
\`python3 -I -B pocket.py study demo --lite --out quick.zip\` for a new copy.
For native Word and Excel support, see portable_study/requirements.txt.

Start at [the study guide](portable_study/README.md). See portable_study/PROVENANCE.md
for dependencies, license references, independent verification, and outstanding
host checks. See portable_study/MEASUREMENTS.md for comparative results.

Initial branch point \`{START}\`
Integrated main \`{BASE}\`
Source revision \`{head}\`
Example ZIP SHA-256 \`{sha256(sample).hexdigest()}\`

CHANGED-FILES.txt and COMMITS.txt describe this PR through the source
revision. The release ZIP itself and later handoff links are delivered in
subsequent commits to avoid a self-referential checksum. SHA256SUMS covers
all other members. From this folder run \`sha256sum -c SHA256SUMS\`.

For integration, review PR #61 and bring in the portable_study directory and
the small pocket.py entrypoint change. This package contains the complete
sources, examples and tests to reproduce the study and its Pocket host.
The rest of the repository and separate provider archive are unnecessary.
Preserve current unrelated files and handle coordination notes separately.
The next owner is the Pocket integration maintainer for merge and optional
Home Screen placement. No service, account or database changes are required.
""".encode()
    files['SHA256SUMS'] = ''.join(f'{sha256(raw).hexdigest()}  {name}\n'
                                 for name,raw in sorted(files.items())).encode()
    data = pack(files)
    with ZipFile(io.BytesIO(data)) as z:
        if z.testzip() or set(z.namelist())!=set(files) or any(z.read(k)!=v for k,v in files.items()):
            raise ValueError('ZIP readback failed')
    with target.open('xb') as out:
        out.write(data)
    return dict(source=head,base=BASE,files=len(files),sha256=sha256(data).hexdigest(),
                bytes=len(data),sample_sha256=sha256(sample).hexdigest())


if __name__=='__main__':
    if len(sys.argv)!=2:
        sys.exit('Usage: package_handoff.py NEW_ZIP_OUTSIDE_REPO')
    print(json.dumps(build(Path(sys.argv[1]).resolve()),indent=2))
