"""Independent exact union vs intersection denominator qualification."""
import hashlib,json
from pathlib import Path
from fractions import Fraction
PIN="dd6d868df9968be2e4c0155089565efda4ffca70cd400d244f597cc567c37f6b"
assert hashlib.sha256(Path(__file__).with_name("study_admission.py").read_bytes()).hexdigest()==PIN
from study_admission import inspect_runs
cases=[]
for name,b,a,bad in [("empty",0,0,0),("single",1,1,0),("overlap",500,500,0),("half-overlap",500,250,0),("offset-overlap",500,500,250),("disjoint",500,500,500),("one-null",500,500,-1)]:
 before=[{"id":f"R{i:04}","value":"0"} for i in range(b)]
 shift=max(0,bad)
 after=[{"id":f"R{i:04}","value":"1"} for i in range(shift,shift+a)]
 if bad==-1:after[-1]["value"]=None
 # independent counts from sets, classify only known fixture values
 B={x["id"] for x in before};A={x["id"] for x in after};V={x["id"] for x in after if x["value"] is not None}
 denominator=len(A|B);overlap=len(A&B);num=len(B&V)
 expected=str(Fraction(num,denominator)) if denominator else None
 r=inspect_runs({"before":before,"after":after})["summary"]
 assert r["union_ids"]==denominator and r["eligible_pairs"]==num and r["eligible_fraction"]==expected
 assert r["before"]["not_supplied"]==len(A-B) and r["after"]["not_supplied"]==len(B-A)
 assert r["all_ready"]==(2<=denominator<=500 and num==denominator)
 alt=str(Fraction(num,overlap)) if overlap else None
 cases.append(dict(case=name,before=b,after=a,union=denominator,overlap=overlap,eligible=num,expected=expected,actual=r["eligible_fraction"],intersection_only_alternative=alt,alternative_disconfirmed=alt!=expected,all_ready=r["all_ready"]))
assert [x["case"] for x in cases if x["alternative_disconfirmed"]]==["half-overlap","offset-overlap","disjoint"]
print(json.dumps({"source_sha256":PIN,"cases":cases,"grade":"actual isolated exact denominators; caller-declared synthetic IDs, no inferential or host claim"},indent=2,sort_keys=True))
