import concurrent.futures,json,time,sys,os,threading
from collections import defaultdict
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path.insert(0,str(Path(os.environ.get('POCKET_CLEAN_ROOT',str(P)))/'execution-bridge'))
from pocket_executor import Executor
specs=json.loads((P/'p02w14-candidates.json').read_text())
e=Executor()
bas=e.run('pocket.overview',{},'execute')
assert bas.get('status')=='EXECUTED',bas
groups=defaultdict(list)
receipt_lock=threading.Lock()
for n,s in specs.items():groups[s['origin']].append((n,s))
def run(group):
 e=Executor();out=[]
 for n,s in group:
  # Actual portable route, independent of fixture fetch.
  r=e.run(n,s['sample'],'execute')
  v=r.get('result',{})
  rec={'route':n,'status':r.get('status'),'attempted':r.get('attempted'),'detail':r.get('detail'),'result_sha256':r.get('result_sha256'),'result':v,'verified_at':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())}
  with receipt_lock, (P/'p02w14-portable-receipts.ndjson').open('a',encoding='utf-8') as f:
   f.write(json.dumps(rec)+'\n');f.flush();os.fsync(f.fileno())
  print(n,rec['status'],rec['detail'],v.get('returned_count'),flush=True)
  out.append(rec)
  time.sleep(max(5.5,s.get("minimum_interval_ms",0)/1000+0.2))
  if any(z in str(r) for z in ("HTTP 429","HTTP 403","HTTP 401","rate limit")):break
 return out
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool: rows=[v for a in pool.map(run,groups.values()) for v in a]
(P/'p02w14-portable-receipts.json').write_text(json.dumps(rows,indent=2)+'\n')
