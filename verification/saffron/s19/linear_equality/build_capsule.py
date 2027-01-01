from pathlib import Path
import hashlib,json,zipfile,subprocess,os
root=Path('/tmp/saffron-system-capsule-0409');clean=Path('/tmp/saffron-system-clean-0409');out=Path('/tmp/Saffron-Exact-Linear-Equality-Toolkit.zip')
def sha(b):return hashlib.sha256(b).hexdigest()
pins=json.loads((root/'SOURCE_PINS.json').read_text());assert len(pins)==33
for p in pins:
 b=(root/p['file']).read_bytes();assert sha(b)==p['sha256'];assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==p['blob'],p['file']
assert {p.name for p in root.iterdir()}=={p['file'] for p in pins}|{'SOURCE_PINS.json'}
def run(where,*a,input=None):return subprocess.run(a,cwd=where,input=input,capture_output=True,check=True,timeout=60).stdout
b=run(root,'python3','-B','system_xlsx.py',input=(root/'example.json').read_bytes());assert sha(b)=='e5e8c1b4d6f1be3bee7f3f146493b5c19c88ff9d58b1a308e4c9c3e1c7b73cf3';(root/'example-workbooks.zip').write_bytes(b)
(root/'START-HERE.md').write_text("""# Exact ordinary linear equality toolkit

Bounded 1–12 dimensional exact rational equality diagnosis, unique/underdetermined/inconsistent status, particular solution/nullspace, row-transform evidence and normalized contradiction witness. Rounded solution residual audit keeps exact versus tolerance acceptance separate. Sparse equation coverage refuses to infer missing coefficients as zero. Literal CSV and worksheet bundle, passive matrix-state visual report. Start with example.html and contradiction.html, example.csv and example-workbooks.zip. Edit system-example.json, round-example.json or example.json. Ordinary abstract mathematics only, no physical or regulated authority. Python standard library only.

From extracted directory with an existing Python installation:
- python3 -B -m unittest -v
- python3 -B linear_system.py < system-example.json
- python3 -B system_round.py < round-example.json
- python3 -B system_coverage.py < example.json
- python3 -B system_csv.py < example.json > report.csv
- python3 -B system_xlsx.py < example.json > workbooks.zip
- python3 -B system_report.py < contradiction.json > report.html
- python3 -B oracle.py; python3 -B verify_grid.py; python3 -B verify_geometry.py; python3 -B inspect_layout.py

SOURCE_PINS.json identifies exact reviewed original source files. SHA256SUMS detects changed members. Workbooks are literal data only; no formula execution. Static visual checks only; installed Pocket, actual browser, Office and mobile behavior unverified. No private archive or third-party dependency.
""")
files=sorted(p for p in root.iterdir() if p.is_file());(root/'SHA256SUMS').write_text(''.join(sha(p.read_bytes())+'  '+p.name+'\n' for p in files))
files=sorted(p for p in root.iterdir() if p.is_file());assert len(files)==37
def build(dest):
 with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for p in files:
   i=zipfile.ZipInfo(p.name,(1980,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=0o100644<<16;z.writestr(i,p.read_bytes(),compresslevel=9)
build(out);repeat=out.with_name('repeat-system-0409.zip');build(repeat);assert out.read_bytes()==repeat.read_bytes()
clean.mkdir(exist_ok=False)
with zipfile.ZipFile(out) as z:
 assert z.testzip() is None and set(z.namelist())=={p.name for p in files};z.extractall(clean)
def verify():return all(sha((clean/name).read_bytes())==h for h,name in (l.split('  ',1) for l in (clean/'SHA256SUMS').read_text().splitlines()))
assert verify();p=clean/'example.json';old=p.read_bytes();p.write_bytes(old+b' ');assert not verify();p.write_bytes(old);assert verify()
t=subprocess.run(['python3','-B','-m','unittest','-v'],cwd=clean,capture_output=True,text=True,check=True,timeout=60);assert 'Ran 23 tests' in t.stderr,t.stderr
replays=[]
for script,record in [('oracle.py','oracle-result.json'),('verify_grid.py','grid-result.json'),('verify_geometry.py','geometry-result.json'),('inspect_layout.py','layout-result.json')]:
 assert run(clean,'python3','-B',script)==(clean/record).read_bytes(),script;replays.append(record)
for script,source,record in [('linear_system.py','system-example.json','system-example.expected.json'),('system_round.py','round-example.json','round-example.expected.json'),('system_coverage.py','example.json','example.expected.json'),('system_csv.py','example.json','example.csv'),('system_xlsx.py','example.json','example-workbooks.zip'),('system_report.py','example.json','example.html'),('system_report.py','contradiction.json','contradiction.html')]:
 assert run(clean,'python3','-B',script,input=(clean/source).read_bytes())==(clean/record).read_bytes(),script;replays.append(record)
os.setxattr(out,'user.library-file-version',b'0')
receipt=dict(archive=out.name,bytes=out.stat().st_size,sha256=sha(out.read_bytes()),source_pins=len(pins),members=len(files),unit_tests=23,exact_replays=replays,all_git_blobs=True,deterministic=True,crc=True,altered_member_detected=True,scope='clean scratch, no actual browser or Office or installed host')
Path('/tmp/saffron-system-0409-receipt.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n');print(json.dumps(receipt))
