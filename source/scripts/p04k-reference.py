import json,sys,math,pathlib,random
from decimal import Decimal
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor
from workflow import run_workflow
R=random.Random(1111);rows=[];invalid=[]
def add(route,args,expected): rows.append(dict(route=route,args=args,expected=expected))
def dec(x):return Decimal(str(x))
def floats(x):return [float(v) for v in x]
for i in range(24):
 rain=[R.randrange(0,40) for j in range(12)];area=R.randrange(40,200);f=.75;flush=R.randrange(20,200)
 gross=[dec(x)*area*dec(f) for x in rain];discard=[min(v,flush) for v in gross];net=[v-w for v,w in zip(gross,discard)]
 add('physics.rainwater_capture',dict(rainfall_mm=rain,roof_area_m2=area,runoff_fraction=f,first_flush_l=flush),dict(capture_l=floats(net),discarded_first_flush_l=floats(discard),total_capture_l=float(sum(net))))
 a=[R.randrange(0,200) for j in rain];d=[R.randrange(0,150) for j in rain];cap=200;s=R.randrange(0,cap);start=s;state=[s];spill=[];used=[];missing=[]
 for x,y in zip(a,d):
  # Exhaustive discrete feasible states, maximize admitted then demand served.
  admitted=max(k for k in range(x+1) if s+k<=cap)
  delivered=max(k for k in range(y+1) if s+admitted-k>=0)
  s+=admitted-delivered;state.append(s);spill.append(x-admitted);used.append(delivered);missing.append(y-delivered)
 assert start+sum(a)==s+sum(spill)+sum(used)
 add('physics.water_storage_profile',dict(inflow_l=a,demand_l=d,capacity_l=cap,initial_l=start),dict(state_l=state,overflow_l=spill,served_l=used,unmet_l=missing,total_unmet_l=sum(missing),total_overflow_l=sum(spill),demand_served_fraction=sum(used)/sum(d)))
 outside=[R.randrange(-20,40) for j in rain];inside=20;res=.05;dt=.5
 heating=[dec(max(0,inside-x))*dec(dt)/dec(res)/1000 for x in outside];cooling=[dec(max(0,x-inside))*dec(dt)/dec(res)/1000 for x in outside]
 add('physics.envelope_heat_demand',dict(outside_c=outside,inside_c=inside,resistance_k_per_w=res,step_hours=dt),dict(heating_kwh=floats(heating),cooling_kwh=floats(cooling),total_heating_kwh=float(sum(heating)),total_cooling_kwh=float(sum(cooling))))
 demand=[R.randrange(0,100) for j in rain];cop=[R.randrange(10,40)/10 for j in rain];price=.15
 energy=[dec(q)/dec(c) for q,c in zip(demand,cop)]
 add('physics.heat_pump_energy',dict(thermal_demand_kwh=demand,cop=cop,electricity_price_per_kwh=price),dict(electricity_kwh=floats(energy),total_electricity_kwh=float(sum(energy)),modeled_cost=float(sum(energy)*dec(price)),effective_cop=float(dec(sum(demand))/sum(energy))))
add('physics.water_storage_profile',dict(inflow_l=[0],demand_l=[0],capacity_l=1,initial_l=1),dict(state_l=[1,1],overflow_l=[0],served_l=[0],unmet_l=[0],total_unmet_l=0,total_overflow_l=0,demand_served_fraction=None))
add('physics.heat_pump_energy',dict(thermal_demand_kwh=[0],cop=[3],electricity_price_per_kwh=0),dict(electricity_kwh=[0],total_electricity_kwh=0,modeled_cost=0,effective_cop=None))
add('physics.rainwater_capture',dict(rainfall_mm=[1]*256,roof_area_m2=100,runoff_fraction=1,first_flush_l=0),dict(capture_l=[100]*256,discarded_first_flush_l=[0]*256,total_capture_l=25600))
def match(x,y):
 if isinstance(y,dict):assert set(x)==set(y);[match(x[k],v) for k,v in y.items()]
 elif isinstance(y,list):assert len(x)==len(y);[match(a,b) for a,b in zip(x,y)]
 elif isinstance(y,(int,float)):assert math.isclose(x,y,rel_tol=1e-8,abs_tol=1e-9),(x,y)
 else:assert x==y
e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError('network')))
for row in rows:
 v=e.run(row['route'],row['args'],'execute');assert v['status']=='EXECUTED',v;match(v['result'],row['expected']);row['python_result']=v['result']
cases=json.loads((root/'execution-bridge/galaxy-cases.json').read_text())[-4:]
for case in cases:
 for bad in [case['invalid'],{**case['args'],'extra':1},{**case['args'],next(iter(case['args'])):True},{**case['args'],next(iter(case['args'])):[1]*257}]:
  invalid.append(dict(route=case['route'],args=bad))
for r in invalid:
 for mode in ('plan','execute'):assert e.run(r['route'],r['args'],mode)['status']=='REFUSED',r
(root/'p04k-references.json').write_text(json.dumps({'valid':rows,'invalid':invalid},separators=(',',':'),allow_nan=False))
ref=lambda s,p:{'$ref':s,'path':p}
workflows={
 'rainwater':[{'id':'roof','route':'physics.rainwater_capture','arguments':cases[0]['args']},{'id':'tank','route':'physics.water_storage_profile','arguments':{**cases[1]['args'],'inflow_l':ref('roof','/capture_l')}}],
 'heat':[{'id':'wall','route':'physics.wall_heat','arguments':{'layers':[[.1,.2],[.2,.1]],'area_m2':100,'inside_c':20,'outside_c':10}},{'id':'profile','route':'physics.envelope_heat_demand','arguments':{'outside_c':[0,10,20,30],'inside_c':20,'step_hours':6,'resistance_k_per_w':ref('wall','/resistance_k_per_w')}},{'id':'estimate','route':'physics.heat_pump_energy','arguments':{'thermal_demand_kwh':ref('profile','/heating_kwh'),'cop':[2,3,3,4],'electricity_price_per_kwh':.2}}]}
results={}
for name,steps in workflows.items():
 r=run_workflow(e,steps,'execute');assert r['status']=='WORKFLOW_EXECUTED',r;results[name]={x['id']:x['receipt']['result'] for x in r['steps']}
assert results['rainwater']['tank']['total_unmet_l']==100
assert math.isclose(results['heat']['profile']['total_heating_kwh'],7.2)
assert math.isclose(results['heat']['estimate']['total_electricity_kwh'],3.2)
(root/'p04k-workflows.json').write_text(json.dumps({'workflows':workflows,'expected':results},separators=(',',':')))
print(len(rows),'independent Python positives;',len(invalid),'negative; actual 2 practical chains PASS')
