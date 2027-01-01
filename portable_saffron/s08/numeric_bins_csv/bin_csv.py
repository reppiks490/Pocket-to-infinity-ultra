"""Canonical JSON values in CRLF CSV: exact numeric bin coverage."""
import csv,io,json,sys
from sparse_bins import evaluate
FIELDS=("kind","id","lower","upper","display_lower","display_upper","upper_closed","value_state","weight_state","value_raw_json","weight_raw_json","value","weight","assignment","count","paired_count","weight_share","detail")
def dump(x):return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False)
def rows(obj):
 r=evaluate(obj);g=r["grid"]
 for k in ("declared","values_observed","paired_observed","in_range_count","in_range_paired","in_range_weight","paired_weight"):
  yield {"kind":"summary","id":k,"detail":r[k]}
 for k in ("mode","width","places","rounding","display_collisions"):
  yield {"kind":"summary","id":"grid_"+k,"detail":g.get(k)}
 yield {"kind":"summary","id":"boundary","detail":r["boundary"]}
 for key in ("value","weight"):
  for k,v in r[key+"_states"].items():yield {"kind":"summary","id":key+"_"+k,"detail":v}
 labels=g.get("display")
 for b in r["bins"]:
  i=b["index"]
  yield {"kind":"bin","id":str(i),**{k:b[k] for k in ("lower","upper","upper_closed","count","paired_count","weight","weight_share")},"display_lower":labels[i] if labels else None,"display_upper":labels[i+1] if labels else None}
 for k in ("below","above"):yield {"kind":"outside","id":k,**r[k]}
 for rec in r["records"]:
  yield {"kind":"record",**{k:rec.get(k) for k in ("id","value_state","weight_state","value_raw_json","weight_raw_json","value","weight","assignment")},"detail":rec["paired"]}
def export(obj):
 s=io.StringIO(newline="");w=csv.writer(s,lineterminator="\r\n");w.writerow(FIELDS)
 for r in rows(obj):
  c=[dump(r.get(k)) for k in FIELDS]
  if any(len(x)>4096 for x in c):raise ValueError("cell exceeds 4096 encoded characters")
  w.writerow(c)
 return s.getvalue()
def read_rows(text):
 if len(text)>2_000_000:raise ValueError("CSV too large")
 it=csv.reader(io.StringIO(text,newline=""),strict=True)
 if tuple(next(it,[]))!=FIELDS:raise ValueError("unexpected columns")
 out=[]
 for row in it:
  if len(row)!=len(FIELDS) or len(out)>=153 or any(len(x)>4096 for x in row):raise ValueError("invalid shape")
  v=[json.loads(x) for x in row]
  if [dump(x) for x in v]!=row:raise ValueError("noncanonical JSON cells")
  out.append(dict(zip(FIELDS,v)))
 return out
if __name__=="__main__":
 try:
  b=sys.stdin.buffer.read(65537)
  if len(b)>65536:raise ValueError("input too long")
  sys.stdout.buffer.write(export(json.loads(b)).encode())
 except (ValueError,UnicodeError,RecursionError,csv.Error) as e:print("invalid input:",e,file=sys.stderr);sys.exit(2)
