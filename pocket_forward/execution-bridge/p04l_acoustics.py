"""Planning-only room acoustics models; no exposure, health or music claims."""
import math
from pocket_executor import fields,canonical
from science_compute import scalar,vec,check
NAMES={
'acoustic.absorption_budget':['surface_area_m2','absorption_coefficient'],
'acoustic.reverberation_time':['volume_m3','total_surface_m2','absorption_area_m2'],
'acoustic.treatment_area':['volume_m3','total_surface_m2','absorption_area_m2','target_seconds','existing_coefficient','treatment_coefficient','available_surface_m2'],
'acoustic.combine_levels':['levels_db'],
}
def compute(route,a):
 fields(a,NAMES[route])
 if route=='acoustic.absorption_budget':
  x=vec(a['surface_area_m2']);c=vec(a['absorption_coefficient']);check(len(x)==len(c) and all(0<x0<=1e6 for x0 in x) and all(0<=v<=1 for v in c))
  absorb=[v*w for v,w in zip(x,c)];S=sum(x);A=sum(absorb)
  r={'surface_absorption_m2':absorb,'total_surface_m2':S,'absorption_area_m2':A,'mean_absorption_coefficient':A/S}
 elif route in ('acoustic.reverberation_time','acoustic.treatment_area'):
  V,S,A=[scalar(a[k]) for k in NAMES[route][:3]];check(1e-3<=V<=1e7 and 1e-3<=S<=1e7 and 1e-8<=A<S and A/S<=.999999)
  rt=lambda b:.161*V/(-S*math.log1p(-b/S))
  if route=='acoustic.reverberation_time':r={'sabine_seconds':.161*V/A,'eyring_seconds':rt(A),'mean_absorption_coefficient':A/S}
  else:
   t,old,new,avail=[scalar(a[k]) for k in NAMES[route][3:]];check(.01<=t<=100 and 0<=old<new<=1 and new-old>=1e-8 and 0<=avail<=S and avail*old<=A+1e-10*S and avail*(1-old)<=S-A+1e-10*S)
   target=-S*math.expm1(-.161*V/(S*t));required=max(0,target-A)/(new-old);used=min(required,avail);final=A+used*(new-old)
   check(final/S<=.999999,'Modeled absorption near total; diffuse-field assumptions break down')
   r={'required_treatment_m2':required,'used_treatment_m2':used,'final_absorption_area_m2':final,'estimated_eyring_seconds':rt(final),'target_met':required<=avail+1e-10*max(1,avail)}
 else:
  v=vec(a['levels_db']);check(all(-120<=x<=180 for x in v));mx=max(v)
  r={'combined_level_db':mx+10*math.log10(sum(10**((x-mx)/10) for x in v)),'source_count':len(v)}
 canonical(r);return r
