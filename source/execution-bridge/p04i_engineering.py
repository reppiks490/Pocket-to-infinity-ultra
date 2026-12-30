"""Practical bounded local engineering and telemetry calculations; no external I/O."""
import math
from pocket_executor import Refused,fields,canonical
from science_compute import scalar,vec,matrix,check
NAMES={
'signal.design_lowpass_fir':['taps','cutoff_hz','sampling_rate'],
'signal.biquad_filter':['values','numerator','denominator'],
'physics.psychrometric_properties':['temperature_c','relative_humidity','pressure_kpa'],
'physics.heat_exchanger_ntu':['hot_in_c','cold_in_c','hot_capacity_w_k','cold_capacity_w_k','ua_w_k'],
'physics.thermal_zone_profile':['initial_c','outside_c','heat_w','resistance_k_w','capacity_j_k','step_seconds'],
'physics.energy_meter_profile':['hours','power_kw'],
'physics.water_pipe_loss':['length_m','diameter_m','flow_m3_s','roughness_m','density_kg_m3','dynamic_viscosity_pa_s'],
'geometry.closed_mesh_metrics':['vertices','faces'],
}
def integer(v,lo,hi):
 x=scalar(v);check(int(x)==x and lo<=x<=hi);return int(x)
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(u,v):return [u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]]
def compute(route,a):
 fields(a,NAMES[route])
 try:
  if route=='signal.design_lowpass_fir':
   n=integer(a['taps'],3,127);fc=scalar(a['cutoff_hz']);fs=scalar(a['sampling_rate']);check(n%2==1 and 0<fs<=1e9 and 0<fc<fs/2);f=2*fc/fs;mid=(n-1)//2
   h=[(f if k==mid else math.sin(math.pi*f*(k-mid))/(math.pi*(k-mid)))*(.54-.46*math.cos(2*math.pi*k/(n-1))) for k in range(n)];gain=sum(h);check(gain>0)
   r={'coefficients':[v/gain for v in h],'delay_samples':mid,'cutoff_hz':fc,'sampling_rate':fs}
  elif route=='signal.biquad_filter':
   x=vec(a['values']);b=vec(a['numerator'],3,3);c=vec(a['denominator'],3,3);check(c[0]!=0)
   b=[v/c[0] for v in b];p,q=c[1]/c[0],c[2]/c[0]
   # Jury strict stability for real second-order denominator; no automatic response with unstable poles.
   check(abs(q)<1-1e-10 and 1+p+q>1e-10 and 1-p+q>1e-10,'Unstable or near-boundary denominator')
   y=[]
   for i,z in enumerate(x):y.append(b[0]*z+(b[1]*x[i-1]-p*y[i-1] if i>=1 else 0)+(b[2]*x[i-2]-q*y[i-2] if i>=2 else 0))
   r={'values':y}
  elif route=='physics.psychrometric_properties':
   t=scalar(a['temperature_c']);rh=scalar(a['relative_humidity']);p=scalar(a['pressure_kpa']);check(-20<=t<=60 and 0<rh<=1 and 60<=p<=110)
   # Magnus water saturation approximation and ideal moist-air mass/enthalpy relations.
   sat=.61094*math.exp(17.625*t/(t+243.04));v=rh*sat;check(v<p);g=math.log(v/.61094);dew=243.04*g/(17.625-g);w=.62198*v/(p-v)
   r={'saturation_vapor_pressure_kpa':sat,'vapor_pressure_kpa':v,'dew_point_c':dew,'humidity_ratio_kg_kg':w,'enthalpy_kj_kg_dry_air':1.006*t+w*(2501+1.86*t)}
  elif route=='physics.heat_exchanger_ntu':
   th,tc,hh,hc,ua=[scalar(a[k]) for k in NAMES[route]];check(-100<=tc<=th<=200 and hh>0 and hc>0 and ua>=0)
   lo,hi=min(hh,hc),max(hh,hc);cr=lo/hi;ntu=ua/lo
   if 1-cr<1e-10:eff=ntu/(1+ntu)
   else:
    z=-math.expm1(-ntu*(1-cr));eff=z/((1-cr)+cr*z)
   q=eff*lo*(th-tc);r={'effectiveness':eff,'heat_w':q,'hot_out_c':th-q/hh,'cold_out_c':tc+q/hc,'ntu':ntu}
  elif route=='physics.thermal_zone_profile':
   x=scalar(a['initial_c']);outs=vec(a['outside_c'],128);heats=vec(a['heat_w'],128);R=scalar(a['resistance_k_w']);C=scalar(a['capacity_j_k']);h=scalar(a['step_seconds'])
   check(-100<=x<=200 and len(outs)==len(heats) and all(-100<=v<=200 for v in outs) and 0<R<=1000 and 0<C<=1e12 and 0<h<=86400 and R*C>0)
   k=-math.expm1(-h/(R*C));states=[x];storage=[];external=[];input_energy=[]
   for out,P in zip(outs,heats):
    new=x+(out+R*P-x)*k;d=C*(new-x)/3600000;w=P*h/3600000;storage.append(d);external.append(d-w);input_energy.append(w);x=new;states.append(new)
   r={'temperatures_c':states,'input_energy_kwh':input_energy,'storage_change_kwh':storage,'envelope_energy_kwh':external,'final_c':x,'total_input_kwh':sum(input_energy)}
  elif route=='physics.energy_meter_profile':
   hours=vec(a['hours']);p=vec(a['power_kw']);n=len(hours);check(n==len(p) and n>=2 and all(0<=v<=1e9 for v in p));h=[hours[i+1]-hours[i] for i in range(n-1)];check(all(v>0 for v in h) and sum(h)<=8784)
   e=[h[i]*(p[i]+p[i+1])/2 for i in range(n-1)];total=sum(e)
   r={'interval_energy_kwh':e,'total_kwh':total,'duration_hours':sum(h),'average_kw':total/sum(h),'sample_peak_kw':max(p)}
  elif route=='physics.water_pipe_loss':
   L,D,Q,k,rho,mu=[scalar(a[x]) for x in NAMES[route]];check(0<L<=1e6 and 1e-4<=D<=100 and 0<=Q<=1000 and 0<=k<D/10 and 500<=rho<=1500 and 1e-5<=mu<=1)
   v=Q/(math.pi*D*D/4);Re=rho*v*D/mu
   if Re==0:f=0.;regime='zero'
   elif Re<=2300:f=64/Re;regime='laminar'
   else:
    check(4000<=Re<=1e8,'Transition or correlation limit')
    f=.25/(math.log10(k/(3.7*D)+5.74/Re**.9)**2);regime='turbulent_approx'
   dp=f*(L/D)*rho*v*v/2;r={'velocity_m_s':v,'reynolds':Re,'darcy_factor':f,'pressure_loss_pa':dp,'head_loss_m':dp/(rho*9.80665),'regime':regime}
  elif route=='geometry.closed_mesh_metrics':
   v=matrix(a['vertices']);n=len(v);faces=a['faces'];check(4<=n<=64 and len(v[0])==3 and isinstance(faces,list) and 4<=len(faces)<=128 and all(isinstance(f,list) and len(f)==3 for f in faces))
   faces=[[integer(i,0,n-1) for i in f] for f in faces];check(all(len(set(f))==3 for f in faces));check(len({tuple(sorted(f)) for f in faces})==len(faces),'Duplicate faces')
   sub=lambda a,b:[x-y for x,y in zip(a,b)];ref=v[0];p=[sub(x,ref) for x in v];scale=max(math.hypot(*x) for x in p);check(scale>0)
   edges={};areas=[];vol=[];cent=[]
   for k,(i,j,l) in enumerate(faces):
    area=math.hypot(*cross(sub(p[j],p[i]),sub(p[l],p[i])))/2;check(area>1e-12*scale*scale,'Degenerate face');areas.append(area)
    for x,y in ((i,j),(j,l),(l,i)):edges.setdefault(tuple(sorted((x,y))),[]).append((x,y,k))
    q=dot(p[i],cross(p[j],p[l]))/6;vol.append(q);cent.append([(p[i][d]+p[j][d]+p[l][d])/4 for d in range(3)])
   check(set(sum(faces,[]))==set(range(n)),'Unused vertices')
   check(all(len(e)==2 and e[0][:2]==e[1][:2][::-1] for e in edges.values()),'Not closed consistently oriented mesh')
   adj=[set() for _ in faces]
   for e in edges.values():i,j=e[0][2],e[1][2];adj[i].add(j);adj[j].add(i)
   q=[0];seen={0}
   for i in q:
    for j in adj[i]-seen:seen.add(j);q.append(j)
   check(len(seen)==len(faces),'Disconnected mesh');V=sum(vol);check(abs(V)>1e-12*scale**3,'Unresolved signed volume')
   r={'volume':abs(V),'surface_area':sum(areas),'centroid':[ref[d]+sum(w*x[d] for w,x in zip(vol,cent))/V for d in range(3)],'faces':len(faces),'orientation':'outward' if V>0 else 'inward','topology':'closed_edge_manifold_connected; self_intersections_not_tested'}
  else:raise Refused('Unknown engineering route')
  canonical(r);return r
 except (OverflowError,ZeroDivisionError,ValueError) as e:raise Refused('Numeric result outside safe bounds') from e
