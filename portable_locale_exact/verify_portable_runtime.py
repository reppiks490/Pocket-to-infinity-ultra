"""Clean extraction test for the exact public portable archive, no network."""
import json,zipfile,tempfile,hashlib,subprocess,sys
from pathlib import Path,PurePosixPath
archive=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory(prefix='pocket-clean-portable-') as tmp:
 root=Path(tmp)
 with zipfile.ZipFile(archive) as z:
  assert len(z.namelist())==len(set(z.namelist()))
  assert all(not PurePosixPath(n).is_absolute() and '..' not in PurePosixPath(n).parts for n in z.namelist())
  assert z.testzip() is None
  checks=z.read('SHA256SUMS.txt').decode().splitlines()
  for line in checks:
   sha,name=line.split('  ',1);assert hashlib.sha256(z.read(name)).hexdigest()==sha,name
  z.extractall(root)
 program=r'''
import json,sys
from pathlib import Path
from pocket_executor import Executor
from offline_catalog import Catalog
def deny(*args,**kw):raise AssertionError("Network forbidden in portable acceptance")
root=Path(sys.argv[1]); e=Executor(http=deny); e.routes.update(Catalog(root/'source/remote-registry.json.gz').routes())
index=json.loads((root/'ROUTE-INVENTORY.json').read_text())
assert len(e.routes)==len(index['routes'])
assert set(e.routes)=={x['route'] for x in index['routes']}
local=[x for x in index['routes'] if x['kind']=='local_compute'];passed=0;fails=[]
for route in local:
 n=route['route'];result=e.run(n,route['example_arguments'],'execute')
 if result['status']=='EXECUTED':passed+=1
 else:fails.append([n,result['status'],result.get('detail')])
print(json.dumps(dict(total=len(e.routes),local=len(local),passed=passed,failures=fails,network_disabled=True)))
assert not fails
'''
 cmd=[sys.executable,'-B','-c',program,str(root)]
 r=subprocess.run(cmd,cwd=root/'source'/'execution-bridge',text=True,capture_output=True,timeout=120)
 print(r.stdout);print(r.stderr,file=sys.stderr);assert r.returncode==0
 print(f'Archive SHA256: {hashlib.sha256(archive.read_bytes()).hexdigest()}; {len(checks)} entries verified')
