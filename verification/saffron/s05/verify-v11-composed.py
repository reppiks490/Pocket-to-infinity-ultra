"""Direct reviewed v11 source composition; no registry or host dispatch."""
import hashlib,json,sys
from fractions import Fraction as F
from pathlib import Path
root=Path(sys.argv[1])
pins={"saffron_mean_bounds.py":"76766d0584b85daa748e96c3c89a1b6d6728e8892ec08facd51919d82659f075","saffron_rate_duration.py":"eef3555cf7ad64fd7d5f4162f465be483c88e2d748926ea0cd6c7741cdd7e610","saffron_weighted_influence.py":"b7f9c193a74eb99290777cb8b8fe5030c0b9d8e784fb8869b4e7ba6352adeea4"}
for name,h in pins.items():
    assert hashlib.sha256((root/name).read_bytes()).hexdigest()==h
sys.path.insert(0,str(root.resolve()))
import saffron_mean_bounds as mb
import saffron_rate_duration as rd
import saffron_weighted_influence as wi
def raw(a):return json.dumps(a,separators=(",",":"),ensure_ascii=True).encode()
results=[]
def check(name,actual,expected):
    assert actual==expected,(name,actual,expected)
    results.append({"case":name,"actual":actual,"expected":expected})
# Four independently specified physical reference rate / duration pairs, 16 repetitions.
segments=[{"rate":"1","rate_unit":"km/h","duration":"1","duration_unit":"s"},
          {"rate":"-7","rate_unit":"cm/s","duration":"0.5","duration_unit":"min"},
          {"rate":"2","rate_unit":"m/s","duration":"0.25","duration_unit":"h"},
          {"rate":"0","rate_unit":"km/h","duration":"5","duration_unit":"s"}]*16
reference=[(F(5,18),1),(F(-7,100),30),(F(2),900),(F(0),5)]*16
r=rd.evaluate(raw({"segments":segments}))
seconds=sum(t for v,t in reference)
total=sum(v*t for v,t in reference)
check("S04 exact maximum duration",r["total_seconds"],str(seconds))
check("S04 exact maximum quantity",r["total_quantity"],str(total))
check("S04 exact maximum mean",r["mean_rate_per_second"],str(total/seconds))
check("S04 every physical row",[(x["rate_per_second"],x["seconds"],x["net_quantity"]) for x in r["segments"]],[(str(v),str(t),str(v*t)) for v,t in reference])
check("S04 permutation",rd.evaluate(raw({"segments":list(reversed(segments))}))["total_quantity"],str(total))
try:
    rd.evaluate(raw({"segments":segments+[segments[0]]}))
except ValueError as e:check("S04 65 rows refusal",str(e),"expected one to 64 segments")
else:raise AssertionError("65 rows accepted")
# Explicit unit rescaling maps rational canonical speeds into integer observations.
# No input adapter or interface change: each displayed value represents 1/900 m/s.
scale=900
obs=[]
for i,s in enumerate(r["segments"]):
    v=F(s["rate_per_second"])*scale;w=F(s["seconds"])
    assert v.denominator==w.denominator==1
    obs.append({"id":str(i),"value":str(v),"weight":str(w)})
q=wi.evaluate(raw({"observations":obs}))
check("S05 exact rescaled mean",str(F(q["weighted_mean"])/scale),str(total/seconds))
check("S05 exact ESS",q["effective_sample_size"],str(F(seconds*seconds,sum(t*t for v,t in reference))))
# Recompute each removal from scratch, rather than subtracting the row from aggregate.
for i,(v,t) in enumerate(reference):
    remain=reference[:i]+reference[i+1:]
    loo=sum(vv*tt for vv,tt in remain)/sum(tt for vv,tt in remain)
    check("S05 leave-one-out "+str(i),str(F(q["observations"][i]["leave_one_out_mean"])/scale),str(loo))
# Direct 5/18 is refused; it is not passed as an expression.
try:wi.evaluate(raw({"observations":[{"id":"x","value":"5/18","weight":"1"}]}))
except ValueError as e:check("S05 rational-string refusal",str(e),"expected bounded decimal string")
else:raise AssertionError("rational string accepted")
check("S05 wrong unweighted denominator detected",total/seconds!=sum(v for v,t in reference)/len(reference),True)
# Separate missing-data example with identical observed population, 8 repeated blocks.
rowblock=[{"x":0},{"x":10},{"x":20},{},{"x":None},{"x":" "},{"x":False},{"x":"text"}]
rows=rowblock*8
a=mb.evaluate(raw({"columns":[{"name":"x","lower":0,"upper":30}],"rows":rows}))["columns"][0]
check("S03 observed denominator",a["observed_count"],24)
check("S03 semantic separation",a["counts"],{"absent":8,"null":8,"blank":8,"zero":8,"nonzero_numeric":16,"boolean":8,"text":8,"other":0})
check("S03 invalid forbids bounds",a["full_mean_bounds"],None)
check("S03 observed mean",a["observed_mean"],"10")
clean=[r for r in rows if type(r.get("x")) not in (bool,str) or r.get("x")==" "]
b=mb.evaluate(raw({"columns":[{"name":"x","lower":0,"upper":30}],"rows":clean}))["columns"][0]
check("S03 bounded full population",b["full_mean_bounds"],["5","20"])
obs2=[{"id":str(i),"value":str(r["x"]),"weight":"1"} for i,r in enumerate(rows) if type(r.get("x")) is int]
c=wi.evaluate(raw({"observations":obs2}))
check("S03-S05 independent denominator path",c["weighted_mean"],b["observed_mean"])
check("S03 true zero is observed",b["observed_count"],24)
check("S03 wrong missing-as-zero mean detected",b["observed_mean"]!=b["full_mean_bounds"][0],True)
print(json.dumps({"schema":"saffron-c19-composed-v11-receipt-v1","source_commit":"68e2d01c6b83d4d72a7ea6c371ce943fd99c47b9","source_sha256":pins,"grade":"actual isolated reviewed direct source","command":"python3 verify-v11-composed.py PATH_TO_REVIEWED_SOURCE","cases":results,"case_count":len(results),"limitations":["Integer rescaling is explicit and specific to these exact rates, not a general arbitrary rational adapter.","Synthetic ordinary quantities only; no host transport, installed invocation or deployment.","Invalid observations are removed only in explicitly separate illustrative population; no imputation."]},indent=2,sort_keys=True))
