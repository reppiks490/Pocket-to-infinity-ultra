from pathlib import Path
import hashlib,json,zipfile,subprocess,os
root=Path('/tmp/saffron-path-capsule-0309');clean=Path('/tmp/saffron-path-clean-0309');out=Path('/tmp/Saffron-Certified-Path-Length-Toolkit.zip')
def sha(b):return hashlib.sha256(b).hexdigest()
pins=json.loads((root/'SOURCE_PINS.json').read_text());assert len(pins)==32
for p in pins:
 b=(root/p['file']).read_bytes();assert sha(b)==p['sha256'];assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==p['blob'],p['file']
assert {p.name for p in root.iterdir()}=={p['file'] for p in pins}|{'SOURCE_PINS.json'}
def run(where,*a,input=None):return subprocess.run(a,cwd=where,input=input,capture_output=True,check=True,timeout=60).stdout
b=run(root,'python3','-B','path_xlsx.py',input=(root/'example.json').read_bytes());assert sha(b)=='a7b07bf8cdba0dfd9355d224555dde2abbaab4cf2bebec1ad9e7a9970710924e';(root/'example-workbooks.zip').write_bytes(b)
(root/'START-HERE.md').write_text("""# Certified planar path-length toolkit

Exact numerical bounds on abstract open/closed path lengths, outward display rounding with explicit ambiguity, sparse adjacent segment coverage, CSV, literal workbook and passive SVG visual report. Start with complete.html, example.html, example.csv and example-workbooks.zip. Edit length-example.json, round-example.json or example.json. No geographic projection, physical measurement, engineering certification, extrapolation or inferred gap bridge. Python standard library only.

From extracted directory with an existing Python installation:
- python3 -B -m unittest -v
- python3 -B length_bounds.py < length-example.json
- python3 -B interval_round.py < round-example.json
- python3 -B path_coverage.py < example.json
- python3 -B path_csv.py < example.json > report.csv
- python3 -B path_xlsx.py < example.json > workbooks.zip
- python3 -B path_report.py < complete.json > report.html
- python3 -B oracle.py; python3 -B verify_grid.py; python3 -B verify_geometry.py; python3 -B inspect_layout.py

SOURCE_PINS.json identifies exact original reviewed source files. SHA256SUMS detects changed members. Workbooks are literal data only; no formula execution. Static visual checks only; installed Pocket, actual browser, Office and mobile behavior unverified. No private archive or third-party dependency included.
""")
files=sorted(p for p in root.iterdir() if p.is_file());(root/'SHA256SUMS').write_text(''.join(sha(p.read_bytes())+'  '+p.name+'\n' for p in files))
files=sorted(p for p in root.iterdir() if p.is_file());assert len(files)==36
def build(dest):
 with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
  for p in files:
   i=zipfile.ZipInfo(p.name,(1980,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=0o100644<<16;z.writestr(i,p.read_bytes(),compresslevel=9)
build(out);repeat=out.with_name('repeat-path-0309.zip');build(repeat);assert out.read_bytes()==repeat.read_bytes()
clean.mkdir(exist_ok=False)
with zipfile.ZipFile(out) as z:
 assert z.testzip() is None and set(z.namelist())=={p.name for p in files};z.extractall(clean)
def verify():return all(sha((clean/name).read_bytes())==h for h,name in (l.split('  ',1) for l in (clean/'SHA256SUMS').read_text().splitlines()))
assert verify();p=clean/'example.json';old=p.read_bytes();p.write_bytes(old+b' ');assert not verify();p.write_bytes(old);assert verify()
t=subprocess.run(['python3','-B','-m','unittest','-v'],cwd=clean,capture_output=True,text=True,check=True,timeout=60);assert 'Ran 24 tests' in t.stderr,t.stderr
replays=[]
for script,record in [('oracle.py','oracle-result.json'),('verify_grid.py','grid-result.json'),('verify_geometry.py','geometry-result.json'),('inspect_layout.py','layout-result.json')]:
 assert run(clean,'python3','-B',script)==(clean/record).read_bytes(),script;replays.append(record)
for script,source,record in [('length_bounds.py','length-example.json','length-example.expected.json'),('interval_round.py','round-example.json','round-example.expected.json'),('path_coverage.py','example.json','example.expected.json'),('path_csv.py','example.json','example.csv'),('path_xlsx.py','example.json','example-workbooks.zip'),('path_report.py','example.json','example.html'),('path_report.py','complete.json','complete.html')]:
 assert run(clean,'python3','-B',script,input=(clean/source).read_bytes())==(clean/record).read_bytes(),script;replays.append(record)
os.setxattr(out,'user.library-file-version',b'0')
receipt=dict(archive=out.name,bytes=out.stat().st_size,sha256=sha(out.read_bytes()),source_pins=len(pins),members=len(files),unit_tests=24,exact_replays=replays,all_git_blobs=True,deterministic=True,crc=True,altered_member_detected=True,scope='clean scratch, no actual browser or Office or installed host')
Path('/tmp/saffron-path-0309-receipt.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n');print(json.dumps(receipt))
