import json,pathlib
from pocket_executor import Executor
cases=json.loads(pathlib.Path('../p03b-cases.json').read_text());out=[]
for route,a in cases.items():
 r=Executor().run(route,a,'execute');out.append({k:r.get(k) for k in ('route','status','detail','result_sha256','result')});print(route,r['status'],r.get('detail',''),flush=True)
pathlib.Path('../p03b-python-receipts.json').write_text(json.dumps(out,indent=2))
raise SystemExit(any(x['status']!='EXECUTED' for x in out))
