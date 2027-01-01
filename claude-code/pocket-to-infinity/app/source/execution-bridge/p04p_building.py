"""Steady-state building heat/moisture screening, not certification or frost modeling."""
import math
from pocket_executor import fields,canonical
from science_compute import scalar,vec,check
NAMES={
 'physics.layered_wall_profile':['indoor_c','outdoor_c','thickness_m','conductivity_w_mk','inside_film_m2k_w','outside_film_m2k_w'],
 'physics.surface_condensation_screen':['surface_temperatures_c','dew_point_c','requested_margin_c'],
 'physics.indoor_rh_limit':['indoor_c','surface_temperatures_c','requested_margin_c']
}
def surfaces(v):
 ts=vec(v,64);check(all(0<=x<=60 for x in ts),'Liquid-water screening assumes surface 0–60 C');return ts
def sat(t):return .61094*math.exp(17.625*t/(t+243.04))
def compute(route,a):
 fields(a,NAMES[route])
 if route=='physics.layered_wall_profile':
  ti,to,ri,ro=[scalar(a[k]) for k in ['indoor_c','outdoor_c','inside_film_m2k_w','outside_film_m2k_w']]
  d=vec(a['thickness_m'],32);k=vec(a['conductivity_w_mk'],32)
  check(-60<=ti<=80 and -60<=to<=80 and .001<=ri<=10 and .001<=ro<=10 and len(d)==len(k) and all(.00001<=v<=10 for v in d) and all(.001<=v<=1000 for v in k))
  res=[ri]+[x/y for x,y in zip(d,k)]+[ro];total=math.fsum(res);q=(ti-to)/total
  # Nodes between successive resistance terms. No air leakage, contact resistance, transient heat or bridge.
  T=[ti-q*math.fsum(res[:i]) for i in range(1,len(res))]
  r=dict(total_resistance_m2k_w=total,u_value_w_m2k=1/total,heat_flux_w_m2=q,interface_temperatures_c=T,inside_surface_c=T[0],outside_surface_c=T[-1],assumptions='steady_1d_no_thermal_bridges')
 elif route=='physics.surface_condensation_screen':
  ts=surfaces(a['surface_temperatures_c']);dp=scalar(a['dew_point_c']);m=scalar(a['requested_margin_c']);check(-100<=dp<=60 and 0<=m<=20)
  d=[x-dp for x in ts];status=['CONDENSATION_POSSIBLE' if x<-1e-7 else 'AT_DEW_POINT' if abs(x)<=1e-7 else 'LOW_MARGIN' if x<m else 'ABOVE_MARGIN' for x in d]
  r=dict(margin_c=d,statuses=status,minimum_margin_c=min(d),all_above_requested_margin=all(x>=m and x>1e-7 for x in d),assumptions='liquid_water_screen_uniform_indoor_dew_point')
 else:
  t=scalar(a['indoor_c']);ts=surfaces(a['surface_temperatures_c']);m=scalar(a['requested_margin_c']);check(0<=t<=60 and 0<=m<=20)
  s=min(ts);target=s-m;r=dict(max_relative_humidity=min(1,sat(target)/sat(t)),target_dew_point_c=target,limiting_surface_c=s,assumptions='magnus_water_saturation_approximation')
 canonical(r);return r
