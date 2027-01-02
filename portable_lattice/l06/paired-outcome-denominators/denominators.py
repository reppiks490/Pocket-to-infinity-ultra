"""Exact supplied same-snapshot outcome denominator comparison."""
import hashlib,json,math,os,re,subprocess,sys,tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(
 ("portable_lattice/l06/observed-frontier/observed_frontier.py",8842,"dcbe2e69008415d6f51a960e7ff0dad069be6f469476d25d0ecb1aad717a68ce"),
 ("portable_lattice/l06/missingness.py",6459,"ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7"),
)
A=PINS[0][0];M=PINS[1][0]
MAX_INPUT=512*1024;MAX_OUTPUT=1024*1024;MAX_ROWS=256
class PinError(ValueError):pass
def need(x):
 if not x:raise ValueError("INVALID_OUTCOME_DENOMINATORS")
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d);d[k]=v
 return d
def integer(s):need(len(s)<=17);v=int(s);need(abs(v)<=(1<<53)-1);return v
def real(s):v=float(s);need(math.isfinite(v));return v
def nonfinite(_):raise ValueError("INVALID_OUTCOME_DENOMINATORS")
def pinned():
 files=[]
 for rel,size,d in PINS:
  p=ROOT/rel
  try:
   if p.is_symlink():raise PinError("DEPENDENCY_MISMATCH")
   with p.open("rb") as f:b=f.read(size+1)
  except OSError:raise PinError("DEPENDENCY_MISMATCH") from None
  if len(b)!=size or sha(b)!=d:raise PinError("DEPENDENCY_MISMATCH")
  files.append((rel,b))
 return files
def execute(root,entry,q):
 need(entry in (A,M))
 p=subprocess.run([sys.executable,"-I","-B",str(root/entry)],input=canon(q),capture_output=True,cwd=root,env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},timeout=30)
 need(p.returncode==0 and not p.stderr and len(p.stdout)<=8*1024*1024+1)
 r=json.loads(p.stdout)
 if entry==A:need(p.stdout==canon(r)+b"\n")
 return r,sha(p.stdout)
def state(row,k):return "MISSING" if k not in row else "NULL" if row[k] is None else "OBSERVED"
def complete(row,fields):return all(state(row,k)=="OBSERVED" for k in fields)
def count_rate(rows,indices,name):
 n=sum(rows[i][name] is True for i in indices);d=len(indices)
 need(all(type(rows[i][name]) is bool for i in indices))
 return dict(denominator=d,true=n,false=d-n,rate=str(Fraction(n,d)) if d else None)
def diff(x,y):
 return None if x["rate"] is None or y["rate"] is None else str(Fraction(y["rate"])-Fraction(x["rate"]))
def sign(x):return "unavailable" if x is None else "equal" if Fraction(x)==0 else "right_higher" if Fraction(x)>0 else "left_higher"
def verify_root(r,rows,columns,expected):
 need(r["schema"]=="pocket.lattice.l06.missingness_cooccurrence.v1" and r["columns"]==columns and r["row_count"]==len(rows))
 hist=Counter(tuple(state(row,k) for k in columns) for row in rows)
 need(r["patterns"]==[dict(states=list(k),count=w) for k,w in sorted(hist.items())])
 need(sha(canon(r))==expected)
 counts=[]
 for k in columns:
  c=Counter(state(row,k) for row in rows);counts.append(dict(column=k,denominator=len(rows),absent=c["MISSING"],null=c["NULL"],observed=c["OBSERVED"],unobserved=c["MISSING"]+c["NULL"]))
 need(r["column_counts"]==counts)
 return counts

