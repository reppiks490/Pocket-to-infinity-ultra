import json,sys,math,pathlib
import numpy as np
from scipy.integrate import trapezoid
from scipy.optimize import brentq
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor
from workflow import run_workflow
rng=np.random.default_rng(91010);rows=[]
def add(r,a,e):rows.append(dict(route=r,args=a,expected=e))
for i in range(12):
 m=1+i/10;h0=50+i;h1=30.;w0=.01;w1=.005
 add('physics.ventilation_load',{'air_mass_kg_s':m,'outdoor_enthalpy_kj_kg':h0,'indoor_enthalpy_kj_kg':h1,'outdoor_humidity_ratio':w0,'indoor_humidity_ratio':w1},{'total_load_kw':m*(h0-h1),'moisture_change_kg_h':3600*m*(w0-w1),'enthalpy_difference_kj_kg':h0-h1})
 g=rng.uniform(0,1200,8);t=rng.uniform(-15,80,8);P=5.;k=-.004;eta=.96;dc=P*g/1000*np.clip(1+k*(t-25),0,None);ac=dc*eta
 add('physics.pv_power_profile',{'irradiance_w_m2':g.tolist(),'cell_temperature_c':t.tolist(),'rated_dc_kw':P,'temperature_coefficient_per_c':k,'inverter_efficiency':eta},{'dc_kw':dc.tolist(),'ac_kw':ac.tolist(),'peak_ac_kw':float(max(ac))})
 # Enumerate constraints from independent state change then compare all energy channels.
 v=rng.uniform(-5,5,8);dt=.5;cap=4.;e=2.;pc=2.;pd=3.;ec=.9;ed=.85;states=[e];charge=[];dis=[];spill=[];unmet=[];loss=[]
 for x in v:
  proposed=e+max(x,0)*dt*ec+min(x,0)*dt/ed
  lower=max(0,e-pd*dt/ed);upper=min(cap,e+pc*dt*ec);new=float(np.clip(proposed,lower,upper))
  c=max(0,new-e)/ec;d=max(0,e-new)*ed;charge.append(c);dis.append(d);spill.append(max(0,x*dt)-c);unmet.append(max(0,-x*dt)-d);loss.append(c-d-(new-e));e=new;states.append(e)
 add('physics.battery_energy_balance',{'net_power_kw':v.tolist(),'step_hours':dt,'capacity_kwh':cap,'initial_kwh':2,'max_charge_kw':pc,'max_discharge_kw':pd,'charge_efficiency':ec,'discharge_efficiency':ed},{'state_kwh':states,'charge_input_kwh':charge,'discharge_output_kwh':dis,'spilled_kwh':spill,'unmet_kwh':unmet,'loss_kwh':loss,'final_kwh':e,'total_unmet_kwh':sum(unmet),'total_spilled_kwh':sum(spill)})
 q=np.linspace(0,.08,9);p=50+2*i-600*q;s=2+500*q;flow=brentq(lambda x:np.interp(x,q,p-s),q[0],q[-1]);head=float(np.interp(flow,q,p));power=1000*9.80665*flow*head;interval=int(np.searchsorted(q,flow,side='right')-1)
 if flow in q:interval=max(0,int(np.searchsorted(q,flow))-1)
 add('physics.pump_operating_point',{'flow_m3_s':q.tolist(),'pump_head_m':p.tolist(),'system_head_m':s.tolist(),'density_kg_m3':1000,'efficiency':.8},{'flow_m3_s':flow,'head_m':head,'hydraulic_power_w':power,'input_power_w':power/.8,'interval':[interval,interval+1]})
 f=np.cumsum(rng.uniform(.1,1,10));p=rng.uniform(0,4,10);lo,hi=f[1]+.01,f[-2]-.01;z=np.r_[lo,f[(f>lo)&(f<hi)],hi];bp=float(trapezoid(np.interp(z,f,p),z));total=float(trapezoid(p,f))
 add('signal.psd_band_power',{'frequency':f.tolist(),'psd':p.tolist(),'band_low':float(lo),'band_high':float(hi)},{'band_power':bp,'band_rms':math.sqrt(bp),'total_power':total,'fraction_of_total':bp/total})
 v=rng.normal(size=(8,3));M=np.diag([1+i*.1,2,3]);M[0,1]=.1;M[1,1]*=(-1)**i;o=rng.normal(size=3);pts=v@M.T+o;det=float(np.linalg.det(M))
 add('geometry.mesh_affine_transform',{'vertices':v.tolist(),'matrix':M.tolist(),'offset':o.tolist()},{'vertices':pts.tolist(),'determinant':det,'volume_scale':abs(det),'orientation_reversed':det<0,'min':pts.min(axis=0).tolist(),'max':pts.max(axis=0).tolist()})
 v=np.array([[0,0,0],[1+i,0,0],[0,2,0],[0,0,3]],float)+rng.normal(size=3);faces=np.array([[0,2,1],[0,1,3],[0,3,2],[1,2,3]]);c=np.cross(v[faces[:,1]]-v[faces[:,0]],v[faces[:,2]]-v[faces[:,0]]);length=np.linalg.norm(c,axis=1);normals=np.zeros_like(v);np.add.at(normals,faces.ravel(),np.repeat(c,3,axis=0));normals/=np.linalg.norm(normals,axis=1)[:,None]
 add('geometry.mesh_vertex_normals',{'vertices':v.tolist(),'faces':faces.tolist()},{'vertex_normals':normals.tolist(),'face_normals':(c/length[:,None]).tolist(),'face_areas':(length/2).tolist()})
