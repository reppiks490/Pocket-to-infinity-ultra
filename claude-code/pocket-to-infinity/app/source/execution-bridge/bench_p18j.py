import itertools,json,math,random,statistics,time
import p11_graph7_baseline as baseline,p11_graph7 as candidate
from pocket_executor import Executor,digest
from workflow import run_workflow
route='graph.topological_order_count';rng=random.Random(1810)
cases=[{'nodes':1,'edges':[]},{'nodes':1,'edges':[[0,0]]},{'nodes':18,'edges':[]},{'nodes':18,'edges':[[i,i+1] for i in range(0,12,2)]},{'nodes':18,'edges':[[i,i+1] for i in range(17)]},{'nodes':6,'edges':[[0,1],[1,0],[2,3]]},{'nodes':5,'edges':[[0,1],[0,1],[3,4]]}]
for n in range(2,8):
 for _ in range(6):cases.append({'nodes':n,'edges':[[i,j] for i in range(n) for j in range(n) if rng.random()<.14]})
invalid=[{'nodes':0,'edges':[]},{'nodes':19,'edges':[]},{'nodes':2,'edges':[[0,2]]},{'nodes':2,'edges':[[True,1]]}]
def brute(a):
 n=a['nodes'];return sum(all(p.index(i)<p.index(j) for i,j in a['edges']) for p in itertools.permutations(range(n)))
def with_impl(fn,action):
 old=candidate.compute;candidate.compute=fn
 try:return action()
 finally:candidate.compute=old
def run_cases(fn):
 def action():
  e=Executor();return [{'status':r['status'],'result':r.get('result')} for a in cases+invalid for r in [e.run(route,a,'execute')]]
 return with_impl(fn,action)
before=run_cases(baseline.compute);after=run_cases(candidate.compute);assert before==after
assert all(x['status']=='EXECUTED' for x in after[:len(cases)]);assert all(x['status']=='REFUSED' for x in after[len(cases):])
for a,r in zip(cases,after):
 if a['nodes']<=7:assert r['result']['count']==brute(a)
assert after[2]['result']['count']==math.factorial(18)
assert after[3]['result']['count']==math.factorial(18)//2**6
assert after[4]['result']['count']==1
a=cases[3];labels=['task'+str(i) for i in range(a['nodes'])]
steps=[{'id':'count','route':route,'arguments':a},{'id':'order','route':'graph.toposort','arguments':{'nodes':labels,'edges':[[labels[i],labels[j]] for i,j in a['edges']]}},{'id':'report','route':'data.json_pointer','arguments':{'value':{'valid_orders':{'$ref':'count','path':'/count'},'example_order':{'$ref':'order','path':'/order'}},'pointer':''}}]
def project(r):return {'status':r['status'],'steps':[{'id':x['id'],'status':x['receipt']['status'],'result':x['receipt'].get('result')} for x in r['steps']]}
def workflow(fn):return with_impl(fn,lambda:project(run_workflow(Executor(),steps,'execute')))
w0=workflow(baseline.compute);w1=workflow(candidate.compute);assert w0==w1 and w1['status']=='WORKFLOW_EXECUTED'
times={'baseline':[],'candidate':[]}
for i in range(5):
 for name,fn in ([('baseline',baseline.compute),('candidate',candidate.compute)] if i%2==0 else [('candidate',candidate.compute),('baseline',baseline.compute)]):
  start=time.perf_counter();r=workflow(fn);times[name].append((time.perf_counter()-start)*1000);assert r==w1
print(json.dumps({'cases':cases,'invalid':invalid,'expected':before,'workflow_steps':steps,'workflow':w1,'case_hash':digest(before),'workflow_hash':digest(w1),'times_ms':times,'median_ms':{k:statistics.median(v) for k,v in times.items()}},indent=2))