def audit(req):
 need(type(req) is dict and set(req)=={"frontier_request","frontier_stdout_sha256","analyses"} and len(canon(req))<=MAX_INPUT)
 q=req["frontier_request"];need(type(q) is dict and set(q)=={"required_columns","candidates","strata"})
 need(type(q["candidates"]) is list and len(q["candidates"])<=8 and type(q["strata"]) is list and 1<=len(q["strata"])<=4)
 need(all(type(s) is dict and type(s.get("rows")) is list for s in q["strata"]) and sum(len(s["rows"]) for s in q["strata"])<=MAX_ROWS)
 pin=req["frontier_stdout_sha256"];need(type(pin) is str and re.fullmatch("[0-9a-f]{64}",pin) is not None)
 a=req["analyses"];need(type(a) is list and len(a)==2)
 # Validate outer nomination shape before invoking exact A.
 for x in a:
  need(type(x) is dict and set(x)=={"analysis_id","outcome_column","optional_columns"})
  need(type(x["analysis_id"]) is str and bool(x["analysis_id"].strip()) and len(x["analysis_id"].encode("utf-8"))<=128 and not any(ord(c)<32 or ord(c)==127 for c in x["analysis_id"]))
  need(type(x["outcome_column"]) is str and type(x["optional_columns"]) is list and len(x["optional_columns"])<=8 and all(type(k) is str for k in x["optional_columns"]) and len(set(x["optional_columns"]))==len(x["optional_columns"]))
 need(a[0]["analysis_id"]!=a[1]["analysis_id"] and a[0]["outcome_column"]!=a[1]["outcome_column"])
 saved=pinned()
 with tempfile.TemporaryDirectory(prefix="l06-denominator-") as td:
  root=Path(td)
  for p,b in saved:
   path=root/p;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b)
  f,fs=execute(root,A,q);need(fs==pin and f["schema"]=="pocket.lattice.l06.complete_case_frontier.v1")
  required=f["required_columns"];candidates=[x["column"] for x in f["candidates"]];columns=required+candidates
  need(required==sorted(q["required_columns"]) and candidates==sorted(x["column"] for x in q["candidates"]))
  fields=[]
  for x in a:
   need(set(x["optional_columns"])<=set(candidates));chosen=required+sorted(x["optional_columns"]);need(x["outcome_column"] in chosen);fields.append(chosen)
  strata=sorted(q["strata"],key=lambda x:x["stratum_id"]);need([s["stratum_id"] for s in strata]==f["support_vector_strata"])
  reports=[]
  # A's combined report concatenates original supplied stratum order.
  combined=[r for s in q["strata"] for r in s["rows"]]
  mr,_=execute(root,M,dict(rows=combined,columns=columns));verify_root(mr,combined,columns,f["upstream_combined_report_sha256"])
  for idx,s in enumerate(strata):
   rows=s["rows"];up=f["strata"][idx];need(up["stratum_id"]==s["stratum_id"] and up["row_count"]==len(rows))
   mr,_=execute(root,M,dict(rows=rows,columns=columns));cols=verify_root(mr,rows,columns,up["upstream_report_sha256"]);need(cols==up["column_counts"])
   required_complete=sum(complete(r,required) for r in rows);need(required_complete==up["required_complete"]==f["required_complete_support"][idx])
   # Preserve every actual frontier support claim even when nominated
   # subset is dominated/infeasible and absent from its objective frontier.
   for entry in [x for g in f["frontier_by_optional_count"] for x in g["subsets"]]+f["global_frontier"]:
    need(entry["complete_support"][idx]==sum(complete(r,required+entry["optional_columns"]) for r in rows))
   ids=[];states=[]
   for spec,field in zip(a,fields):
    name=spec["outcome_column"];c=Counter(state(r,name) for r in rows)
    need(all(state(r,name)!="OBSERVED" or type(r[name]) is bool for r in rows))
    states.append(dict(absent=c["MISSING"],null=c["NULL"],observed=c["OBSERVED"]))
    ids.append({i for i,r in enumerate(rows) if complete(r,field)})
   x,y=ids;shared=x&y;membership=dict(both=len(shared),left_only=len(x-y),right_only=len(y-x),neither=len(rows)-len(x|y))
   need(sum(membership.values())==len(rows) and max(len(x),len(y))<=required_complete)
   # A's exact root state pattern independently proves these denominators.
   for selected,den in ((fields[0],len(x)),(fields[1],len(y)),(sorted(set(fields[0]+fields[1])),len(shared))):
    positions=[columns.index(k) for k in selected];need(sum(p["count"] for p in mr["patterns"] if all(p["states"][i]=="OBSERVED" for i in positions))==den)
   analyses=[]
   for spec,chosen,st,ind in zip(a,fields,states,ids):
    own=count_rate(rows,ind,spec["outcome_column"]);com=count_rate(rows,shared,spec["outcome_column"]);exclusive=count_rate(rows,ind-shared,spec["outcome_column"])
    need(own["true"]==com["true"]+exclusive["true"] and own["false"]==com["false"]+exclusive["false"] and sum(st.values())==len(rows))
    analyses.append(dict(analysis_id=spec["analysis_id"],outcome_column=spec["outcome_column"],complete_fields=chosen,outcome_states=st,own=own,common=com,exclusive=exclusive,
                         original_minimum_complete_met=len(ind)>=s["minimum_complete"]))
   own=diff(analyses[0]["own"],analyses[1]["own"]);common=diff(analyses[0]["common"],analyses[1]["common"])
   od,cd=sign(own),sign(common)
   pattern="unavailable" if "unavailable" in (od,cd) else "same_direction" if od==cd else "opposite_direction" if {od,cd}=={"left_higher","right_higher"} else "tie_change"
   reports.append(dict(stratum_id=s["stratum_id"],row_count=len(rows),required_complete=required_complete,membership=membership,upstream_report_sha256=up["upstream_report_sha256"],analyses=analyses,
       own_rate_difference_right_minus_left=own,common_rate_difference_right_minus_left=common,own_direction=od,common_direction=cd,direction_comparison=pattern))
 return dict(schema="pocket.lattice.l06.paired_outcome_denominators.v1",request_sha256=sha(canon(req)),frontier_stdout_sha256=fs,
    snapshot_sha256=sha(canon(q)),combined_missingness_receipt_sha256=f["upstream_combined_report_sha256"],scope="Two explicitly nominated Boolean outcomes on supplied same-snapshot complete-case subsets. Exact per-stratum denominators, not population inference, causal comparison, imputation or recommended selection.",strata=reports,
    pooled=False,actual_selection_performed=False,imputation_performed=False,population_inference_verified=False)

def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);need(len(raw)<=MAX_INPUT)
  q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique,parse_int=integer,parse_float=real,parse_constant=nonfinite)
  out=canon(audit(q))+b"\n";need(len(out)<=MAX_OUTPUT);sys.stdout.buffer.write(out);return 0
 except PinError:
  print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.TimeoutExpired):
  print('{"error":"INVALID_OUTCOME_DENOMINATORS"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
