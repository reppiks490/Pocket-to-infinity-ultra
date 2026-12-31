"""Exact independently supplied same-unit normalization examples, never automatic."""
import json
from fractions import Fraction
from material_batch import audit
def case(name,declared,stock,stock_value,normalized,expected):
    req={"batches":1,"items":[{"id":"A","unit":declared,"per_batch":"2","pack_size":"0.6"}],"stock":[{"id":"A","unit":stock,"available":stock_value}]}
    blocked=audit(req)["items"][0];assert blocked["status"]=="unit_mismatch" and blocked["plan"] is None
    req["stock"]=[{"id":"A","unit":declared,"available":normalized}]
    result=audit(req)["items"][0]["plan"]
    assert [result["shortfall"],result["packs"],result["remaining"]]==expected
    assert Fraction(result["required"])+Fraction(result["remaining"])==Fraction(result["available"])+Fraction(result["pack_quantity"])
    return {"case":name,"unconverted":"unit_mismatch","explicit_normalization":normalized,"result":result,"expected":expected}
r=[case("1000 g manually supplied as 1 kg","kg","g","1000","1",["1",2,"1/5"]),case("150 cm manually supplied as 1.5 m","m","cm","150","1.5",["1/2",1,"1/10"]),case("2 min manually supplied as 120 s","s","min","2","120",["0",0,"118"])]
a={"batches":1,"items":[{"id":"A","unit":"kg","per_batch":"2","pack_size":"1"},{"id":"B","unit":"m","per_batch":"2","pack_size":"1"}],"stock":[{"id":"A","unit":"m","available":"2"},{"id":"B","unit":"M","available":"2"}]}
o=audit(a);assert o["summary"]["planned"]==0 and all(x["status"]=="unit_mismatch" for x in o["items"])
a["stock"][1]["unit"]="ｍ"
try:audit(a)
except ValueError:pass
else:raise AssertionError("ambiguous non-ASCII unit accepted")
print(json.dumps({"cases":r,"incompatible_and_case_mismatch_blocked":True,"non_ascii_label_refused":True,"source_ref":"9a5d188163507aa76aafcc1f747fc31843293439","source_sha256":"b988e4d6ebbc6addf7eedb9ded005ea041c09611e733a3a25f778caed62f9e4c","pack_sha256":"2544ae70829cc7c0a1c5a89bec803637ad3dfb02193335b938452226ce59752d","scope":"isolated literal unit boundary, explicit synthetic conversion supplied independently; no generic unit conversion or shopping"},sort_keys=True,indent=2))
