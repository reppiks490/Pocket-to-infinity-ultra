import hashlib,json,platform
from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal,localcontext
from measure_ops import convert
from portable_lattice.l18.intervals.bounds_audit import audit
p=Path(__file__).parent
def sha(name):return hashlib.sha256((p/name).read_bytes()).hexdigest()
def row(s,lo,hi,unit):
 return dict(measurement_id="synthetic",source_id=s,revision_id="1",window_start="2026-01-01T00:00:00Z",window_end="2026-01-01T00:01:00Z",lower=lo,upper=hi,unit=unit)
def finite(v):
 d=v.denominator
 for k in (2,5):
  while d%k==0:d//=k
 if d!=1:raise ValueError("nonterminating exact decimal")
 with localcontext() as ctx:
  ctx.prec=100
  return format(Decimal(v.numerator)/Decimal(v.denominator),"f")
def normalize(rows,target):
 result=[];details=[]
 for r in rows:
  n=dict(r,unit=target)
  for field in ("lower","upper"):
   q=convert({"value":r[field],"from_unit":r["unit"],"to_unit":target,"places":2})["converted"]
   v=F(int(q["numerator"]),int(q["denominator"]))
   details.append({"source":r["source_id"],"endpoint":field,"exact":str(v),"display":q["display"]})
   n[field]=finite(v)
  result.append(n)
 return result,details
def project(o):
 return [{"unit":g["unit"],"qualified":g["qualified"],"intersection":g["intersection"],"gap":g["gap"],"pair_counts":g["pair_counts"]} for g in o["groups"]]
rows=[]
t=[row("a","0","10","C"),row("b","32","50","F")]
want=[{"unit":u,"qualified":False,"intersection":None,"gap":None,"pair_counts":None} for u in ("C","F")]
actual=project(audit(t));assert actual==want;rows.append({"id":"raw-literal-unit-separation","args":{"claims":t},"expected":want,"actual":actual,"pass_":True})
n,details=normalize(t,"K")
want=[{"unit":"K","qualified":True,"intersection":{"lower":"273.15","upper":"283.15"},"gap":"0","pair_counts":{"total":1,"overlap":1,"touching":0,"disjoint":0}}]
actual=project(audit(n));assert actual==want;rows.append({"id":"exact-affine-conversion-then-compare","args":{"claims":t,"target":"K","normalized":n},"conversion":details,"expected":want,"actual":actual,"pass_":True})
t=[row("a","0","1","mm"),row("b","0.100000000001","0.200000000001","cm")]
n,details=normalize(t,"mm")
want=[{"unit":"mm","qualified":True,"intersection":None,"gap":"0.00000000001","pair_counts":{"total":1,"overlap":0,"touching":0,"disjoint":1}}]
actual=project(audit(n));assert actual==want
assert details[1]["display"]==details[2]["display"]=="1.00"
rows.append({"id":"rounding-would-hide-length-gap","args":{"claims":t,"target":"mm","normalized":n},"conversion":details,"expected":want,"actual":actual,"pass_":True})
t=[row("a","33","34","F"),row("b","0","1","C")]
try:normalize(t,"C");actual="accepted"
except ValueError as e:actual=str(e)
want="nonterminating exact decimal";assert actual==want
rows.append({"id":"nonterminating-decimal-handoff-refusal","args":{"claims":t,"target":"C"},"expected":want,"actual":actual,"pass_":True,"grade":"Saffron bridge refusal; neither target defect nor native integrated adapter"})
print(json.dumps({"target_commit":"275c992cd6a5068fb48bbdfd4b46c2693712e07e","conversion_commit":"a95d82db1019157b0c17f49c13caba6b03be8b21","target_sha256":sha("portable_lattice/l18/intervals/bounds_audit.py"),"dependency_sha256":sha("portable_lattice/l18/reconcile.py"),"conversion_sha256":sha("measure_ops.py"),"python":platform.python_version(),"cases":rows,"passed":len(rows),"scope":"Actual isolated explicit composition of reviewed functions, synthetic only; not native integration. Preserve original source units, exact rational conversion, refuse nonterminating serialization rather than round. No calibration or measurement truth claim."},indent=2))
