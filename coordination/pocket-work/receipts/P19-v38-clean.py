"""Reproduce reviewed v38 local native ZIP and acceptance in a clean directory."""
import hashlib,json,pathlib,subprocess,sys,tempfile,zipfile
from concurrent.futures import ThreadPoolExecutor
r=pathlib.Path(sys.argv[1]).resolve()
expected="cc9865b962a8f5d73d1f1da6b04c730ee0186308fbce293dc1150a1fff64804c"
files=sorted(p for p in r.rglob("*") if p.is_file() and "__pycache__" not in p.parts)
assert len(files)==166
with tempfile.TemporaryDirectory(prefix="native-v38-clean-") as d:
 t=pathlib.Path(d);z=t/"native.zip";clean=t/"clean";clean.mkdir()
 with zipfile.ZipFile(z,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as f:
  for p in files:
   info=zipfile.ZipInfo(p.relative_to(r).as_posix(),(2026,1,1,0,0,0));info.external_attr=0o100644<<16;info.compress_type=zipfile.ZIP_DEFLATED
   f.writestr(info,p.read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
 actual=hashlib.sha256(z.read_bytes()).hexdigest()
 assert actual==expected,(actual,z.stat().st_size)
 with zipfile.ZipFile(z) as f:
  assert len(f.namelist())==166 and f.testzip() is None
  for n in f.namelist():
   assert n in {p.relative_to(r).as_posix() for p in files}
   p=clean/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(f.read(n))
 sums=(clean/"SHA256SUMS").read_text().splitlines();assert len(sums)==165
 for line in sums:
  h,n=line.split("  ",1);assert hashlib.sha256((clean/n).read_bytes()).hexdigest()==h
 def run(p):
  x=subprocess.run([sys.executable,"-I","-B",str(p)],cwd=clean,capture_output=True,text=True,timeout=180,check=True)
  return p.name,json.loads(x.stdout.strip().splitlines()[-1])
 scripts=sorted(clean.glob("verify_*.py"))
 with ThreadPoolExecutor(max_workers=6) as ex: receipts=dict(ex.map(run,scripts))
 print(json.dumps({"zip_sha256":actual,"bytes":z.stat().st_size,"members":166,"checksums":165,"transport_suites":len(receipts),"receipts":receipts},sort_keys=True))
 p=subprocess.run([sys.executable,"-B","-m","unittest","discover","-p","test_*.py"],cwd=clean,capture_output=True,text=True,timeout=120,check=True)
 assert "Ran 94 tests" in p.stderr
 print(json.dumps({"source_unit_tests":94,"passed":True}))
