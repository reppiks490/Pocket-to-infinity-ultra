"""Canonical typed JSON cells in CRLF CSV for exact closed interval batch."""
import csv,io,json,sys
from sparse_portable import evaluate
FIELDS=("kind","id","operation","left_state","left_raw_json","right_state","right_raw_json","status","exact_lower","exact_upper","outer_lower","outer_upper","inner_lower","inner_upper","grid_points_exact","grid_points_safe","detail")
def dump(x):return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False)
def rows(obj):
 r=evaluate(obj)
 for k in ("schema_version","declared","places","both_observed","bounded","undefined","incomplete","both_observed_coverage","bounded_fraction_of_observed"):
  yield {"kind":"summary","id":k,"detail":r[k]}
 for side in ("left","right"):
  for k,v in r[side+"_counts"].items():yield {"kind":"summary","id":side+"_"+k,"detail":v}
 for x in r["items"]:
  a=x["result"] or {};g=x["grid"] or {};lo,hi=a.get("bounds") or (None,None);ol,ou=g.get("outer") or (None,None);il,iu=g.get("inner") or (None,None)
  yield {"kind":"record","id":x["id"],"operation":x["op"],"left_state":x["left_state"],"left_raw_json":x.get("left_raw_json"),"right_state":x["right_state"],"right_raw_json":x.get("right_raw_json"),"status":x["status"],"exact_lower":lo,"exact_upper":hi,"outer_lower":ol,"outer_upper":ou,"inner_lower":il,"inner_upper":iu,"grid_points_exact":g.get("grid_points",{}).get("exact"),"grid_points_safe":g.get("grid_points",{}).get("safe_number"),"detail":{"exact_width":a.get("width"),"lower_expansion":g.get("lower_expansion"),"upper_expansion":g.get("upper_expansion")} if x["status"]=="bounded" else None}
def export(obj):
 s=io.StringIO(newline="");w=csv.writer(s,lineterminator="\r\n");w.writerow(FIELDS)
 for r in rows(obj):
  cells=[dump(r.get(k)) for k in FIELDS]
  if any(len(c)>4096 for c in cells):raise ValueError("cell exceeds 4096 encoded chars")
  w.writerow(cells)
 return s.getvalue()
def read_rows(text):
 if len(text)>2_000_000:raise ValueError("CSV too large")
 it=csv.reader(io.StringIO(text,newline=""),strict=True)
 if tuple(next(it,[]))!=FIELDS:raise ValueError("unexpected columns")
 out=[]
 for row in it:
  if len(row)!=len(FIELDS) or len(out)>=83 or any(len(c)>4096 for c in row):raise ValueError("invalid grid shape")
  v=[json.loads(c) for c in row]
  if [dump(c) for c in v]!=row:raise ValueError("noncanonical JSON cells")
  out.append(dict(zip(FIELDS,v)))
 return out
if __name__=="__main__":
 try:
  b=sys.stdin.buffer.read(65537)
  if len(b)>65536:raise ValueError("input too long")
  sys.stdout.buffer.write(export(json.loads(b)).encode())
 except (ValueError,UnicodeError,RecursionError,csv.Error) as e:print("invalid input:",e,file=sys.stderr);sys.exit(2)
