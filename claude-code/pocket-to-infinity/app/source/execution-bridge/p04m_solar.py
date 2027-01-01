"""Supplied-input PV engineering estimates; no weather forecasts or device control."""
import math
from pocket_executor import fields,canonical
from science_compute import scalar,vec,check
NAMES={
'physics.solar_plane_of_array':['sun_elevation_deg','sun_azimuth_deg','dni_w_m2','dhi_w_m2','panel_tilt_deg','panel_azimuth_deg','ground_albedo'],
'physics.pv_cell_temperature':['ambient_c','poa_w_m2','noct_c'],
'physics.pv_inverter_clipping':['dc_kw','efficiency','rated_ac_kw','startup_dc_kw'],
}
def compute(route,a):
 fields(a,NAMES[route])
 if route=='physics.solar_plane_of_array':
  elev,az,dni,dhi=[vec(a[k]) for k in NAMES[route][:4]];tilt,pa,alb=[scalar(a[k]) for k in NAMES[route][4:]]
  check(len(elev)==len(az)==len(dni)==len(dhi) and all(-90<=v<=90 for v in elev) and all(0<=v<360 for v in az) and all(0<=v<=1500 for v in dni+dhi) and all(x>0 or d==0 for x,d in zip(elev,dni)) and 0<=tilt<=90 and 0<=pa<360 and 0<=alb<=1)
  t=math.radians(tilt);beam=[];sky=[];ground=[];horizontal=[];cosines=[]
  for el,az0,d,h in zip(elev,az,dni,dhi):
   e=math.radians(el);c=math.sin(e)*math.cos(t)+math.cos(e)*math.sin(t)*math.cos(math.radians(az0-pa));c=min(1,max(-1,c));g=d*max(0,math.sin(e))+h
   beam.append(d*max(0,c) if el>0 else 0);sky.append(h*(1+math.cos(t))/2);ground.append(g*alb*(1-math.cos(t))/2);horizontal.append(g);cosines.append(c)
  r={'poa_w_m2':[x+y+z for x,y,z in zip(beam,sky,ground)],'beam_w_m2':beam,'sky_diffuse_w_m2':sky,'ground_reflected_w_m2':ground,'ghi_w_m2':horizontal,'incidence_cosine':cosines}
 elif route=='physics.pv_cell_temperature':
  amb=vec(a['ambient_c']);g=vec(a['poa_w_m2']);noct=scalar(a['noct_c'])
  check(len(amb)==len(g) and all(-60<=x<=70 for x in amb) and all(0<=x<=2000 for x in g) and 25<=noct<=70)
  r={'cell_temperature_c':[x+(noct-20)*y/800 for x,y in zip(amb,g)]}
 else:
  dc=vec(a['dc_kw']);eta,rate,start=[scalar(a[k]) for k in NAMES[route][1:]]
  check(all(0<=v<=1e6 for v in dc) and 0<eta<=1 and 0<rate<=1e6 and 0<=start<=1e6)
  ac=[];clip=[];conversion=[];idle=[]
  for v in dc:
   if v<start:ac.append(0);clip.append(0);conversion.append(0);idle.append(v)
   else:
    raw=eta*v;output=min(raw,rate);ac.append(output);clip.append(raw-output);conversion.append(v-raw);idle.append(0)
  r={'ac_kw':ac,'clipped_kw':clip,'conversion_loss_kw':conversion,'below_startup_kw':idle,'peak_ac_kw':max(ac)}
 canonical(r);return r
