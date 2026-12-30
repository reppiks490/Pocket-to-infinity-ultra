import sys,json,concurrent.futures
sys.path.insert(0,'execution-bridge')
from pocket_executor import Executor
from collections import defaultdict
cases=json.load(open('p03-cases.json'));groups=defaultdict(list)
for k,a in cases.items():groups[k.split('.')[0]].append((k,a))
def go(group):
 out=[];e=Executor()
 for k,a in group:
  r=e.run(k,a,'execute');v={'route':k,'status':r['status'],'detail':r.get('detail'),'hash':r.get('result_sha256'),'provider':r.get('result',{}).get('provider'),'tool':r.get('result',{}).get('upstream_tool'),'bytes':len(json.dumps(r.get('result',{})).encode())};out.append(v);print('PY LIVE',k,r['status'],r.get('detail',''),flush=True)
 return out
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex: rows=[r for batch in ex.map(go,groups.values()) for r in batch]
open('p03-python-receipts.json','w').write(json.dumps(rows,indent=2)+'\n')
