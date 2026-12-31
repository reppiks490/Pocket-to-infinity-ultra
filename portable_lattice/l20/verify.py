"""Fixed reviewed Lattice source acceptance; no input-controlled dispatch."""
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys

ROOT=pathlib.Path(__file__).resolve().parents[2]
MANIFEST='portable_lattice/l20/SOURCE_MANIFEST.json'
PIN='35b68f9d3e8b4824b9f90f3eaf317dd25534d53953c2138e124929de345f279e'
FIXED=(('l01','schema_drift'),('l02','multiset_delta'),('l03','grid_coverage'),
       ('l04','bitemporal'),('l05','revision_audit'),('l06','missingness'),
       ('l07','foreign_key_audit'),('l08','crosswalk'),('l09','interval_ledger'),
       ('l10','survey_flow'),('l11','group_split'),('l12','attrition'),
       ('l13','dictionary_renderer'),('l14','inert_table'),('l15','nested_shape'),
       ('l16','quarantine'),('l17','provenance_dag'),('l18','reconcile'),
       ('l19','coverage_report'))
RECEIPT='portable_lattice/l20/VERIFICATION.json'
EXTRAS={MANIFEST,'portable_lattice/l20/verify.py'}
sha=lambda b:hashlib.sha256(b).hexdigest()


def validate(root):
    root=pathlib.Path(root)
    if root.is_symlink() or not root.is_dir():raise ValueError('Invalid root.')
    observed=set()
    for directory,dirs,files in os.walk(root,followlinks=False):
        for n in dirs+files:
            path=pathlib.Path(directory)/n
            if path.is_symlink():raise ValueError('Symlink forbidden.')
        for n in files:
            path=pathlib.Path(directory)/n
            if not path.is_file():raise ValueError('Nonregular file forbidden.')
            observed.add(path.relative_to(root).as_posix())
    mp=root/MANIFEST
    if MANIFEST not in observed or mp.stat().st_size>256*1024:raise ValueError('Missing/oversize manifest.')
    raw=mp.read_bytes()
    if sha(raw)!=PIN:raise ValueError('Manifest digest mismatch.')
    data=json.loads(raw)
    expected=set(data['members'])|EXTRAS
    if (observed-{RECEIPT})!=expected:raise ValueError('Unexpected or missing member.')
    for n,digest in data['members'].items():
        path=root/n
        if path.stat().st_size>2*1024*1024 or sha(path.read_bytes())!=digest:raise ValueError('Member digest mismatch.')
    return data


def _run(args,cwd,input_bytes=None):
    try:
        p=subprocess.run([sys.executable,'-B','-E','-s']+list(args),cwd=cwd,input=input_bytes,
                         capture_output=True,timeout=30,check=False,
                         env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"})
    except (OSError,subprocess.TimeoutExpired):
        raise ValueError('Fixed offline check failed/time limit exceeded.') from None
    if p.returncode!=0:raise ValueError('Fixed offline check returned nonzero: '+str(args[-1]))
    return p


def _tests(name,cwd):
    p=_run(('-m','unittest','-v',name),cwd)
    matches=re.findall(rb'Ran ([0-9]+) tests? in ',p.stderr)
    if len(matches)!=1 or not p.stderr.rstrip().endswith(b'OK'):
        raise ValueError('Missing successful test count.')
    return int(matches[0])


def _fixture(args,cwd,src,expected):
    p=_run(args,cwd,(cwd/src).read_bytes())
    if p.stderr or p.stdout!=(cwd/expected).read_bytes():
        raise ValueError('Fixture byte mismatch: '+src)


def run_acceptance(root):
    root=pathlib.Path(root)
    m=validate(root)
    results=[]
    for lane,module in FIXED:
        d=root/'portable_lattice'/lane
        count=_tests('test_'+module,d)
        fixtures=(('example.encode.json','example.encode.expected.json'),('example.decode.json','example.decode.expected.json')) if lane=='l14' else ((('example.jsonl' if lane=='l16' else 'example.json'),'example.expected.json'),)
        for src,exp in fixtures:_fixture((module+'.py',),d,src,exp)
        results.append(dict(mission=lane.upper(),tests=count,fixtures=len(fixtures)))
    count=_tests('portable_lattice.evidence_pipeline.test_pipeline',root)
    _fixture(('-m','portable_lattice.evidence_pipeline.pipeline'),root,
             'portable_lattice/evidence_pipeline/example.json','portable_lattice/evidence_pipeline/example.expected.json')
    results.append(dict(mission='E01',tests=count,fixtures=1))
    count=_tests('portable_lattice.l20.test_verify',root)
    results.append(dict(mission='L20',tests=count,fixtures=0))
    return dict(status='PASS',pinned_manifest_sha256=PIN,original_zip_count=len(m['source_zip_sha256']),
                suites=results,tests=sum(r['tests'] for r in results),fixtures=sum(r['fixtures'] for r in results))


def main():
    if len(sys.argv)!=1:
        print('L20 accepts no runtime arguments.',file=sys.stderr);return 2
    try:report=run_acceptance(ROOT)
    except ValueError as e:
        print(str(e),file=sys.stderr);return 2
    print(json.dumps(report,sort_keys=True,indent=2))
    return 0

if __name__=='__main__':raise SystemExit(main())
