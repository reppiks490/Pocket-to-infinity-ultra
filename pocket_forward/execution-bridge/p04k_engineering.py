"""Bounded planning-only building and rainwater calculations."""
from pocket_executor import fields,canonical
from science_compute import scalar,vec,check
NAMES={
'physics.rainwater_capture':['rainfall_mm','roof_area_m2','runoff_fraction','first_flush_l'],
'physics.water_storage_profile':['inflow_l','demand_l','capacity_l','initial_l'],
'physics.envelope_heat_demand':['outside_c','inside_c','resistance_k_per_w','step_hours'],
'physics.heat_pump_energy':['thermal_demand_kwh','cop','electricity_price_per_kwh'],
}
def compute(route,a):
 fields(a,NAMES[route])
 if route=='physics.rainwater_capture':
  rain=vec(a['rainfall_mm']);area,f,flush=[scalar(a[k]) for k in NAMES[route][1:]]
  check(all(0<=x<=1000 for x in rain) and 0<area<=1e6 and 0<=f<=1 and 0<=flush<=1e9)
  gross=[x*area*f for x in rain];capture=[max(0,x-flush) for x in gross]
  r={'capture_l':capture,'discarded_first_flush_l':[x-y for x,y in zip(gross,capture)],'total_capture_l':sum(capture)}
 elif route=='physics.water_storage_profile':
  x=vec(a['inflow_l']);d=vec(a['demand_l']);cap,s=[scalar(a[k]) for k in NAMES[route][2:]]
  check(len(x)==len(d) and all(0<=v<=1e9 for v in x+d) and 0<cap<=1e9 and 0<=s<=cap)
  state=[s];spill=[];served=[];unmet=[]
  for i,j in zip(x,d):
   overflow=max(0,s+i-cap);available=min(cap,s+i);use=min(j,available);s=available-use
   spill.append(overflow);served.append(use);unmet.append(j-use);state.append(s)
  r={'state_l':state,'overflow_l':spill,'served_l':served,'unmet_l':unmet,'total_unmet_l':sum(unmet),'total_overflow_l':sum(spill),'demand_served_fraction':sum(served)/sum(d) if sum(d) else None}
 elif route=='physics.envelope_heat_demand':
  o=vec(a['outside_c']);inside,R,dt=[scalar(a[k]) for k in NAMES[route][1:]]
  check(all(-100<=v<=100 for v in o) and -50<=inside<=60 and 1e-8<=R<=1e9 and 0<dt<=24)
  q=[(inside-v)/R/1000*dt for v in o];h=[max(0,v) for v in q];c=[max(0,-v) for v in q]
  r={'heating_kwh':h,'cooling_kwh':c,'total_heating_kwh':sum(h),'total_cooling_kwh':sum(c)}
 else:
  d=vec(a['thermal_demand_kwh']);cop=vec(a['cop']);price=scalar(a['electricity_price_per_kwh'])
  check(len(d)==len(cop) and all(0<=v<=1e9 for v in d) and all(.1<=v<=20 for v in cop) and 0<=price<=100)
  e=[x/y for x,y in zip(d,cop)]
  r={'electricity_kwh':e,'total_electricity_kwh':sum(e),'modeled_cost':sum(e)*price,'effective_cop':sum(d)/sum(e) if sum(e) else None}
 canonical(r);return r
