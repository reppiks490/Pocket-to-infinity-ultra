"""Exact rational controls for the reviewed paired arithmetic module."""
from pathlib import Path
import hashlib,json,math
from fractions import Fraction
assert hashlib.sha256(Path(__file__).with_name("paired.py").read_bytes()).hexdigest()=="b109113263ba8f47fa1e96142ce0a98a070d2984037b218f66ca3aaf04f1f6ff"
from paired import analyze
cases=[("two-scale",[1e9,1e-12]),("negative-scale",[-1e9,-1e-12]),("cancellation",[1e9,1e-12,-1e9]),("repeat-tiny",[1e9]+[1e-12]*498+[-1e9]),("decimal-shifts",None)]
results=[]
for name,values in cases:
 rows=[dict(id=str(i),before=0,after=v) for i,v in enumerate(values)] if values is not None else [dict(id="a",before=0.1,after=0.3),dict(id="b",before=0.3,after=0.1),dict(id="c",before=0,after=1e-12)]
 exact=[Fraction(str(r["after"]))-Fraction(str(r["before"])) for r in rows]
 mean=sum(exact)/len(exact)
 loo=sorted(sum(exact[:i]+exact[i+1:])/(len(exact)-1) for i in range(len(exact)))
 expected=[float(mean),float(loo[0]),float(loo[-1])]
 r=analyze(rows);actual=[r["mean_delta"],*r["leave_one_out_mean_range"]]
 def close(a,b):return math.isclose(a,b,rel_tol=2e-15,abs_tol=0)
 assert all(close(a,b) for a,b in zip(actual,expected)),(name,actual,expected)
 rev=analyze(list(reversed(rows)))
 assert all(close(a,b) for a,b in zip([rev["mean_delta"],*rev["leave_one_out_mean_range"]],actual))
 ds=list(map(float,exact));alt=(math.fsum(ds)-max(ds))/(len(ds)-1)
 results.append(dict(case=name,n=len(rows),expected=expected,actual=actual,reverse_confirmed=True,subtract_total_minus_max=alt,wrong_method_disconfirmed=not close(alt,expected[1])))
assert sum(x["wrong_method_disconfirmed"] for x in results)>=1
print(json.dumps(dict(source_sha256="b109113263ba8f47fa1e96142ce0a98a070d2984037b218f66ca3aaf04f1f6ff",cases=results,criterion="2e-15 relative, no absolute floor; exact rational from displayed decimal values",grade="actual isolated direct arithmetic only"),indent=2,sort_keys=True))
