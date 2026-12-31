"""Independent full typed grid for exact versus decimal-eligible temperature pairs."""
import csv,io,json,hashlib
from fractions import Fraction as F
from pathlib import Path
PINS={"unit_coverage.py":"dd9a14e7188488ed21c6034a0943d8782f8ec028bdc2ff384474daeddc8dfe93","pair_units.py":"ebb91daca6398d2748a7aabb7df6f28976de344d6135ebdabb12e985b03040a4","unit_csv.py":"7d658213759e24bf98ec2c1d4720f0bb9382d98505c1fdb1bdc096f10f92548d"}
for f,h in PINS.items():assert hashlib.sha256(Path(__file__).with_name(f).read_bytes()).hexdigest()==h
from unit_csv import export_csv,verify_csv
S=["not_supplied","reported_null","missing_field","invalid","valid"];P=["incomplete","invalid","exact_only","decimal_eligible"]
H="kind key value id before_state after_state before_exact after_exact before_decimal after_decimal delta_exact pair_state".split()
def q(v,u):return dict(value=v,unit=u)
# Explicit expected fields, not generated using candidate conversions.
V=[
 (dict(before=q("32","degF"),after=q("33","degF")),["valid","valid","5463/20","49267/180","273.15",None,"5/9","exact_only"]),
 (dict(before=q("0","degC"),after=q("273.15","K")),["valid","valid","5463/20","5463/20","273.15","273.15","0","decimal_eligible"]),
 (dict(before=q("33","degF"),after=q("32","degF")),["valid","valid","49267/180","5463/20",None,"273.15","-5/9","exact_only"]),
 (dict(before=q("0","degC")),["valid","not_supplied","5463/20",None,None,None,None,"incomplete"]),
 (dict(before=None,after=q("1","K")),["reported_null","valid",None,"1",None,None,None,"incomplete"]),
 (dict(before={"value":"1"},after=q("1","K")),["missing_field","valid",None,"1",None,None,None,"incomplete"]),
 (dict(before=q("1","K"),after=q("1","K")),["invalid","valid",None,"1",None,None,None,"invalid"]),
 (dict(before=q("1","dF"),after=q("1","K")),["invalid","valid",None,"1",None,None,None,"invalid"]),
 (dict(before=q("0","K"),after=q("0","K")),["valid","valid","0","0","0","0","0","decimal_eligible"]),
 (dict(before=q("1.0000000000000001","K"),after=q("1","K")),["valid","valid","10000000000000001/10000000000000000","1","1.0000000000000001","1","-1/10000000000000000","exact_only"])]
fields=H[4:];rows=[];pairs=[]
for i in range(500):
 x,v=V[i%len(V)];k=f"R{i:03}";pairs.append(dict(id=k,**x));rows.append(dict(id=k,**dict(zip(fields,v))))
deltas=[F(x["delta_exact"]) for x in rows if x["delta_exact"] is not None];e=sum(x["pair_state"]=="decimal_eligible" for x in rows)
summary=dict(pairs=500,comparable=len(deltas),decimal_eligible=e,comparable_fraction=str(F(len(deltas),500)),decimal_eligible_fraction=str(F(e,500)),delta_sum_exact=str(sum(deltas)),mean_delta_exact=str(sum(deltas)/len(deltas)),pair_states={k:sum(x["pair_state"]==k for x in rows) for k in P},**{k+"_states":{s:sum(x[k+"_state"]==s for x in rows) for s in S} for k in ("before","after")})
r=dict(schema="paired-unit-coverage-v1",dimension="temperature_absolute",base_unit="K",delta_unit="dK",source_sha256=PINS["pair_units.py"],summary=summary,rows=rows,scope="Exact comparable delta summary only; no replacement of missing values, no rounding or automatic import.")
digest=hashlib.sha256(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
meta={k:r[k] for k in ("schema","dimension","base_unit","delta_unit","source_sha256")};meta.update({k:v for k,v in summary.items() if not k.endswith("_states")});meta.update({"pair."+k:summary["pair_states"][k] for k in P})
for side in ("before","after"):meta.update({side+"."+k:summary[side+"_states"][k] for k in S})
meta["canonical_coverage_sha256"]=digest
def enc(v):return "n:" if v is None else ("i:" if type(v) is int else "s:")+str(v)
def rr(**kw):return [enc(kw.get(k)) for k in H]
grid=[rr(kind="meta",key=k,value=v) for k,v in meta.items()]+[rr(kind="pair",**x) for x in rows]
a=dict(dimension="temperature_absolute",pairs=pairs)
s=export_csv(a);assert list(csv.reader(io.StringIO(s,newline=""),strict=True))==[H]+grid
assert verify_csv(a,s);assert s==export_csv(dict(a,pairs=list(reversed(pairs))))
try:verify_csv(a,s.replace("s:5/9","s:0",1))
except ValueError:pass
else:raise AssertionError("changed fraction accepted")
print(json.dumps(dict(pins=PINS,data_rows=len(grid),data_cells=len(grid)*len(H),summary=summary,canonical_digest=digest,csv_sha256=hashlib.sha256(s.encode()).hexdigest(),csv_bytes=len(s.encode()),literal_kelvin_symbol_rejected=True,reverse_exact=True,changed_fraction_refused=True,grade="actual isolated exact typed grid, no native/office rendering"),indent=2,sort_keys=True))
