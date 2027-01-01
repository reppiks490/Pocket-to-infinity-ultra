"""Practical energy, telemetry and CAD engineering computations, wave ten."""
import math
from pocket_executor import Refused,fields,canonical
from science_compute import scalar,vec,matrix,check
NAMES={
'physics.ventilation_load':['air_mass_kg_s','outdoor_enthalpy_kj_kg','indoor_enthalpy_kj_kg','outdoor_humidity_ratio','indoor_humidity_ratio'],
'physics.pv_power_profile':['irradiance_w_m2','cell_temperature_c','rated_dc_kw','temperature_coefficient_per_c','inverter_efficiency'],
'physics.battery_energy_balance':['net_power_kw','step_hours','capacity_kwh','initial_kwh','max_charge_kw','max_discharge_kw','charge_efficiency','discharge_efficiency'],
'physics.pump_operating_point':['flow_m3_s','pump_head_m','system_head_m','density_kg_m3','efficiency'],
'signal.psd_band_power':['frequency','psd','band_low','band_high'],
'geometry.mesh_affine_transform':['vertices','matrix','offset'],
'geometry.mesh_vertex_normals':['vertices','faces'],
}
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(u,v):return [u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]]
def integer(v,lo,hi):
 x=scalar(v);check(int(x)==x and lo<=x<=hi);return int(x)
