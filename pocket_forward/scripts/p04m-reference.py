import json,sys,math,pathlib,random
from decimal import Decimal
import numpy as np
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor
from workflow import run_workflow
rng=np.random.default_rng(1313);rows=[]
def add(route,args,expected):rows.append(dict(route=route,args=args,expected=expected))
for i in range(28):
 elev=rng.uniform(-30,90,12);az=rng.uniform(0,359,12);dni=np.where(elev>0,rng.uniform(0,1000,12),0);dhi=rng.uniform(0,200,12);tilt=float(rng.uniform(0,90));pa=float(rng.uniform(0,359));alb=.2
 # Independent ENU vector geometry and projected irradiance.
 e=np.deg2rad(elev);z=np.deg2rad(az);t=math.radians(tilt);p=math.radians(pa)
 normal=np.array([math.sin(t)*math.sin(p),math.sin(t)*math.cos(p),math.cos(t)])
 sun=np.stack([np.cos(e)*np.sin(z),np.cos(e)*np.cos(z),np.sin(e)],axis=1);cosine=np.clip(sun@normal,-1,1);ghi=dni*np.maximum(0,sun[:,2])+dhi
 beam=dni*np.clip(cosine,0,None);sky=dhi*(1+normal[2])/2;ground=ghi*alb*(1-normal[2])/2;poa=beam+sky+ground
 add('physics.solar_plane_of_array',dict(sun_elevation_deg=elev.tolist(),sun_azimuth_deg=az.tolist(),dni_w_m2=dni.tolist(),dhi_w_m2=dhi.tolist(),panel_tilt_deg=tilt,panel_azimuth_deg=pa,ground_albedo=alb),dict(poa_w_m2=poa.tolist(),beam_w_m2=beam.tolist(),sky_diffuse_w_m2=sky.tolist(),ground_reflected_w_m2=ground.tolist(),ghi_w_m2=ghi.tolist(),incidence_cosine=cosine.tolist()))
 amb=rng.integers(-30,45,12).tolist();g=rng.integers(0,1500,12).tolist();noct=45
 temp=[float(Decimal(a)+Decimal(noct-20)*Decimal(w)/Decimal(800)) for a,w in zip(amb,g)]
 add('physics.pv_cell_temperature',dict(ambient_c=amb,poa_w_m2=g,noct_c=noct),dict(cell_temperature_c=temp))
 dc=rng.uniform(0,10,12);eta=.95;rate=4;start=.5;active=dc>=start;raw=np.where(active,dc*eta,0);ac=np.clip(raw,0,rate);clip=raw-ac;idle=np.where(active,0,dc);loss=dc-ac-clip-idle
 assert np.allclose(dc,ac+clip+idle+loss)
 add('physics.pv_inverter_clipping',dict(dc_kw=dc.tolist(),efficiency=eta,rated_ac_kw=rate,startup_dc_kw=start),dict(ac_kw=ac.tolist(),clipped_kw=clip.tolist(),conversion_loss_kw=loss.tolist(),below_startup_kw=idle.tolist(),peak_ac_kw=float(ac.max())))
add('physics.pv_inverter_clipping',dict(dc_kw=[.2]*256,efficiency=1,rated_ac_kw=.1,startup_dc_kw=.2),dict(ac_kw=[.1]*256,clipped_kw=[.1]*256,conversion_loss_kw=[0]*256,below_startup_kw=[0]*256,peak_ac_kw=.1))
add('physics.solar_plane_of_array',dict(sun_elevation_deg=[0,90],sun_azimuth_deg=[0,180],dni_w_m2=[0,900],dhi_w_m2=[0,100],panel_tilt_deg=0,panel_azimuth_deg=180,ground_albedo=1),dict(poa_w_m2=[0,1000],beam_w_m2=[0,900],sky_diffuse_w_m2=[0,100],ground_reflected_w_m2=[0,0],ghi_w_m2=[0,1000],incidence_cosine=[0,1]))
def match(x,y):
 if isinstance(y,dict):assert set(x)==set(y);[match(x[k],v) for k,v in y.items()]
 elif isinstance(y,list):assert len(x)==len(y);[match(a,b) for a,b in zip(x,y)]
 elif isinstance(y,(int,float)):assert math.isclose(x,y,rel_tol=1e-8,abs_tol=1e-9),(x,y)
 else:assert x==y
e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError('network')))
for row in rows:
 r=e.run(row['route'],row['args'],'execute');assert r['status']=='EXECUTED',r;match(r['result'],row['expected']);row['python_result']=r['result']
cases=json.loads((root/'execution-bridge/galaxy-cases.json').read_text())[-3:]
invalid=[dict(route=x['route'],args=x['invalid']) for x in cases]
for x in cases:invalid.extend([dict(route=x['route'],args={**x['args'],'extra':1}),dict(route=x['route'],args={**x['args'],next(iter(x['args'])):True})])
invalid.extend([dict(route='physics.solar_plane_of_array',args={**cases[0]['args'],'ground_albedo':1.1}),dict(route='physics.pv_cell_temperature',args={**cases[1]['args'],'noct_c':15}),dict(route='physics.pv_inverter_clipping',args={**cases[2]['args'],'dc_kw':[1]*257})])
for row in invalid:
 for mode in ('plan','execute'):assert e.run(row['route'],row['args'],mode)['status']=='REFUSED',row
(root/'p04m-references.json').write_text(json.dumps({'valid':rows,'invalid':invalid},separators=(',',':'),allow_nan=False))
ref=lambda s,p:{'$ref':s,'path':p}
wf={'solar_energy':[{'id':'irradiance','route':'physics.solar_plane_of_array','arguments':{'sun_elevation_deg':[0,30,90,30,0],'sun_azimuth_deg':[90,120,180,240,270],'dni_w_m2':[0,600,800,600,0],'dhi_w_m2':[0,100,100,100,0],'panel_tilt_deg':0,'panel_azimuth_deg':180,'ground_albedo':.2}},{'id':'cell','route':'physics.pv_cell_temperature','arguments':{'ambient_c':[20]*5,'poa_w_m2':ref('irradiance','/poa_w_m2'),'noct_c':45}},{'id':'dc','route':'physics.pv_power_profile','arguments':{'irradiance_w_m2':ref('irradiance','/poa_w_m2'),'cell_temperature_c':ref('cell','/cell_temperature_c'),'rated_dc_kw':5,'temperature_coefficient_per_c':-.004,'inverter_efficiency':1}},{'id':'inverter','route':'physics.pv_inverter_clipping','arguments':{'dc_kw':ref('dc','/dc_kw'),'efficiency':.95,'rated_ac_kw':3,'startup_dc_kw':.2}},{'id':'energy','route':'physics.energy_meter_profile','arguments':{'hours':[0,3,6,9,12],'power_kw':ref('inverter','/ac_kw')}}]}
results={}
for name,steps in wf.items():
 r=run_workflow(e,steps,'execute');assert r['status']=='WORKFLOW_EXECUTED',r;results[name]={x['id']:x['receipt']['result'] for x in r['steps']}
assert math.isclose(results['solar_energy']['energy']['total_kwh'],20.058,rel_tol=1e-9)
assert math.isclose(results['solar_energy']['inverter']['clipped_kw'][2],.8795625,rel_tol=1e-9)
(root/'p04m-workflows.json').write_text(json.dumps({'workflows':wf,'expected':results},separators=(',',':')))
print(len(rows),'independent geometry/Decimal/energy balance positives;',len(invalid),'negative; real 5-step energy workflow PASS',results['solar_energy']['energy'])
