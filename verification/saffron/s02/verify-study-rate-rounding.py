"""Independent decimal half-up controls for reviewed ordinary study rate claims."""
import hashlib,json
from pathlib import Path
from decimal import Decimal,localcontext,ROUND_HALF_UP,ROUND_HALF_EVEN
PIN="f686be0f34fa3fbc8d6c4a559a783e3eb735712e8d8ed71be92bd8edcbf49f9d"
assert hashlib.sha256(Path(__file__).with_name("study_evidence.py").read_bytes()).hexdigest()==PIN
from study_evidence import check_rate
results=[]
with localcontext() as ctx:
 ctx.prec=80
 for n,d,places in [(1,8,0),(1,800,2),(1,2000,1),(999,8000,2),(1001,8000,2),(0,1,6),(1,1,6),(1,3,6),(9999999999,9999999999,0),(1,200000000,6)]:
  x=Decimal(n)*100/Decimal(d);q=Decimal(1).scaleb(-places)
  v=x.quantize(q,rounding=ROUND_HALF_UP);even=x.quantize(q,rounding=ROUND_HALF_EVEN)
  page=f"Count {n}/{d}.";claim=f"{v:.{places}f}%";got=check_rate(page,0,len(page),claim)
  assert got=="consistent",(page,claim,got)
  bad=f"{v+q:.{places}f}%";assert check_rate(page,0,len(page),bad)=="mismatch"
  if even!=v:assert check_rate(page,0,len(page),f"{even:.{places}f}%")=="mismatch"
  results.append(dict(n=n,d=d,places=places,half_up=claim,actual=got,wrong_one_quantum="mismatch",half_even_disconfirmed=even!=v))
 invalid=[]
 for page,claim in [("Count 1/0.","0%"),("Count 2/1.","200%"),("Count -1/8.","12.5%"),("Count 1/8 and 2/8.","12.5%"),("Count 1/8.","12.5% and 13%")]:
  got=check_rate(page,0,len(page),claim);assert got=="unresolved",(page,claim,got)
  invalid.append(dict(page=page,claim=claim,actual=got))
assert any(x["half_even_disconfirmed"] for x in results)
print(json.dumps(dict(source_sha256=PIN,valid=results,unresolved=invalid,grade="actual isolated direct arithmetic; supplied synthetic claims only"),indent=2,sort_keys=True))
