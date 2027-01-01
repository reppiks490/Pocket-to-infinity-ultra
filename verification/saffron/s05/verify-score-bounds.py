"""Independent exhaustive synthetic completions and weighted-denominator checks."""
from fractions import Fraction as F
from itertools import product
import json,math
from score_coverage import audit
def fixture(i):
 items=[{"id":f"a{k}","maximum":(i+k)%4+1,"weight":(i*3+k*5)%7+1} for k in range(5)]
 observed=[{"id":x["id"],"earned":(i+k)%(x["maximum"]+1)} for k,x in enumerate(items) if (i+k)%3!=0]
 return {"items":items,"observations":observed,"threshold_percent":str((i*17)%101),"places":2,"mode":"half_even"}
checks=0;dest={"guaranteed_meets":0,"guaranteed_below":0,"unresolved":0}
for i in range(100):
 a=fixture(i);got=audit(a)["summary"];items=a["items"];known={x["id"]:x["earned"] for x in a["observations"]}
 total=sum(x["weight"] for x in items);ow=sum(x["weight"] for x in items if x["id"] in known)
 observed=sum((F(known[x["id"]],x["maximum"])*x["weight"] for x in items if x["id"] in known),F(0))
 assert F(got["weight_coverage"])==F(ow,total) and F(got["observed_score"]["percent_exact"])==observed*100/ow
 options=[(known[x["id"]],) if x["id"] in known else range(x["maximum"]+1) for x in items]
 scores=[sum((F(v,x["maximum"])*x["weight"] for x,v in zip(items,y)),F(0))*100/total for y in product(*options)]
 lo,hi=min(scores),max(scores);checks+=len(scores)
 assert F(got["lower_percent"])==lo and F(got["upper_percent"])==hi
 t=F(a["threshold_percent"]);expected="guaranteed_meets" if lo>=t else "guaranteed_below" if hi<t else "unresolved";assert got["threshold_state"]==expected;dest[expected]+=1
a={"items":[{"id":"x","maximum":10,"weight":9},{"id":"y","maximum":10,"weight":1},{"id":"z","maximum":10,"weight":10}],"observations":[{"id":"x","earned":10},{"id":"y","earned":0}],"threshold_percent":"70","places":2,"mode":"half_even"}
s=audit(a)["summary"];assert s["observed_score"]["percent_exact"]=="90" and s["weight_coverage"]=="1/2" and s["lower_percent"]=="45" and s["upper_percent"]=="95"
assert s["observed_score"]["percent_exact"]!="50" and s["weight_coverage"]!="2/3"
primes=[];k=1000000007
while len(primes)<500:
 if all(k%d for d in range(3,math.isqrt(k)+1,2)):primes.append(k)
 k+=2
a={"items":[{"id":f"p{i:03}","maximum":p,"weight":1} for i,p in enumerate(primes)],"observations":[{"id":f"p{i:03}","earned":1} for i in range(500)],"threshold_percent":"1","places":6,"mode":"half_even"}
try:audit(a)
except ValueError as e:assert str(e)=="exact aggregate exceeds 1000-digit bound"
else:raise AssertionError("unbounded aggregate")
print(json.dumps({"original_source_ref":"92a89eaec3d6f84c1673fe30ac61e014ea10062e","corrected_source_ref":"ecbc469e26b1273d5924ab17d380b7694613e7b5","source_sha256":"ef751bafb9c961d667b56cadbe1944bf639513cb9eb067ca50113b5f9664c604","command":"python3 -B verify-score-bounds.py","fixtures":100,"enumerated_completions":checks,"threshold_state_counts":dest,"wrong_equal_weights_percent":"50","correct_weighted_percent":"90","wrong_item_coverage":"2/3","correct_weight_coverage":"1/2","precision_bound_refusal":{"pre_fix":"Runtime integer string conversion limit 4300 digits on 500 distinct prime denominators","post_fix":"exact aggregate exceeds 1000-digit bound","no_silent_approximation":True},"scope":"Synthetic ordinary scoring, not student data or official grades; local isolated source only"},sort_keys=True,indent=2))
