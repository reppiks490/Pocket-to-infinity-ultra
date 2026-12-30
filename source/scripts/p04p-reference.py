import json,sys,math,pathlib,itertools
import numpy as np
from scipy.optimize import brentq
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor
from workflow import run_workflow
W='physics.layered_wall_profile';S='physics.surface_condensation_screen';R='physics.indoor_rh_limit';P='physics.psychrometric_properties'
rows=[]
def add(route,args,expected):rows.append(dict(route=route,args=args,expected=expected))
def wall(tin,tout,thick,k,ri,ro):
 return dict(indoor_c=tin,outdoor_c=tout,thickness_m=thick,conductivity_w_mk=k,inside_film_m2k_w=ri,outside_film_m2k_w=ro)
def wall_oracle(a):
 resistance=[a['inside_film_m2k_w']]+[x/y for x,y in zip(a['thickness_m'],a['conductivity_w_mk'])]+[a['outside_film_m2k_w']]
 n=len(resistance)-1;A=np.zeros((n,n));b=np.zeros(n);g=1/np.array(resistance)
 for j in range(n):
  A[j,j]=g[j]+g[j+1]
  if j:A[j,j-1]=-g[j]
  else:b[j]+=g[j]*a['indoor_c']
  if j+1<n:A[j,j+1]=-g[j+1]
  else:b[j]+=g[j+1]*a['outdoor_c']
 T=np.linalg.solve(A,b);q=g[0]*(a['indoor_c']-T[0]);return dict(total_resistance_m2k_w=sum(resistance),u_value_w_m2k=1/sum(resistance),heat_flux_w_m2=q,interface_temperatures_c=T.tolist(),inside_surface_c=T[0],outside_surface_c=T[-1],assumptions='steady_1d_no_thermal_bridges')
for tin,tout,n in itertools.product([0,18,30],[-10,0,20],[1,2,4]):
 a=wall(tin,tout,[.015,.08,.012,.01][:n],[.2,.04,.8,1.2][:n],.13,.04);add(W,a,wall_oracle(a))
def screen(ts,dp,margin):
 d=[x-dp for x in ts]
 statuses=['CONDENSATION_POSSIBLE' if x<-1e-7 else 'AT_DEW_POINT' if abs(x)<=1e-7 else 'LOW_MARGIN' if x<margin else 'ABOVE_MARGIN' for x in d]
 return dict(margin_c=d,statuses=statuses,minimum_margin_c=min(d),all_above_requested_margin=all(x>=margin for x in d) and all(x>1e-7 for x in d),assumptions='liquid_water_screen_uniform_indoor_dew_point')
for dp,margin in itertools.product([-8,0,8,12],[0,2,5]):
 ts=[max(0,dp-1),max(0,dp),max(0,dp+1),max(0,dp+margin+1)];add(S,dict(surface_temperatures_c=ts,dew_point_c=dp,requested_margin_c=margin),screen(ts,dp,margin))
# Independent inverse dew point numerical root for RH limit.
def inverse(t,surface,margin):
 target=surface-margin
 def dew(rh):
  v=.61094*math.exp(17.625*t/(t+243.04))*rh
  return brentq(lambda x:.61094*math.exp(17.625*x/(x+243.04))-v,-100,80)
 rh=1.0 if target>=t else brentq(lambda rh:dew(rh)-target,.001,1.0)
 return dict(max_relative_humidity=rh,target_dew_point_c=target,limiting_surface_c=surface,assumptions='magnus_water_saturation_approximation')
for t,s,m in itertools.product([10,20,30],[0,5,15,35],[0,2,5]):
 a=dict(indoor_c=t,surface_temperatures_c=[s,s+2],requested_margin_c=m);add(R,a,inverse(t,s,m))
def match(x,y):
 if isinstance(y,dict):assert set(x)==set(y),(x,y);[match(x[k],v) for k,v in y.items()]
 elif isinstance(y,list):assert len(x)==len(y),(x,y);[match(a,b) for a,b in zip(x,y)]
 elif isinstance(y,(int,float)) and not isinstance(y,bool):assert math.isclose(x,y,rel_tol=1e-8,abs_tol=1e-8),(x,y)
 else:assert x==y,(x,y)
e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError('network')))
for row in rows:
 r=e.run(row['route'],row['args'],'execute');assert r['status']=='EXECUTED',r;match(r['result'],row['expected']);row['python_result']=r['result']
w=wall(20,0,[.015,.08],[.2,.04],.13,.04);s=dict(surface_temperatures_c=[10,15],dew_point_c=12,requested_margin_c=2);rh=dict(indoor_c=20,surface_temperatures_c=[12,15],requested_margin_c=2)
invalid=[dict(route=route,args={**a,'extra':1}) for route,a in [(W,w),(S,s),(R,rh)]]
invalid.extend(dict(route=W,args={**w,**d}) for d in [{'thickness_m':[0,.08]},{'conductivity_w_mk':[0,.04]},{'conductivity_w_mk':[.04]},{'inside_film_m2k_w':0},{'outdoor_c':True}])
invalid.extend(dict(route=S,args={**s,**d}) for d in [{'surface_temperatures_c':[-1,10]},{'surface_temperatures_c':[]},{'dew_point_c':61},{'requested_margin_c':-1}])
invalid.extend(dict(route=R,args={**rh,**d}) for d in [{'indoor_c':-2},{'surface_temperatures_c':[-1,5]},{'requested_margin_c':-1},{'requested_margin_c':21}])
for row in invalid:
 for mode in ('plan','execute'):assert e.run(row['route'],row['args'],mode)['status']=='REFUSED',row
(root/'p04p-references.json').write_text(json.dumps({'valid':rows,'invalid':invalid},separators=(',',':'),allow_nan=False))
ref=lambda s,p:{'$ref':s,'path':p}
wf={'envelope_condensation':[{'id':'wall','route':W,'arguments':w},{'id':'moist_air','route':P,'arguments':{'temperature_c':20,'relative_humidity':.65,'pressure_kpa':101.325}},{'id':'screen','route':S,'arguments':{'surface_temperatures_c':[ref('wall','/inside_surface_c')],'dew_point_c':ref('moist_air','/dew_point_c'),'requested_margin_c':2}},{'id':'humidity_limit','route':R,'arguments':{'indoor_c':20,'surface_temperatures_c':[ref('wall','/inside_surface_c')],'requested_margin_c':2}}]}
results={}
for name,steps in wf.items():
 r=run_workflow(e,steps,'execute');assert r['status']=='WORKFLOW_EXECUTED',r;results[name]={x['id']:x['receipt']['result'] for x in r['steps']}
a=results['envelope_condensation'];assert a['screen']['all_above_requested_margin'];assert a['humidity_limit']['max_relative_humidity']>.65
(root/'p04p-workflows.json').write_text(json.dumps({'workflows':wf,'expected':results},separators=(',',':')))
print(len(rows),'independent SciPy/NumPy and liquid-water screen positives;',len(invalid),'negative; actual 4-step workflow PASS',a)
