import random,json,sys,itertools
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor
e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError("Unexpected network")));rng=random.Random(1104);cases=[]
def run(route,args):
 p=e.run(route,args,"plan");assert p["status"]=="READY_TO_TEST" and not p["attempted"],p
 r=e.run(route,args,"execute");assert r["status"]=="EXECUTED",r
 cases.append({"route":route,"args":args,"status":"EXECUTED","result":r["result"]});return r["result"]
def refuse(route,args):
 for mode in ("plan","execute"):
  r=e.run(route,args,mode);assert r["status"]=="REFUSED" and not r["attempted"],r
 cases.append({"route":route,"args":args,"status":"REFUSED"})
from workflow import run_workflow
rng=random.Random(1109)
for _ in range(32):
 n=rng.randint(1,4);d=[rng.randint(1,3) for i in range(n)];edges=[[i,j] for i in range(n) for j in range(i+1,n) if rng.random()<.35];rel=[rng.randint(0,2) for i in range(n)];dead=[rng.randint(2,7) for i in range(n)]
 actual=run('optimize.project_time_windows',{'durations':d,'edges':edges,'releases':rel,'deadlines':dead})
 feasible=[p for p in itertools.product(*(range(rel[i],dead[i]-d[i]+1) for i in range(n))) if all(p[i]+d[i]<=p[j] for i,j in edges)]
 assert actual['feasible']==bool(feasible)
 if feasible:
  assert actual['earliest_start']==[min(p[i] for p in feasible) for i in range(n)]
  assert actual['latest_start']==[max(p[i] for p in feasible) for i in range(n)]
 opts=[[[rng.randint(1,4),rng.randint(0,5)] for j in range(rng.randint(1,3))] for i in range(n)];deadline=rng.randint(2,8)
 actual=run('optimize.project_crash_deadline',{'options':opts,'edges':edges,'deadline':deadline})
 # Enumerate all paths and their length for each duration combination.
 paths=[p for k in range(1,n+1) for p in itertools.permutations(range(n),k) if all([u,v] in edges for u,v in zip(p,p[1:]))]
 found=[]
 for c in itertools.product(*(range(len(o)) for o in opts)):
  z=[opts[i][j][0] for i,j in enumerate(c)];duration=max(sum(z[i] for i in p) for p in paths);cost=sum(opts[i][j][1] for i,j in enumerate(c))
  if duration<=deadline:found.append((cost,duration,list(c)))
 assert actual['feasible']==bool(found)
 if found:assert (actual['cost'],actual['makespan'],actual['choices'])==min(found)
 capacity=rng.randint(1,3);dem=[rng.randint(1,capacity) for i in range(n)]
 actual=run('optimize.project_resource_schedule',{'durations':d,'demands':dem,'capacity':capacity,'edges':edges})
 best=sum(d)
 for p in itertools.product(*(range(sum(d)-z+1) for z in d)):
  if not all(p[i]+d[i]<=p[j] for i,j in edges):continue
  if all(sum(dem[i] for i in range(n) if p[i]<=t<p[i]+d[i])<=capacity for t in range(sum(d))):best=min(best,max(p[i]+d[i] for i in range(n)))
 assert actual['makespan']==best and max(actual['finishes'])==best
 assert actual['resource_load']==[sum(dem[i] for i in range(n) if actual['starts'][i]<=t<actual['finishes'][i]) for t in range(best)] and max(actual['resource_load'])<=capacity
 assert all(actual['finishes'][i]<=actual['starts'][j] for i,j in edges)
 n=rng.randint(2,7);m=[[rng.randint(0,9) for j in range(n)] for i in range(n)];depot=rng.randrange(n)
 actual=run('optimize.delivery_tour',{'costs':m,'depot':depot})
 best=min((sum(m[i][j] for i,j in zip(p,p[1:])),list(p)) for p in ((depot,*t,depot) for t in itertools.permutations(i for i in range(n) if i!=depot)))
 assert actual=={'cost':best[0],'tour':best[1]}
 d=[rng.randint(1,9) for i in range(rng.randint(1,8))];machines=rng.randint(1,3)
 actual=run('optimize.parallel_machine_schedule',{'durations':d,'machines':machines})
 best=min(max(sum(d[i] for i,k in enumerate(p) if k==j) for j in range(machines)) for p in itertools.product(range(machines),repeat=len(d)))
 assert actual['makespan']==best and sorted(sum(actual['machines'],[]))==list(range(len(d))) and actual['loads']==[sum(d[i] for i in p) for p in actual['machines']]
