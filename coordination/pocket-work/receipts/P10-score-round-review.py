"""Independent synthetic component-completion arithmetic review, PR679. No personal data."""
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
from fractions import Fraction
from pathlib import Path
import hashlib,json,random,sys,subprocess
root=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(root))
from score_round import evaluate,parse
assert hashlib.sha256((root/"score_round.py").read_bytes()).hexdigest()=="1366d051d8b09591711c2c4aba6513b6548fcb9abac5099ebc3eec83ef6e7618"
r=random.Random(679)
cases=[(89995,100000,"90",2,"half_even"),(1,3,"33.333",2,"half_even"),(885,1000,"89",0,"half_even"),(885,1000,"89",0,"half_up"),(1,10**12,"0.0000000001",6,"half_up"),(10**12-1,10**12,"100",6,"half_even"),(0,1,"0",0,"half_up"),(1,1,"100",6,"half_even")]
for i in range(1024):
 m=r.randint(1,10**12); e=r.randint(0,m); t=str(Decimal(r.randrange(100000001))/Decimal(1000000)); cases.append((e,m,t,r.randrange(7),r.choice(["half_even","half_up"])))
for e,m,t,p,mode in cases:
 a={"earned":e,"maximum":m,"threshold_percent":t,"places":p,"mode":mode}
 got=evaluate(a)
 with localcontext() as ctx:
  ctx.prec=80
  x=Decimal(e)*100/Decimal(m); q=x.quantize(Decimal(1).scaleb(-p),rounding=ROUND_HALF_EVEN if mode=="half_even" else ROUND_HALF_UP)
 exact=e*100*Fraction(1)>=Fraction(t)*m
 shown=q>=Decimal(t)
 assert got=={"percent_exact":str(Fraction(e*100,m)),"threshold_exact":str(Fraction(t)),"display_percent":format(q,f".{p}f"),"meets_exact":exact,"meets_display":shown,"rounding_changes_threshold":exact!=shown,"mode":mode,"places":p},(a,got)
bad=[{"earned":1,"maximum":1,"threshold_percent":"90","places":2,"mode":"half_even"}]
rejections=[dict(bad[0],earned=-1),dict(bad[0],earned=True),dict(bad[0],maximum=0),dict(bad[0],maximum=10**12+1),dict(bad[0],threshold_percent="101"),dict(bad[0],threshold_percent="1e1"),dict(bad[0],threshold_percent="0.0000000000001"),dict(bad[0],places=True),dict(bad[0],places=7),dict(bad[0],mode="other"),dict(bad[0],extra=1)]
for a in rejections:
 try:evaluate(a)
 except ValueError:pass
 else:raise AssertionError(a)
for s in ('{"x":1,"x":2}','NaN',' '*500001):
 try:parse(s)
 except ValueError:pass
 else:raise AssertionError("parser")
run=subprocess.run([sys.executable,"-B",str(root/"score_round.py")],input=(root/"example.json").read_text(),capture_output=True,text=True,check=True)
assert json.loads(run.stdout)==json.loads((root/"example.expected.json").read_text())
print(json.dumps({"source_pr":679,"head":"3c5dae720f15064619de87414904f68a51a03d17","positive":len(cases),"refusals":len(rejections)+3,"cli_exact":True,"oracle":"80-digit Decimal rounding plus integer/rational comparator","scope":"synthetic component-completion percentages, no real scoring records","source_sha256":hashlib.sha256((root/"score_round.py").read_bytes()).hexdigest()},sort_keys=True))
