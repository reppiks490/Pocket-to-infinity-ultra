import hashlib,json,zipfile,pathlib,tempfile,subprocess,sys
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
archive=Path(sys.argv[1]); pins=json.loads(Path(sys.argv[2]).read_text())
expected={v['file']:v['sha256'] for v in pins['files']}
expected.update(pins['extra_files'])
with zipfile.ZipFile(archive) as z:
 names=z.namelist()
 assert len(names)==len(set(names)) and set(names)==set(expected),names
 assert len(names)<=16 and all('/' not in n and '\\' not in n for n in names)
 assert sum(i.file_size for i in z.infolist())<=200000
 assert z.testzip() is None
 data={n:z.read(n) for n in names}
 assert all(sha(data[n])==h for n,h in expected.items())
 # Negative control: altered bytes cannot satisfy declared digest.
 n='header-paths.mjs';assert sha(data[n]+b' ')!=expected[n]
 with tempfile.TemporaryDirectory(prefix='s19-clean-') as t:
  d=Path(t)
  for n,b in data.items():(d/n).write_bytes(b)
  rows=[]
  for command,reference,count in [(['python3','-B','unicode-header.py'],'unicode-header-result.json',7),(['python3','-B','excel-boundaries.py'],'excel-boundaries-result.json',8),(['node','header-calendar-parity.mjs'],'header-calendar-parity-result.json',15)]:
   p=subprocess.run(command,cwd=d,capture_output=True,timeout=15)
   assert p.returncode==0 and not p.stderr,p.stderr
   actual=json.loads(p.stdout);assert actual['passed']==count
   assert sha(p.stdout)==expected[reference],(reference,sha(p.stdout),expected[reference])
   rows.append(dict(command=command,reference=reference,passed=count,sha256=sha(p.stdout),byte_identical=True))
 print(json.dumps(dict(bytes=archive.stat().st_size,sha256=sha(archive.read_bytes()),members=len(names),crc_ok=True,all_hashes_match=True,altered_bytes_negative_control=True,replays=rows),indent=2))
