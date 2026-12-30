import concurrent.futures,time,json,sys
from pathlib import Path
from collections import defaultdict
root=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor
spec=json.loads((root/'wave11-candidate-specs.json').read_text())
groups=defaultdict(list)
for k,v in spec.items():groups[v['origin']].append((k,v))
def run(rows):
 e=Executor(); out=[]
 for k,v in rows:
  r=e.run(k,v['sample'],'execute')
  records=r.get('result',{}).get('records')
  row=records[0] if isinstance(records,list) and records else records
  a={'route':k,'status':r['status'],'hash':r.get('result_sha256'),'count':r.get('result',{}).get('returned_count'),'detail':r.get('detail'),'projected_keys':list(row) if isinstance(row,dict) else []}
  if k=='depsdev.download_stats' and not (isinstance(row,dict) and ('downloads30Days' in row or 'totalDownloads' in row)):a['status']='MISSING_ESSENTIAL_FIELD'
  if k=='depsdev.requirements' and not (isinstance(row,dict) and 'npm' in row):a['status']='MISSING_ESSENTIAL_FIELD'
  out.append(a);print(a,flush=True);time.sleep(1.6)
  if r['status']!='EXECUTED' and any(z in str(r) for z in ['rate limit','HTTP 403','HTTP 401']):break
 return out
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as p:
 rows=[v for a in p.map(run,groups.values()) for v in a]
(root/'wave11-portable-verification.json').write_text(json.dumps(rows,indent=2)+'\n')
