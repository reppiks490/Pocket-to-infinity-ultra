import json,sys,math,pathlib,random
import numpy as np
from scipy.optimize import brentq
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor
from workflow import run_workflow
R=random.Random(1212);rows=[]
def add(route,args,expected):rows.append(dict(route=route,args=args,expected=expected))
for i in range(24):
 x=np.array([R.uniform(10,50) for _ in range(6)]);c=np.array([R.uniform(.05,.3) for _ in x]);A=float(x@c);S=float(x.sum());V=R.uniform(70,200)
 add('acoustic.absorption_budget',dict(surface_area_m2=x.tolist(),absorption_coefficient=c.tolist()),dict(surface_absorption_m2=(x*c).tolist(),total_surface_m2=S,absorption_area_m2=A,mean_absorption_coefficient=A/S))
 rt=lambda a:.161*V/(S*math.log(S/(S-a)))
 add('acoustic.reverberation_time',dict(volume_m3=V,total_surface_m2=S,absorption_area_m2=A),dict(sabine_seconds=.161*V/A,eyring_seconds=rt(A),mean_absorption_coefficient=A/S))
 target=.7*rt(A) if i%3 else 1.1*rt(A);old=float(c[0]);new=.8;avail=float(x[0]) if i%2 else float(x[0])/4
 reqA=A if target>=rt(A) else brentq(lambda a:rt(a)-target,A,.999*S);req=(reqA-A)/(new-old);use=min(req,avail);final=A+use*(new-old)
 add('acoustic.treatment_area',dict(volume_m3=V,total_surface_m2=S,absorption_area_m2=A,target_seconds=target,existing_coefficient=old,treatment_coefficient=new,available_surface_m2=avail),dict(required_treatment_m2=req,used_treatment_m2=use,final_absorption_area_m2=final,estimated_eyring_seconds=rt(final),target_met=req<=avail))
 levels=[R.uniform(-100,140) for _ in range(8)];want=10*math.log10(sum(10**(v/10) for v in levels))
 add('acoustic.combine_levels',dict(levels_db=levels),dict(combined_level_db=want,source_count=len(levels)))
add('acoustic.combine_levels',dict(levels_db=[60]*256),dict(combined_level_db=60+10*math.log10(256),source_count=256))
add('acoustic.absorption_budget',dict(surface_area_m2=[1]*256,absorption_coefficient=[.5]*256),dict(surface_absorption_m2=[.5]*256,total_surface_m2=256,absorption_area_m2=128,mean_absorption_coefficient=.5))
def match(x,y):
 if isinstance(y,dict):assert set(x)==set(y);[match(x[k],v) for k,v in y.items()]
 elif isinstance(y,list):assert len(x)==len(y);[match(a,b) for a,b in zip(x,y)]
 elif isinstance(y,bool):assert x is y
 elif isinstance(y,(int,float)):assert math.isclose(x,y,rel_tol=1e-8,abs_tol=1e-9),(x,y)
 else:assert x==y
e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError('network')))
for row in rows:
 r=e.run(row['route'],row['args'],'execute');assert r['status']=='EXECUTED',r;match(r['result'],row['expected']);row['python_result']=r['result']
cases=json.loads((root/'execution-bridge/galaxy-cases.json').read_text())[-4:]
invalid=[dict(route=x['route'],args=x['invalid']) for x in cases]
for x in cases:
 invalid.extend([dict(route=x['route'],args={**x['args'],'extra':1}),dict(route=x['route'],args={**x['args'],next(iter(x['args'])):True})])
invalid.extend([dict(route='acoustic.absorption_budget',args=dict(surface_area_m2=[1,2],absorption_coefficient=[.3])),dict(route='acoustic.reverberation_time',args=dict(volume_m3=100,total_surface_m2=100,absorption_area_m2=0)),dict(route='acoustic.treatment_area',args={**cases[2]['args'],'available_surface_m2':150}),dict(route='acoustic.combine_levels',args=dict(levels_db=[0]*257))])
invalid.append(dict(route='acoustic.treatment_area',args={**cases[2]['args'],'existing_coefficient':0,'treatment_coefficient':1e-12}))
for row in invalid:
 for mode in ('plan','execute'):assert e.run(row['route'],row['args'],mode)['status']=='REFUSED',row
(root/'p04l-references.json').write_text(json.dumps({'valid':rows,'invalid':invalid},separators=(',',':'),allow_nan=False))
ref=lambda s,p:{'$ref':s,'path':p}
wf={'room_treatment':[{'id':'budget','route':'acoustic.absorption_budget','arguments':cases[0]['args']},{'id':'before','route':'acoustic.reverberation_time','arguments':{'volume_m3':100,'total_surface_m2':ref('budget','/total_surface_m2'),'absorption_area_m2':ref('budget','/absorption_area_m2')}},{'id':'treatment','route':'acoustic.treatment_area','arguments':{**cases[2]['args'],'total_surface_m2':ref('budget','/total_surface_m2'),'absorption_area_m2':ref('budget','/absorption_area_m2')}},{'id':'after','route':'acoustic.reverberation_time','arguments':{'volume_m3':100,'total_surface_m2':ref('budget','/total_surface_m2'),'absorption_area_m2':ref('treatment','/final_absorption_area_m2')}}]}
results={}
for name,steps in wf.items():
 r=run_workflow(e,steps,'execute');assert r['status']=='WORKFLOW_EXECUTED',r;results[name]={x['id']:x['receipt']['result'] for x in r['steps']}
assert results['room_treatment']['before']['eyring_seconds']>.4 and math.isclose(results['room_treatment']['after']['eyring_seconds'],.4)
(root/'p04l-workflows.json').write_text(json.dumps({'workflows':wf,'expected':results},separators=(',',':')))
print(len(rows),'independent NumPy/SciPy positives;',len(invalid),'negative; real 4-step workflow PASS',results['room_treatment']['treatment'])
