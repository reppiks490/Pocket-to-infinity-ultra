"""Exact compatibility boundary of standalone weighted trim and v13 direct rational source."""
import hashlib,json,pathlib,sys
from fractions import Fraction as F
root,candidate=map(pathlib.Path,sys.argv[1:3])
pins={"direct_adapters.py":"5d813dbfa710098ec40480f93bf57906cba7f5d727e3e3e45dd84526b81e3743","saffron_compact_coverage.py":"52fc08148fcca1fe0781ab932ed87ab58879754e44c5d693f681823f80c7768a","saffron_coverage_csv.py":"4de3fbb380b93dc8efb27ed762ff0064a803e5902c3f6607262f6f1450d63e60","saffron_coverage_import.py":"b4676e9505881e87c060fb2d32f4a9fc516a2f6f971c3197d33531e1de18bf23","saffron_weighted_influence.py":"b7f9c193a74eb99290777cb8b8fe5030c0b9d8e784fb8869b4e7ba6352adeea4"}
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha((root/"weighted_trim.py").read_bytes())=="b643b322ec9776f8dd20feb77873abca99253262e3501b3c2fb0e8d6932ae558"
for n,h in pins.items():assert sha((candidate/n).read_bytes())==h
sys.path[:0]=[str(root.resolve()),str(candidate.resolve())]
from weighted_trim import evaluate
from direct_adapters import rational_influence
def rinput(rows):return json.dumps({"observations":[{"id":str(i),"value":v,"weight":w} for i,(v,w) in enumerate(rows)]},sort_keys=True).encode()
def invoke(b):
    try:return {"accepted":True,"result":rational_influence(b)}
    except ValueError as e:return {"accepted":False,"reason":str(e)}
results=[]
for name,rows,t,expected_raw,expected_retained in [
("shared_12_digit_denominator",[("0","1/999999999989"),("10","1/999999999989")],"1/4",True,True),
("retained_token_exceeds_18_digits",[("0","1/999999999989"),("10","1/999999999989")],"1/999999999937",True,False),
("raw_common_denominator_exceeds_18_digits",[("1/999999999989","1"),("1/999999999937","1")],"0",False,False)]:
    raw=json.dumps({"trim_each_tail":t,"observations":[{"value":v,"weight":w} for v,w in rows]},sort_keys=True).encode()
    d=evaluate(raw);a=invoke(rinput(rows));b=invoke(rinput([(r["value"],r["retained_weight"]) for r in d["bins"]]))
    assert (a["accepted"],b["accepted"])==(expected_raw,expected_retained)
    mean=sum(F(v)*F(w) for v,w in rows)/sum(F(w) for _,w in rows);assert F(d["mean"])==mean
    retained=[(F(r["value"]),F(r["retained_weight"])) for r in d["bins"]]
    assert F(d["trimmed_mean"])==sum(v*w for v,w in retained)/sum(w for _,w in retained)
    for result,k in ((a,"mean"),(b,"trimmed_mean")):
        if result["accepted"]:assert result["result"]["weighted_mean"]==d[k]
    results.append({"case":name,"standalone_exact_mean":d["mean"],"standalone_exact_trimmed_mean":d["trimmed_mean"],"retained_weight_tokens":[r["retained_weight"] for r in d["bins"]],"source_input_sha256":sha(raw),"raw_direct_accepted":a["accepted"],"raw_refusal":a.get("reason"),"retained_direct_accepted":b["accepted"],"retained_refusal":b.get("reason")})
print(json.dumps({"scope":"actual isolated exact source; documented compatibility limit, not defect or native gateway proof","source_ref":"02f23f7e109950669111fbde9fbd56d924f94438","native_ref":"505245e02cac6c63a8cb5629fd44a637975507a8","pins":pins,"cases":results,"python":sys.version.split()[0]},sort_keys=True,indent=2))
