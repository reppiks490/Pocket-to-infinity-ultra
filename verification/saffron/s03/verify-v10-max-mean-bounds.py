"""Reviewed v10 direct source workload and maximum decimal precision control."""
from pathlib import Path
from fractions import Fraction
import hashlib,json
p=Path(__file__).with_name("saffron_mean_bounds.py")
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha(p.read_bytes())=="76766d0584b85daa748e96c3c89a1b6d6728e8892ec08facd51919d82659f075"
from saffron_mean_bounds import evaluate
B="999999999999999999.999999999999"
def fixture(n,c):
    columns=[f'{{"name":"c{j}","lower":-{B},"upper":{B}}}' for j in range(c)]
    rows=[]
    for i in range(n):
        fields=[]
        for j in range(c):
            k=(i+j)%8
            v={0:B,1:"-"+B,2:"0",4:"null",5:'" "',6:"0.000000000001"}.get(k)
            if k==7 and j%2:v="true"
            if v is not None:fields.append(f'"c{j}":{v}')
        rows.append("{"+",".join(fields)+"}")
    return ('{"columns":['+",".join(columns)+'],"rows":['+",".join(rows)+']}').encode()
raw=fixture(64,16);out=evaluate(raw);assert len(out["columns"])==16
bound=Fraction(B);small=Fraction(1,10**12);obs_total=8*small
rows=[]
for j,r in enumerate(out["columns"]):
    assert r["name"]==f"c{j}" and r["row_count"]==64 and r["observed_count"]==32
    assert r["observed_mean"]==str(small/4)
    assert r["counts"]["zero"]==8 and r["counts"]["nonzero_numeric"]==24
    assert r["counts"]["null"]==8 and r["counts"]["blank"]==8
    if j%2:
        assert r["missing_count"]==24 and r["invalid_count"]==8 and r["full_mean_bounds"] is None
        assert r["unavailable_reasons"]==["invalid_nonmissing_type"]
    else:
        assert r["missing_count"]==32 and r["invalid_count"]==0
        assert r["full_mean_bounds"]==[str((obs_total-32*bound)/64),str((obs_total+32*bound)/64)]
    rows.append({"name":r["name"],"observed_count":r["observed_count"],"missing_count":r["missing_count"],"invalid_count":r["invalid_count"],"observed_mean":r["observed_mean"],"full_mean_bounds":r["full_mean_bounds"]})
refusals=[]
for n,c in ((65,16),(64,17)):
    try:evaluate(fixture(n,c))
    except ValueError:refusals.append({"rows":n,"columns":c,"refused":True})
    else:raise AssertionError("exceeded envelope accepted")
assert str(small/4)!="0"
print(json.dumps({"grade":"actual isolated direct v10 mirror source; not gateway invocation",
 "source_pin":"0083b4cca63f9d3ab7203d0d5df0a99d74d98f8f","source_sha256":sha(p.read_bytes()),
 "input_bytes":len(raw),"input_sha256":sha(raw),"columns":rows,"refusals":refusals,
 "rounded_away_tiny_mean_wrong":True},indent=2,sort_keys=True))
