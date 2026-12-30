import concurrent.futures,json,time,sys
from collections import defaultdict
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P/'execution-bridge'))
from pocket_executor import Executor
specs=json.loads((P/'atlas-mission-candidates.json').read_text())
e=Executor()
bas=e.run('pocket.overview',{},'execute')
assert bas.get('status')=='EXECUTED',bas
groups=defaultdict(list)
for n,s in specs.items():groups[s['origin']].append((n,s))
def run(group):
 e=Executor();out=[]
 for n,s in group:
  # Actual portable route, independent of fixture fetch.
  r=e.run(n,s['sample'],'execute')
  v=r.get('result',{})
  rec={'route':n,'status':r.get('status'),'attempted':r.get('attempted'),'detail':r.get('detail'),'result_sha256':r.get('result_sha256'),'result':v,'verified_at':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())}
  print(n,rec['status'],rec['detail'],v.get('returned_count'),flush=True)
  out.append(rec)
  time.sleep(2.7)
  if any(z in str(r) for z in ("HTTP 429","HTTP 403","HTTP 401","rate limit")):break
 return out
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool: rows=[v for a in pool.map(run,groups.values()) for v in a]
(P/'atlas-mission-portable-receipts.json').write_text(json.dumps(rows,indent=2)+'\n')
