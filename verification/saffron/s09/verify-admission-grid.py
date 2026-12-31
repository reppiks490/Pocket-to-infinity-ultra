"""Independent typed grid and state controls, including exact Unicode text digests."""
from pathlib import Path
from collections import Counter
from fractions import Fraction
import csv,io,json,hashlib
PINS={"study_admission.py":"dd6d868df9968be2e4c0155089565efda4ffca70cd400d244f597cc567c37f6b","admission_csv.py":"2aefa734f47e6e076bee32bd1b5471458e0fa6f61b580b36e066bc1651dd7fdf"}
for f,p in PINS.items():assert hashlib.sha256(Path(__file__).with_name(f).read_bytes()).hexdigest()==p
from admission_csv import export_csv,verify_csv
H=["kind","key","value","id","before_state","before_sha256","before_codepoints","after_state","after_sha256","after_codepoints","eligible"]
STATES=["not_supplied","missing_value","reported_null","empty","whitespace","wrong_type","too_long","malformed","precision_loss","out_of_range","valid"]
# Expected states are fixed declarations, not derived by candidate's decimal parser.
M=object()
vectors=[(M,"missing_value"),(None,"reported_null"),("","empty"),("\u2003","whitespace"),(False,"wrong_type"),("9"*49,"too_long"),("é","malformed"),("e\u0301","malformed"),("1.0000000000000001","precision_loss"),("1000000001","out_of_range"),("0","valid"),("-1e9","valid")]
def typ(v):
 if v is None:return "n:"
 if v is True:return "b:true"
 if v is False:return "b:false"
 return ("i:" if isinstance(v,int) else "s:")+str(v)
def vector(i):
 v,state=vectors[i%len(vectors)]
 e=(state,hashlib.sha256(v.encode()).hexdigest(),len(v)) if isinstance(v,str) else (state,None,None)
 return v,e
cases=[]
for shift in (499,500):
 raw={"before":[],"after":[]};expected={}
 for side,start in [("before",0),("after",shift)]:
  for i in range(500):
   key=f"R{start+i:04}";v,e=vector(i+(0 if side=="before" else 10))
   raw[side].append({"id":key,**({} if v is M else {"value":v})})
   expected.setdefault(key,{})[side]=e
 absent=("not_supplied",None,None);counts={s:Counter() for s in raw};eligible=0;grid=[];expected_rows=[]
 for key,e in sorted(expected.items()):
  b=e.get("before",absent);a=e.get("after",absent)
  counts["before"][b[0]]+=1;counts["after"][a[0]]+=1
  ok=b[0]==a[0]=="valid";eligible+=ok
  grid.append(list(map(typ,["record",None,None,key,*b,*a,ok])))
  expected_rows.append({"id":key,"before":dict(zip(("state","value_sha256","codepoints"),b)),"after":dict(zip(("state","value_sha256","codepoints"),a)),"eligible":ok})
 out=export_csv(raw);rows=list(csv.reader(io.StringIO(out,newline=""),strict=True))
 assert rows[0]==H and rows[29:]==grid and len(rows)==29+len(grid)
 expected_meta={"schema":"study-admission-v1","union_ids":len(grid),"eligible_pairs":eligible,"eligible_fraction":str(Fraction(eligible,len(grid))),"all_ready":False}
 for s in raw:
  expected_meta.update({s+"."+state:counts[s][state] for state in STATES})
 for row,(key,value) in zip(rows[1:28],expected_meta.items()):assert row==list(map(typ,["meta",key,value]+[None]*8))
 summary={s:{state:counts[s][state] for state in STATES} for s in raw}
 summary.update({k:expected_meta[k] for k in ("union_ids","eligible_pairs","eligible_fraction","all_ready")})
 canonical={"schema":"study-admission-v1","summary":summary,"rows":expected_rows,"scope":"Diagnostic only; exact caller IDs, no imputation or automatic import. Decimal display roundtrip, not exact binary representation."}
 dg=hashlib.sha256(json.dumps(canonical,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
 assert rows[28]==list(map(typ,["meta","canonical_admission_sha256",dg]+[None]*8))
 assert verify_csv(raw,out) and export_csv({s:list(reversed(v)) for s,v in raw.items()})==out
 altered=out.replace("s:malformed","s:valid",1);assert altered!=out
 try:verify_csv(raw,altered)
 except ValueError:pass
 else:raise AssertionError("changed state accepted")
 cases.append(dict(union=len(grid),eligible=eligible,record_cells=len(grid)*11,metadata_cells_exact=28*11,canonical_digest_exact=True,bytes=len(out.encode()),sha256=hashlib.sha256(out.encode()).hexdigest(),reverse_exact=True,changed_state_refused=True,states=sorted(set(counts["before"])|set(counts["after"]))))
assert hashlib.sha256("é".encode()).digest()!=hashlib.sha256("e\u0301".encode()).digest()
print(json.dumps(dict(pins=PINS,cases=cases,unicode_control={"nfc_codepoints":1,"nfd_codepoints":2,"distinct_hash":True},grade="actual isolated exact typed source grid; no Unicode normalization or office rendering"),indent=2,sort_keys=True))