add('physics.battery_energy_balance',{'net_power_kw':[10,-10],'step_hours':1,'capacity_kwh':4,'initial_kwh':0,'max_charge_kw':10,'max_discharge_kw':10,'charge_efficiency':.5,'discharge_efficiency':.5},{'state_kwh':[0,4,0],'charge_input_kwh':[8,0],'discharge_output_kwh':[0,2],'spilled_kwh':[2,0],'unmet_kwh':[0,8],'loss_kwh':[4,2],'final_kwh':0,'total_unmet_kwh':8,'total_spilled_kwh':2})
add('signal.psd_band_power',{'frequency':[0,1],'psd':[0,0],'band_low':0,'band_high':1},{'band_power':0,'band_rms':0,'total_power':0,'fraction_of_total':None})
def match(x,y):
 if isinstance(y,dict):assert set(x)==set(y);[match(x[k],v) for k,v in y.items()]
 elif isinstance(y,list):assert len(x)==len(y);[match(a,b) for a,b in zip(x,y)]
 elif isinstance(y,(int,float)):assert math.isclose(x,y,rel_tol=1e-8,abs_tol=1e-9),(x,y)
 else:assert x==y,(x,y)
e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError('network')))
for row in rows:
 r=e.run(row['route'],row['args'],'execute');assert r['status']=='EXECUTED',r;match(r['result'],row['expected']);row['python_result']=r['result']
cases=json.loads((root/'execution-bridge/galaxy-cases.json').read_text())[-7:]
invalid=[dict(route=x['route'],args=x['invalid']) for x in cases]+[
dict(route='physics.ventilation_load',args={'air_mass_kg_s':1,'outdoor_enthalpy_kj_kg':60,'indoor_enthalpy_kj_kg':40,'outdoor_humidity_ratio':.3,'indoor_humidity_ratio':.005}),
dict(route='physics.pv_power_profile',args={'irradiance_w_m2':[1,2],'cell_temperature_c':[25],'rated_dc_kw':5,'temperature_coefficient_per_c':-.004,'inverter_efficiency':.96}),
dict(route='physics.battery_energy_balance',args={'net_power_kw':[1],'step_hours':1,'capacity_kwh':4,'initial_kwh':5,'max_charge_kw':1,'max_discharge_kw':1,'charge_efficiency':.9,'discharge_efficiency':.9}),
dict(route='physics.pump_operating_point',args={'flow_m3_s':[0,.01,.02],'pump_head_m':[20,20,10],'system_head_m':[5,10,15],'density_kg_m3':1000,'efficiency':.8}),
dict(route='signal.psd_band_power',args={'frequency':[0,0,1],'psd':[1,1,1],'band_low':0,'band_high':1}),
dict(route='geometry.mesh_vertex_normals',args={'vertices':[[0,0,0],[1,0,0],[0,1,0],[2,2,2]],'faces':[[0,1,2]]})
]
for row in invalid:
 for mode in ('plan','execute'):assert e.run(row['route'],row['args'],mode)['status']=='REFUSED',row
