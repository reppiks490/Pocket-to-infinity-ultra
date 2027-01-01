"""Before and after exact labeled null. Baseline file copied from manifest-verified source."""
import json,random,time,statistics
import p12g_baseline as baseline,p12g_statistics as candidate
from pocket_executor import Executor,digest
from workflow import run_workflow
route='stats.spearman_permutation_exact';spec=['x','y'];rng=random.Random(1819)
cases=[{'x':list(range(8)),'y':[0,0,0,0,1,1,1,1]}, {'x':[1,1,2,2,3,3,4,4],'y':[0,0,0,1,1,1,2,2]}, {'x':list(range(8)),'y':list(range(8))}]
for n in range(2,9):
 for _ in range(4):
  a={'x':[rng.randrange(4) for i in range(n)],'y':[rng.randrange(3) for i in range(n)]}
  if len(set(a['x']))>1 and len(set(a['y']))>1:cases.append(a)
invalid=[{'x':[1,1],'y':[0,1]},{'x':[1,2,3],'y':[1,2]},{'x':[1,2],'y':[True,False]},{'x':list(range(9)),'y':list(range(9))}]
def ref(id,path):return {'$ref':id,'path':path}
def make():
 steps=[{'id':'rank'+str(i),'route':route,'arguments':a} for i,a in enumerate(cases[:2])]
 steps.append({'id':'score_summary','route':'math.summary','arguments':{'values':[ref('rank0','/rho'),ref('rank1','/rho')]}})
 return steps
def project(r):return {'status':r['status'],'steps':[{'id':x['id'],'status':x['receipt']['status'],'result':x['receipt'].get('result')} for x in r['steps']]}
def with_impl(fn,action):
 old=candidate.compute;candidate.compute=fn
 try:return action()
 finally:candidate.compute=old
def cases_run(fn):
 def run():
  e=Executor();return [{'status':r['status'],'result':r.get('result')} for a in cases+invalid for r in [e.run(route,a,'execute')]]
 return with_impl(fn,run)
base=baseline.compute;new=candidate.compute
before=cases_run(base);after=cases_run(new);assert before==after
assert all(x['status']=='EXECUTED' for x in after[:len(cases)]);assert all(x['status']=='REFUSED' for x in after[len(cases):])
def workflow(fn):
 return with_impl(fn,lambda:project(run_workflow(Executor(),make(),'execute')))
w0=workflow(base);w1=workflow(new);assert w0==w1 and w1['status']=='WORKFLOW_EXECUTED'
times={'baseline':[],'candidate':[]}
for i in range(5):
 for name,fn in ([('baseline',base),('candidate',new)] if i%2==0 else [('candidate',new),('baseline',base)]):
  start=time.perf_counter();r=workflow(fn);times[name].append((time.perf_counter()-start)*1000);assert r==w1
print(json.dumps({'cases':cases,'invalid':invalid,'expected':before,'workflow_steps':make(),'workflow':w1,'case_hash':digest(before),'workflow_hash':digest(w1),'times_ms':times,'median_ms':{k:statistics.median(v) for k,v in times.items()}},indent=2))
