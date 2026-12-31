"""Compare original untrimmed and retained means with fixed native v13 direct rational source."""
from fractions import Fraction as F
import hashlib,json,pathlib,sys
root,candidate=map(pathlib.Path,sys.argv[1:3])
pins={"direct_adapters.py":"5d813dbfa710098ec40480f93bf57906cba7f5d727e3e3e45dd84526b81e3743","saffron_compact_coverage.py":"52fc08148fcca1fe0781ab932ed87ab58879754e44c5d693f681823f80c7768a","saffron_coverage_csv.py":"4de3fbb380b93dc8efb27ed762ff0064a803e5902c3f6607262f6f1450d63e60","saffron_coverage_import.py":"b4676e9505881e87c060fb2d32f4a9fc516a2f6f971c3197d33531e1de18bf23","saffron_weighted_influence.py":"b7f9c193a74eb99290777cb8b8fe5030c0b9d8e784fb8869b4e7ba6352adeea4"}
def digest(b):return hashlib.sha256(b).hexdigest()
assert digest((root/"weighted_trim.py").read_bytes())=="b643b322ec9776f8dd20feb77873abca99253262e3501b3c2fb0e8d6932ae558"
for n,h in pins.items():assert digest((candidate/n).read_bytes())==h
sys.path[:0]=[str(root.resolve()),str(candidate.resolve())]
from weighted_trim import evaluate
from direct_adapters import rational_influence
def raw_rows(rows):return json.dumps({"observations":[{"id":str(i),"value":str(v),"weight":str(w)} for i,(v,w) in enumerate(rows)]},sort_keys=True).encode()
out=[]
for name,rows,trim,expect in [("outlier",[(0,1),(10,2),(100,1)],"1/4",("30","10")),("partial_tail",[(0,1),(10,2),(100,1)],"1/8",("30","70/3")),("signed_fraction",[("-1/3","1/2"),("1/3","1/2"),("2","0")],"1/4",("0","0")),("ordered_64",[(i,1) for i in range(64)],"1/4",("63/2","63/2"))]:
    source=json.dumps({"trim_each_tail":trim,"observations":[{"value":str(v),"weight":str(w)} for v,w in rows]},sort_keys=True).encode()
    d=evaluate(source);a=rational_influence(raw_rows(rows));b=rational_influence(raw_rows([(r["value"],r["retained_weight"]) for r in d["bins"]]))
    assert (d["mean"],d["trimmed_mean"])==expect
    assert (a["weighted_mean"],b["weighted_mean"])==expect
    assert a["total_weight"]==d["total_weight"] and b["total_weight"]==d["retained_weight"]
    out.append({"case":name,"input_sha256":digest(source),"means":list(expect),"total_weight":d["total_weight"],"retained_weight":d["retained_weight"],"raw_input_sha256":a["input_sha256"],"retained_input_sha256":b["input_sha256"]})
# Zero retained mass is never a valid substitute. Both tools refuse no positive weights.
p=raw_rows([(1,0)])
try:rational_influence(p)
except ValueError as e:refusal=str(e)
else:raise AssertionError("unexpected success")
try:evaluate(b'{"trim_each_tail":"0","observations":[{"value":"1","weight":"0"}]}')
except ValueError as e:trim_refusal=str(e)
else:raise AssertionError("unexpected success")
print(json.dumps({"scope":"actual isolated fixed-source composition, not gateway or installed host","native_ref":"505245e02cac6c63a8cb5629fd44a637975507a8","trim_ref":"02f23f7e109950669111fbde9fbd56d924f94438","pins":pins,"python":sys.version.split()[0],"cases":out,"zero_mass_refusal":[refusal,trim_refusal]},sort_keys=True,indent=2))