(root/'p04j-references.json').write_text(json.dumps({'valid':rows,'invalid':invalid},separators=(',',':'),allow_nan=False))
ref=lambda s,p:{'$ref':s,'path':p}
workflows={
'ventilation':[{'id':'out','route':'physics.psychrometric_properties','arguments':{'temperature_c':35,'relative_humidity':.6,'pressure_kpa':101.325}},{'id':'inside','route':'physics.psychrometric_properties','arguments':{'temperature_c':24,'relative_humidity':.5,'pressure_kpa':101.325}},{'id':'load','route':'physics.ventilation_load','arguments':{'air_mass_kg_s':1,'outdoor_enthalpy_kj_kg':ref('out','/enthalpy_kj_kg_dry_air'),'indoor_enthalpy_kj_kg':ref('inside','/enthalpy_kj_kg_dry_air'),'outdoor_humidity_ratio':ref('out','/humidity_ratio_kg_kg'),'indoor_humidity_ratio':ref('inside','/humidity_ratio_kg_kg')}}],
'pv':[{'id':'pv','route':'physics.pv_power_profile','arguments':{'irradiance_w_m2':[0,500,1000,500,0],'cell_temperature_c':[25,35,45,35,25],'rated_dc_kw':5,'temperature_coefficient_per_c':-.004,'inverter_efficiency':.96}},{'id':'energy','route':'physics.energy_meter_profile','arguments':{'hours':[0,3,6,9,12],'power_kw':ref('pv','/ac_kw')}}],
'mesh':[{'id':'scale','route':'geometry.mesh_affine_transform','arguments':{'vertices':[[0,0,0],[1,0,0],[0,1,0],[0,0,1]],'matrix':[[2,0,0],[0,2,0],[0,0,2]],'offset':[1,2,3]}},{'id':'metrics','route':'geometry.closed_mesh_metrics','arguments':{'vertices':ref('scale','/vertices'),'faces':[[0,2,1],[0,1,3],[0,3,2],[1,2,3]]}},{'id':'normals','route':'geometry.mesh_vertex_normals','arguments':{'vertices':ref('scale','/vertices'),'faces':[[0,2,1],[0,1,3],[0,3,2],[1,2,3]]}}],
'band':[{'id':'psd','route':'signal.welch_psd','arguments':{'values':np.sin(2*np.pi*4*np.arange(64)/32).tolist(),'sampling_rate':32,'segment_length':32,'overlap':0}},{'id':'band','route':'signal.psd_band_power','arguments':{'frequency':ref('psd','/frequency'),'psd':ref('psd','/psd'),'band_low':2,'band_high':6}}]}
results={}
for name,steps in workflows.items():
 r=run_workflow(e,steps,'execute');assert r['status']=='WORKFLOW_EXECUTED',r;results[name]={x['id']:x['receipt']['result'] for x in r['steps']}
assert results['ventilation']['load']['total_load_kw']>30
assert math.isclose(results['pv']['energy']['total_kwh'],27.072)
assert math.isclose(results['mesh']['metrics']['volume'],8/6)
assert results['band']['band']['fraction_of_total']>.99
(root/'p04j-workflows.json').write_text(json.dumps({'workflows':workflows,'expected':results},separators=(',',':')))
print(len(rows),'independent Python positives;',len(invalid),'negative; 4 actual practical workflows PASS')