def compute(route,a):
 fields(a,NAMES[route])
 try:
  if route=='physics.ventilation_load':
   m,ho,hi,wo,wi=[scalar(a[k]) for k in NAMES[route]];check(0<=m<=1000 and -100<=ho<=500 and -100<=hi<=500 and 0<=wo<=.2 and 0<=wi<=.2)
   r={'total_load_kw':m*(ho-hi),'moisture_change_kg_h':3600*m*(wo-wi),'enthalpy_difference_kj_kg':ho-hi}
  elif route=='physics.pv_power_profile':
   g=vec(a['irradiance_w_m2']);t=vec(a['cell_temperature_c']);P=scalar(a['rated_dc_kw']);k=scalar(a['temperature_coefficient_per_c']);eta=scalar(a['inverter_efficiency'])
   check(len(g)==len(t) and all(0<=x<=1500 for x in g) and all(-40<=x<=100 for x in t) and 0<=P<=1e6 and -.02<=k<=0 and 0<eta<=1)
   dc=[P*x/1000*max(0,1+k*(y-25)) for x,y in zip(g,t)];ac=[v*eta for v in dc]
   r={'dc_kw':dc,'ac_kw':ac,'peak_ac_kw':max(ac)}
  elif route=='physics.battery_energy_balance':
   v=vec(a['net_power_kw'],128);dt,cap,e,pc,pd,ec,ed=[scalar(a[k]) for k in NAMES[route][1:]]
   check(0<dt<=24 and 0<cap<=1e9 and 0<=e<=cap and 0<=pc<=1e9 and 0<=pd<=1e9 and 0<ec<=1 and 0<ed<=1 and all(abs(x)<=1e9 for x in v))
   states=[e];charge=[];discharge=[];spill=[];unmet=[];loss=[]
   for x in v:
    if x>=0:
     ci=min(x*dt,pc*dt,max(0,cap-e)/ec);di=0;sp=x*dt-ci;un=0;new=min(cap,max(0,e+ci*ec));lo=ci-ci*ec
    else:
     ci=0;di=min(-x*dt,pd*dt,e*ed);sp=0;un=-x*dt-di;new=min(cap,max(0,e-di/ed));lo=di/ed-di
    charge.append(ci);discharge.append(di);spill.append(sp);unmet.append(un);loss.append(lo);e=new;states.append(e)
   r={'state_kwh':states,'charge_input_kwh':charge,'discharge_output_kwh':discharge,'spilled_kwh':spill,'unmet_kwh':unmet,'loss_kwh':loss,'final_kwh':e,'total_unmet_kwh':sum(unmet),'total_spilled_kwh':sum(spill)}
  elif route=='physics.pump_operating_point':
   q=vec(a['flow_m3_s'],128,2);p=vec(a['pump_head_m'],128,2);s=vec(a['system_head_m'],128,2);n=len(q);rho=scalar(a['density_kg_m3']);eta=scalar(a['efficiency'])
   check(len(p)==len(s)==n and all(0<=x<=1000 for x in q) and all(0<=x<=1e5 for x in p+s) and all(q[i]>q[i-1] and p[i]<p[i-1] and s[i]>s[i-1] for i in range(1,n)) and 500<=rho<=1500 and 0<eta<=1)
   d=[x-y for x,y in zip(p,s)];check(d[0]>=0 and d[-1]<=0,'No bracketed operating point')
   i=next(i for i in range(n-1) if d[i]>=0 and d[i+1]<=0);t=d[i]/(d[i]-d[i+1]);flow=q[i]+t*(q[i+1]-q[i]);head=p[i]+t*(p[i+1]-p[i]);power=rho*9.80665*flow*head
   r={'flow_m3_s':flow,'head_m':head,'hydraulic_power_w':power,'input_power_w':power/eta,'interval':[i,i+1]}
  elif route=='signal.psd_band_power':
   f=vec(a['frequency']);p=vec(a['psd']);lo=scalar(a['band_low']);hi=scalar(a['band_high']);check(len(f)==len(p)>=2 and all(x>=0 for x in f+p) and all(f[i]>f[i-1] for i in range(1,len(f))) and f[0]<=lo<hi<=f[-1])
   areas=[]
   for i in range(len(f)-1):
    l=max(lo,f[i]);u=min(hi,f[i+1])
    if u<=l:continue
    slope=(p[i+1]-p[i])/(f[i+1]-f[i]);a0=p[i]+slope*(l-f[i]);a1=p[i]+slope*(u-f[i]);areas.append((u-l)*(a0+a1)/2)
   power=max(0,sum(areas));total=sum((f[i+1]-f[i])*(p[i]+p[i+1])/2 for i in range(len(f)-1))
   r={'band_power':power,'band_rms':math.sqrt(power),'total_power':total,'fraction_of_total':power/total if total else None}
  elif route=='geometry.mesh_affine_transform':
   v=matrix(a['vertices']);m=matrix(a['matrix'],True);o=vec(a['offset'],3,3);check(len(v[0])==3 and len(m)==3)
   det=dot(m[0],cross(m[1],m[2]));scale=max(abs(x) for row in m for x in row);check(scale>0 and abs(det)>1e-12*scale**3,'Singular or ill-conditioned affine transform')
   pts=[[dot(row,p)+o[i] for i,row in enumerate(m)] for p in v];r={'vertices':pts,'determinant':det,'volume_scale':abs(det),'orientation_reversed':det<0,'min':[min(c) for c in zip(*pts)],'max':[max(c) for c in zip(*pts)]}
  elif route=='geometry.mesh_vertex_normals':
   v=matrix(a['vertices']);n=len(v);f=a['faces'];check(len(v[0])==3 and 3<=n<=64 and isinstance(f,list) and 1<=len(f)<=128 and all(isinstance(x,list) and len(x)==3 for x in f))
   f=[[integer(i,0,n-1) for i in face] for face in f];check(all(len(set(x))==3 for x in f) and len({tuple(sorted(x)) for x in f})==len(f))
   sub=lambda p,q:[x-y for x,y in zip(p,q)];normals=[[0.,0.,0.] for _ in v];mag=[0.]*n;areas=[];face_norm=[]
   for i,j,k in f:
    u,w=sub(v[j],v[i]),sub(v[k],v[i]);c=cross(u,w);length=math.hypot(*c);check(length>1e-12*math.hypot(*u)*math.hypot(*w),'Degenerate face');areas.append(length/2);face_norm.append([x/length for x in c])
    for z in (i,j,k):
     normals[z]=[x+y for x,y in zip(normals[z],c)];mag[z]+=length
   for i,x in enumerate(normals):
    length=math.hypot(*x);check(mag[i]>0 and length>1e-12*mag[i],'Unused vertex or canceling normals');normals[i]=[v/length for v in x]
   r={'vertex_normals':normals,'face_normals':face_norm,'face_areas':areas}
  else:raise Refused('Unknown engineering method')
  canonical(r);return r
 except (OverflowError,ZeroDivisionError,ValueError) as e:raise Refused('Numeric result outside safe bounds') from e
