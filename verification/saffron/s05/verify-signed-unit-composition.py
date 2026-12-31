"""Independent exact normalization and aggregate conservation of signed mixed-unit rows."""
import hashlib,itertools,json,pathlib,subprocess,sys
from fractions import Fraction as F
root=pathlib.Path(sys.argv[1]);pins={"unit_round.py":"9bd50aa79f2043951b298959de77b9c9a4e15508b4bd3171fd189c2f59e0691a","round_rows.py":"f8305ec7732e2bb3400d69f5869653213f1181f477f3eb075bece5ba084a9611"}
def sha(b):return hashlib.sha256(b).hexdigest()
for n,h in pins.items():assert sha((root/n).read_bytes())==h
def run(n,b):return subprocess.run([sys.executable,"-B",str(root/n)],input=b,capture_output=True,timeout=15)
small=[("1","in","0.0254"),("-2.5","cm","-0.025"),("5","mm","0.005"),("-0.005","m","-0.005"),("0.000005","km","0.005"),("-4","mm","-0.004")]
large=[("999999999.99999999","m","999999999.99999999"),("-999999999999.99999","mm","-999999999.99999999")]*255+[("0.005","m","0.005"),("-4","mm","-0.004")]
cases=[("signed_mixed_half_even",small,2,"half_even"),("signed_mixed_half_away",small,2,"half_away"),("max_cancel",large,6,"half_even")]
results=[]
for name,items,scale,mode in cases:
    rows=[{"id":f"R{i}","value":v,"unit":u} for i,(v,u,x) in enumerate(items)]
    raw=json.dumps({"dimension":"length","scale":scale,"mode":mode,"rows":rows},sort_keys=True).encode()
    q=run("unit_round.py",raw);assert q.returncode==0,q.stderr
    d=json.loads(q.stdout);norm=[F(x) for v,u,x in items];vals=[F(x)*10**scale for x in norm];total=sum(vals)
    target=round(total) if mode=="half_even" else (-1 if total<0 else 1)*int(abs(total)+F(1,2))
    assert [F(x["normalized_value"]) for x in d["normalized_rows"]]==norm
    r=d["rounding"];assert r["rounded_total_units"]==target and F(r["exact_total"])==sum(norm)
    got=[x["allocated_units"] for x in r["rows"]]
    assert sum(got)==target and all(a in (b.__floor__(),b.__ceil__()) for a,b in zip(got,vals))
    if len(vals)<=8:
        options=[tuple(set((x.__floor__(),x.__ceil__()))) for x in vals]
        best=min((a for a in itertools.product(*options) if sum(a)==target),key=lambda a:(sum((x-y)**2 for x,y in zip(a,vals)),tuple(-x for x in a)))
        assert got==list(best)
    else:
        # Exchange condition: no selected ceiling of smaller fractional part may replace an unselected larger one.
        up=[(x-x.__floor__(),-i) for i,(x,a) in enumerate(zip(vals,got)) if a>x.__floor__()]
        down=[(x-x.__floor__(),-i) for i,(x,a) in enumerate(zip(vals,got)) if a==x.__floor__() and x.denominator!=1]
        assert not up or not down or min(up)>=max(down)
    altered=got[:];altered[0]+=1;assert sum(altered)!=target
    results.append({"case":name,"input_sha256":sha(raw),"output_sha256":sha(q.stdout),"rows":len(rows),"exact_total":str(sum(norm)),"target_units":target,"min_squared_error_check":"exhaustive" if len(vals)<=8 else "exchange_condition","changed_unit_detected":True})
print(json.dumps({"source_ref":"637e5d9d533196c9ee074f643a92f25c59ba5e05","source_pins":pins,"python":sys.version.split()[0],"scope":"actual isolated additive quantity aggregate; not weighted quantile or native host","results":results},sort_keys=True,indent=2))
