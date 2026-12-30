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
rng=random.Random(1110)
for _ in range(40):
 n=rng.randint(1,7);jobs=[]
 for i in range(n):
  r=rng.randint(0,5);jobs.append([r,r+rng.randint(1,14),rng.randint(1,4)])
 setup=[[rng.randint(0,3) for j in range(n)] for i in range(n)]
 actual=run('optimize.maintenance_windows',{'jobs':jobs,'setup':setup});valid=[]
 for p in itertools.permutations(range(n)):
  end=0;sch=[]
  for k,i in enumerate(p):
   r,d,t=jobs[i];change=setup[p[k-1]][i] if k else 0;st=max(r,end+change);end=st+t
   if end>d:break
   sch.append([i,st,end,change])
  else:valid.append((end,list(p),sch))
 assert actual['feasible']==bool(valid)
 if valid:
  best=min(valid);assert actual['finish']==best[0] and actual['order']==best[1] and actual['schedule']==best[2]
 n=rng.randint(1,6);m=rng.randint(1,4);b=[]
 for i in range(n):
  start=rng.randint(0,6);b.append([start,start+rng.randint(1,3),rng.randint(1,5)])
 room=[[0,rng.randint(5,10),rng.randint(2,6)] for j in range(m)]
 actual=run('optimize.room_booking_assignment',{'bookings':b,'rooms':room});valid=[]
 for p in itertools.product(range(m),repeat=n):
  if any(not(room[j][0]<=b[i][0] and b[i][1]<=room[j][1] and b[i][2]<=room[j][2]) for i,j in enumerate(p)):continue
  if any(p[i]==p[j] and b[i][0]<b[j][1] and b[j][0]<b[i][1] for i in range(n) for j in range(i+1,n)):continue
  valid.append((sum(room[j][2]-b[i][2] for i,j in enumerate(p)),list(p)))
 assert actual['feasible']==bool(valid)
 if valid:assert (actual['unused_capacity'],actual['room_by_booking'])==min(valid)
 n=rng.randint(2,7);depot=rng.randrange(n);travel=[[rng.randint(0,4) for j in range(n)] for i in range(n)];windows=[]
 for i in range(n):
  start=rng.randint(0,4);windows.append([start,start+rng.randint(4,16)])
 windows[depot]=[0,20];service=[rng.randint(0,2) for i in range(n)];service[depot]=0;actual=run('optimize.delivery_time_windows',{'travel':travel,'windows':windows,'service':service,'depot':depot});valid=[]
 for p in itertools.permutations(i for i in range(n) if i!=depot):
  time=windows[depot][0];order=(depot,*p,depot);cost=0;schedule=[[depot,time,time]]
  for i,j in zip(order,order[1:]):
   cost+=travel[i][j];start=max(time+travel[i][j],windows[j][0])
   if start>windows[j][1]:break
   time=start+service[j];schedule.append([j,start,time])
  else:valid.append((cost,time,list(order),schedule))
 assert actual['feasible']==bool(valid)
 if valid:
  best=min(valid);assert (actual['travel_time'],actual['return_time'],actual['tour'],actual['schedule'])==best
 n=rng.randint(1,7);edges=[[i,j] for i in range(n) for j in range(n) if rng.random()<.25];actual=run('graph.minimum_feedback_edges',{'nodes':n,'edges':edges});best=min(sum(p.index(i)>=p.index(j) for i,j in edges) for p in itertools.permutations(range(n)))
 assert actual['count']==best==len(actual['removed_edges'])
 assert sorted(actual['kept_edges']+actual['removed_edges'])==sorted(edges) and all(actual['order'].index(i)<actual['order'].index(j) for i,j in actual['kept_edges'])
 assert run('graph.minimum_feedback_edges',{'nodes':n,'edges':list(reversed(edges))})==actual
assert run('optimize.maintenance_windows',{'jobs':[[0,4096,1]]*8,'setup':[[0]*8]*8})['finish']==8
assert run('optimize.room_booking_assignment',{'bookings':[[i,i+1,1] for i in range(8)],'rooms':[[0,8,1]]*5})['unused_capacity']==0
assert run('optimize.delivery_time_windows',{'travel':[[0 if i==j else 1 for j in range(9)] for i in range(9)],'windows':[[0,100]]*9,'service':[0]*9,'depot':0})['travel_time']==9
assert run('graph.minimum_feedback_edges',{'nodes':14,'edges':[[i,j] for i in range(14) for j in range(14)]})['count']==14*15//2
for route,a in [
 ('optimize.maintenance_windows',{'jobs':[[0,2,1]],'setup':[[1,2]]}),('optimize.maintenance_windows',{'jobs':[[0,2,1]]*9,'setup':[[0]]}),
 ('optimize.room_booking_assignment',{'bookings':[[1,1,2]],'rooms':[[0,4,2]]}),('optimize.room_booking_assignment',{'bookings':[[0,1,1]],'rooms':[[0,2,1]]*6}),
 ('optimize.delivery_time_windows',{'travel':[[0,1],[1,0]],'windows':[[0,2],[2,1]],'service':[0,1],'depot':0}),('optimize.delivery_time_windows',{'travel':[[0,1],[1,0]],'windows':[[0,2],[0,2]],'service':[1,1],'depot':0}),
 ('graph.minimum_feedback_edges',{'nodes':15,'edges':[]}),('graph.minimum_feedback_edges',{'nodes':2,'edges':[[0,True]]})]:refuse(route,a)
(root/'p11-graph10-parity.json').write_text(json.dumps(cases,separators=(',',':')))
# Software release diagnostic: suggest minimum cycle-breaking edges (never remove externally),
# then calculate deadline/slack on suggested DAG and exact limited-resource schedule.
edges=[[0,1],[1,2],[2,0],[2,3]]
steps=[{'id':'repair','route':'graph.minimum_feedback_edges','arguments':{'nodes':4,'edges':edges}},
 {'id':'window','route':'optimize.project_time_windows','arguments':{'durations':[2,3,1,2],'edges':{'$ref':'repair','path':'/kept_edges'},'releases':[0]*4,'deadlines':[8]*4}},
 {'id':'staff','route':'optimize.project_resource_schedule','arguments':{'durations':[2,3,1,2],'demands':[1,1,2,1],'capacity':2,'edges':{'$ref':'repair','path':'/kept_edges'}}}]
res=run_workflow(e,steps,'execute');assert res['status']=='WORKFLOW_EXECUTED',res
expected={x['id']:x['receipt']['result'] for x in res['steps']};assert expected['repair']['count']==1 and expected['window']['feasible'] and expected['staff']['makespan']<=8
(root/'p11-graph10-workflow.json').write_text(json.dumps({'steps':steps,'expected':expected},separators=(',',':')))
print('Independent exact positives',sum(c['status']=='EXECUTED' for c in cases),'refusals',sum(c['status']=='REFUSED' for c in cases),'3-step software dependency planning chain PASS',expected)
