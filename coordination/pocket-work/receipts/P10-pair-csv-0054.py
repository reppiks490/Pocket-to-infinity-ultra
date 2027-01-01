"""Independent typed-field check against the reviewed pair-coverage contract."""
import csv,io,json,hashlib
from unit_coverage import inspect_pairs
from unit_csv import export_csv,verify_csv
HEADER="kind,key,value,id,before_state,after_state,before_exact,after_exact,before_decimal,after_decimal,delta_exact,pair_state".split(",")
def decode(v):
 if v=="n:":return None
 if v.startswith("i:"):return int(v[2:])
 if v.startswith("s:"):return v[2:]
 raise AssertionError(v)
def row(**kw):return {k:kw.get(k) for k in HEADER}
def q(v,u):return {"value":v,"unit":u}
states=("incomplete","invalid","exact_only","decimal_eligible")
side_states=("not_supplied","reported_null","missing_field","invalid","valid")
fields=0
for n in (0,1,2,3,6,9,19,100,499,500):
 p=[]
 for i in range(n):
  d={"id":f"A{i:03}"}
  if i%6==0:d.update(before=q("32","degF"),after=q("33","degF"))
  elif i%6==1:d.update(before=q("0","degC"),after=q("273.15","K"))
  elif i%6==2:d.update(before=q("1","dF"),after=q("1","K"))
  elif i%6==3:d.update(before=None,after=q("0","K"))
  elif i%6==4:d.update(before=q("0","K"))
  else:d.update(before={"value":"1"},after=q("1","K"))
  p.append(d)
 a=dict(dimension="temperature_absolute",pairs=list(reversed(p)))
 s=export_csv(a);r=inspect_pairs(a);summary=r["summary"]
 reader=csv.reader(io.StringIO(s,newline=""),strict=True);assert next(reader)==HEADER
 raw=[list(map(decode,v)) for v in reader];assert all(len(v)==12 for v in raw);rows=[dict(zip(HEADER,v)) for v in raw]
 meta={k:r[k] for k in ("schema","dimension","base_unit","delta_unit","source_sha256")}
 for k in ("pairs","comparable","decimal_eligible","comparable_fraction","decimal_eligible_fraction","delta_sum_exact","mean_delta_exact"):meta[k]=summary[k]
 for k in states:meta["pair."+k]=summary["pair_states"][k]
 for side in ("before","after"):
  for k in side_states:meta[side+"."+k]=summary[side+"_states"][k]
 meta["canonical_coverage_sha256"]=hashlib.sha256(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
 expected=[row(kind="meta",key=k,value=v) for k,v in meta.items()]+[row(kind="pair",**x) for x in r["rows"]]
 assert expected==rows and len(rows)==27+n and s.count("\r\n")==28+n
 assert verify_csv(a,s) and s==export_csv(dict(a,pairs=p))
 fields+=len(rows)*12
a=dict(dimension="length",pairs=[{"id":"R","before":q("1","in"),"after":q("25.4","mm")}]);s=export_csv(a);ref=0
for v in [s+" ",s.replace("\r\n","\n"),s.replace("s:0","s:1",1),None,"x"*1000001]:
 try:verify_csv(a,v)
 except ValueError:ref+=1
 else:raise AssertionError("alteration accepted")
for bad in [dict(a,pairs=[{"id":"R"},{"id":"R"}]),dict(a,pairs=[{"id":"=x"}])]:
 try:export_csv(bad)
 except ValueError:ref+=1
 else:raise AssertionError("bad key accepted")
print(dict(cases=10,typed_fields=fields,refusals=ref,max_data_rows=527))