assert run('optimize.project_time_windows',{'durations':[1]*64,'edges':[[i,i+1] for i in range(63)],'releases':[0]*64,'deadlines':[64]*64})['makespan']==64
assert run('optimize.project_crash_deadline',{'options':[[[3,0],[2,1],[1,2]]]*8,'edges':[[i,i+1] for i in range(7)],'deadline':8})['cost']==16
assert run('optimize.project_resource_schedule',{'durations':[16]*8,'demands':[1]*8,'capacity':8,'edges':[]})['makespan']==16
assert run('optimize.delivery_tour',{'costs':[[0 if i==j else 1 for j in range(12)] for i in range(12)],'depot':0})['tour']==list(range(12))+[0]
assert run('optimize.parallel_machine_schedule',{'durations':[100000]*14,'machines':4})['makespan']==400000
for route,a in [
 ('optimize.project_time_windows',{'durations':[2],'edges':[[0,0]],'releases':[0],'deadlines':[3]}),('optimize.project_time_windows',{'durations':[1]*65,'edges':[],'releases':[0]*65,'deadlines':[1]*65}),
 ('optimize.project_crash_deadline',{'options':[[[1,0]]]*9,'edges':[],'deadline':2}),('optimize.project_crash_deadline',{'options':[[[1,-1]]],'edges':[],'deadline':1}),
 ('optimize.project_resource_schedule',{'durations':[1],'demands':[2],'capacity':1,'edges':[]}),('optimize.project_resource_schedule',{'durations':[1]*9,'demands':[1]*9,'capacity':1,'edges':[]}),
 ('optimize.delivery_tour',{'costs':[[0,-1],[1,0]],'depot':0}),('optimize.delivery_tour',{'costs':[[0,1],[1,0]],'depot':2}),
 ('optimize.parallel_machine_schedule',{'durations':[1,True],'machines':2}),('optimize.parallel_machine_schedule',{'durations':[1]*15,'machines':4})]:refuse(route,a)
(root/'p11-graph9-parity.json').write_text(json.dumps(cases,separators=(',',':')))
# Practical four-task release pipeline: expedite minimal cost to deadline; validate time windows and account for limited staff.
edges=[[0,1],[0,2],[1,3],[2,3]]
steps=[{'id':'crash','route':'optimize.project_crash_deadline','arguments':{'options':[[[4,0],[2,3]],[[5,0],[3,4]],[[3,0],[2,2]],[[2,0],[1,2]]],'edges':edges,'deadline':8}},
 {'id':'windows','route':'optimize.project_time_windows','arguments':{'durations':{'$ref':'crash','path':'/durations'},'edges':edges,'releases':[0]*4,'deadlines':[8]*4}},
 {'id':'resource','route':'optimize.project_resource_schedule','arguments':{'durations':{'$ref':'crash','path':'/durations'},'demands':[1,2,2,1],'capacity':2,'edges':edges}}]
res=run_workflow(e,steps,'execute');assert res['status']=='WORKFLOW_EXECUTED',res
out={x['id']:x['receipt']['result'] for x in res['steps']};assert out['crash']['feasible'] and out['windows']['feasible'] and out['resource']['makespan']>8
(root/'p11-graph9-workflow.json').write_text(json.dumps({'steps':steps,'expected':out},separators=(',',':')))
print('Independent exact positives',sum(c['status']=='EXECUTED' for c in cases),'refusals',sum(c['status']=='REFUSED' for c in cases),'3-step project deadline/resource chain PASS',out)
