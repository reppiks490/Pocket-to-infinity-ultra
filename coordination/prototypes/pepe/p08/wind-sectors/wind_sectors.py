"""Exact observed wind-direction sector counts with explicit calm/missing policy."""
from fractions import Fraction as F
import re
def speed(v):
 if type(v) is not str or not re.fullmatch(r"[0-9]{1,6}(?:\.[0-9]{1,6})?",v):raise ValueError("speed decimal")
 return F(v)
def evaluate(a):
 if type(a) is not dict or set(a)!={"sectors","calm_below_mps","records"}:raise ValueError("schema")
 n=a["sectors"];th=speed(a["calm_below_mps"]);rows=a["records"]
 if type(n) is not int or n not in (4,8,12,16,24,36) or type(rows) is not list or len(rows)>1024 or th<=0:raise ValueError("bounds")
 cnt=[0]*n;tot=[F(0)]*n;calm=missing=0;calm_total=F(0)
 for r in rows:
  if type(r) is not dict or set(r)!={"direction_tenths_deg","speed_mps"}:raise ValueError("record")
  d,v=r["direction_tenths_deg"],r["speed_mps"]
  if d is not None and (type(d) is not int or not 0<=d<3600):raise ValueError("direction")
  if v is None:missing+=1;continue
  v=speed(v)
  if v<th:calm+=1;calm_total+=v;continue
  if d is None:missing+=1;continue
  i=((2*n*d+3600)//7200)%n
  cnt[i]+=1;tot[i]+=v
 return dict(records=len(rows),calm=calm,missing=missing,calm_total_mps=str(calm_total),sectors=[dict(index=i,center_degrees=str(F(360*i,n)),count=cnt[i],total_mps=str(tot[i]),mean_mps=str(tot[i]/cnt[i]) if cnt[i] else None) for i in range(n)],scope="Literal observed data only; half-sector ties clockwise; calm excludes direction; no forecast.")
