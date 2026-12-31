"""Independent integer-grid brute oracle for individual pack decisions."""
import json
from fractions import Fraction
from material_batch import audit
def dec(n):return f"{n//100}.{n%100:02}"
items=[];stock=[];expected={}
for i in range(100):
    req=(i*17)%101;avail=(i*31)%67;size=(i*11)%17+1;id=f"case{i:03}"
    items.append({"id":id,"unit":"piece","per_batch":dec(req),"pack_size":dec(size)})
    if i%5==0:continue
    stock.append({"id":id,"unit":"piece","available":dec(avail)})
    p=next(p for p in range(102) if avail+p*size>=req)
    expected[id]=(p,Fraction(avail+p*size-req,100))
a=audit({"batches":1,"items":items,"stock":stock})
assert a["summary"]["planned"]==80 and a["summary"]["coverage"]=="4/5" and a["summary"]["unplanned"]==20
assert a["summary"]["known_packs"]==sum(p for p,_ in expected.values()) and not a["summary"]["all_items_planned"]
for r in a["items"]:
    if r["id"] not in expected:assert r["plan"] is None and r["status"]=="absent_stock"
    else:
        p,s=expected[r["id"]];assert r["plan"]["packs"]==p and Fraction(r["plan"]["remaining"])==s
q={"batches":1,"items":[{"id":z,"unit":"piece","per_batch":"0.4","pack_size":"1"} for z in ("A","B")],"stock":[{"id":z,"unit":"piece","available":"0"} for z in ("A","B")]}
o=audit(q);assert o["summary"]["known_packs"]==2
# A pooled quantity would suggest one pack, but distinct material identities are not fungible.
assert o["summary"]["known_packs"]!=1
q["stock"]=[];o=audit(q);assert o["summary"]["known_packs"]==0 and not o["summary"]["all_items_planned"] and o["summary"]["coverage"]=="0"
q["items"]=[];o=audit(q);assert o["summary"]["coverage"] is None
print(json.dumps({"source_ref":"9a5d188163507aa76aafcc1f747fc31843293439","source_sha256":"b988e4d6ebbc6addf7eedb9ded005ea041c09611e733a3a25f778caed62f9e4c","command":"python3 -B verify-material-pack-coverage.py","independent_integer_cases":100,"known_rows":80,"unknown_rows":20,"known_pack_sum":a["summary"]["known_packs"],"coverage":"4/5","different_material_pooling_counterexample":{"actual":2,"wrong_pooled":1},"no_stock_not_complete":True,"empty_denominator_null":True,"scope":"isolated synthetic exact; no actual purchase or native host"},sort_keys=True,indent=2))
