"""Make a public user download using only the web-facing index and runtime."""
import gzip,hashlib,json,zipfile,sys,tempfile
from pathlib import Path
from collections import defaultdict,Counter
from io import BytesIO
root=Path(__file__).resolve().parents[1]
out=root/'build-galaxy'
data=json.loads((out/'catalog.json').read_bytes())
groups=defaultdict(list)
for row in data['rows']:
 r=dict(zip(data['fields'],row))
 if r['kind'] not in ('remote','local'):
  groups[r['kind']].append(r)
assert all(len(groups[k])==n for k,n in data['counts'].items())
d=dict(name='Pocket to Infinity',version=data['edition'],embedded_galaxy_index=True)
archive={'source/remote-registry.json.gz':gzip.compress(json.dumps(d,ensure_ascii=False,separators=(',',':')).encode(),mtime=0),'Pocket-Galaxy.html':(out/'Pocket-Galaxy.html').read_bytes()}
archive["Pocket-Workbench.html"]=(out/"Pocket-Workbench.html").read_bytes()
archive["Pocket-Atlas.html"]=(root/"star-atlas/dist/Pocket-Atlas.html").read_bytes()
# Generate an offline route contract index from the exact portable runtime and
# exact public catalog bytes being archived, not from a copied route-count claim.
# It is metadata, never an entitlement or a prior execution receipt.
sys.dont_write_bytecode=True
sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor
from offline_catalog import Catalog
def no_network(*a,**kw):raise RuntimeError("Network forbidden during portable inventory generation")
with tempfile.TemporaryDirectory(prefix="Pocket inventory ") as t:
 catalog_path=Path(t)/"source/remote-registry.json.gz";catalog_path.parent.mkdir();catalog_path.write_bytes(archive["source/remote-registry.json.gz"])
 (Path(t)/"Pocket-Galaxy.html").write_bytes(archive["Pocket-Galaxy.html"])
 executor=Executor(http=no_network);executor.routes.update(Catalog(catalog_path).routes())
 # Match the generated web route rows, including examples sourced from
 # provider pins rather than galaxy/examples.json alone.
 executable_rows=[dict(zip(data["fields"],row)) for row in data["rows"] if row[0] in ("remote","local")]
 examples={row["name"]:row["route_or_input"] for row in executable_rows}
 from lab_core import TOOLS
 assert not set(examples).intersection(TOOLS)
 examples.update({k:t.example for k,t in TOOLS.items()})
 assert len(examples)==len(executable_rows)+len(TOOLS) and set(examples)==set(executor.routes),"Portable/browser route inventory mismatch"
 inventory=[]
 for row in executor.list():
  n=row["route"];entry=executor.describe(n)
  assert n in examples,"Missing portable route example: "+n
  inventory.append({**entry,"example_arguments":examples[n],"execution_verified":False})
 counts=Counter(x["kind"] for x in inventory)
 assert sum(counts.values())==len(inventory)==len({x["route"] for x in inventory})
 portable_index={"format":"pocket-portable-route-index-v1","bound_routes":len(inventory),"route_kinds":dict(counts),"scope":"Offline contract discovery only. A bound route is not a grant, a live provider proof, or a promise of Free-tier execution.","routes":inventory}
 archive["ROUTE-INVENTORY.json"]=(json.dumps(portable_index,ensure_ascii=False,separators=(",",":"),allow_nan=False)+"\n").encode("utf-8")
for p in (root/'portable').rglob('*'):
 if p.is_file() and '__pycache__' not in p.parts:archive[p.relative_to(root/'portable').as_posix()]=p.read_bytes()
for mask in ['execution-bridge/*.py','execution-bridge/task_app.html','execution-bridge/discovery.json','execution-bridge/galaxy-cases.json','worker/*-pins.json','workflows/*.json','SOURCE_PROVENANCE.md']:
 for p in root.glob(mask):
  if not p.name.startswith(('test_','live_','demo_')):archive['source/'+p.relative_to(root).as_posix()]=p.read_bytes()
archive['SHA256SUMS.txt']=''.join(hashlib.sha256(b).hexdigest()+'  '+k+'\n' for k,b in sorted(archive.items())).encode()
with tempfile.NamedTemporaryFile(dir=out,delete=False) as f:
 pending=Path(f.name)
with zipfile.ZipFile(pending,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=8) as z:
 for k,b in sorted(archive.items()):
  i=zipfile.ZipInfo(k,(2026,12,28,0,0,0));i.external_attr=(0o100755 if k=='Launch.command' else 0o100644)<<16
  z.writestr(i,b,compress_type=zipfile.ZIP_STORED if k=='Pocket-Galaxy.html' else zipfile.ZIP_DEFLATED,compresslevel=8)
with zipfile.ZipFile(pending) as z:assert z.testzip() is None
pending.replace(out/'pocket.zip')
print('Zip checked:',len(archive),'files')
