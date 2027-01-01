"""Evidence-only admission gate for one exact observed nested support model."""
import hashlib,json,os,re,subprocess,sys,tempfile
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(('portable_lattice/l15/ancestor-document-thresholds/thresholds.py', 11699, '48cef3b2f3ef401dd9cc7b42bece5dab7055a944d50395fce19f9b101723de0c'), ('portable_lattice/l15/ancestor-context-support/ancestor.py', 14640, '9942cd437ba587f1a2305bf09da69e1029c1e6277a5717e4df02c876abd88e17'), ('portable_lattice/l15/nested_shape.py', 7604, '04ce1ba4d5ec6043aa5c82aa81e2fced4d2171c93873438e58ebe828b9dd125d'), ('portable_lattice/l15/parent-context/parent_context.py', 14677, 'd518f6da7a4e205b5fd39d5d564f6b943eebb196eed678002536d5a94a77dae4'), ('portable_lattice/l15/parent-joint-support/joint_support.py', 8941, '4b1397e3925cb4d41d3c8acdce7cb1a92e75b5d42d2ba228f9a853042816f05e'), ('portable_lattice/l15/source-bound-joint/source_bound.py', 11506, 'edea918877f3ff98d48fd834e9a31cf8fbd960a49bc9bf3b614141a068f9e1c6'), ('portable_lattice/l16/chunk-stream/stream_quarantine.py', 6403, '9ff18bcfa6cbbc21635a06cb04b23c9db17de11fc3363837a3194747ebbc7c0d'), ('portable_lattice/l16/quarantine.py', 4694, '7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0'), ('portable_lattice/l16/stream-resume/stream_resume.py', 9453, '88e3b9738787dd3783e1f3c6ef8b241e8bf662b90a8def5d500ccca0ed2c15a0'))
A=PINS[0][0];G=PINS[1][0];LIMIT=2*1048576+4096
class PinError(ValueError):pass
def need(v):
 if not v:raise ValueError("INVALID_NESTED_SUPPORT_ADMISSION")
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(v):return sha(canon(v))
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d);d[k]=v
 return d
def integer(s):need(len(s)<=17 and s!="-0");v=int(s);need(abs(v)<=2**53-1);return v
def no(_):raise ValueError("INVALID_NESTED_SUPPORT_ADMISSION")
def rate(a,b):return dict(numerator=a,denominator=b) if b else None
def actual(q,pin):
 need(type(pin) is str and re.fullmatch("[0-9a-f]{64}",pin) is not None)
 held=[]
 for rel,n,h in PINS:
  p=ROOT/rel
  try:
   if p.is_symlink():raise PinError("DEPENDENCY_MISMATCH")
   with p.open("rb") as f:b=f.read(n+1)
  except OSError:raise PinError("DEPENDENCY_MISMATCH") from None
  if len(b)!=n or sha(b)!=h:raise PinError("DEPENDENCY_MISMATCH")
  held.append((rel,b))
 with tempfile.TemporaryDirectory(prefix="l15-nested-admission-") as td:
  root=Path(td)
  for rel,b in held:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  def fixed(entry,req,pin,schema):
   p=subprocess.run([sys.executable,"-I","-B",str(root/entry)],input=canon(req),capture_output=True,cwd=root,env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},timeout=420)
   need(p.returncode==0 and not p.stderr and len(p.stdout)<=1048576 and sha(p.stdout)==pin)
   r=json.loads(p.stdout);need(p.stdout==canon(r)+b"\n" and r["schema"]==schema and r["request_sha256"]==digest(req))
   need(all(r[k] is False for k in ("source_authenticity_verified","source_completeness_verified","cross_snapshot_identity_inferred")));return r
  a=fixed(A,q,pin,"pocket.lattice.l15.ancestor_document_thresholds.v1")
  g=fixed(G,q["g_request"],q["g_stdout_sha256"],"pocket.lattice.l15.ancestor_context_support.v1")
  need(a["g_stdout_sha256"]==q["g_stdout_sha256"]);return a,g
def rational(f):need(type(f) is dict and set(f)=={"numerator","denominator"} and all(type(v) is int for v in f.values()) and 0<=f["numerator"]<=f["denominator"]<=10**9 and f["denominator"]>0)
def count(x,cap):need(type(x) is int and 0<=x<=cap);return x
def contract(q,t):
 need(type(q) is dict and set(q)=={"min_eligible_documents","rejected_policy","clauses"})
 minimum=count(q["min_eligible_documents"],256);policy=q["rejected_policy"];need(policy in ("strict_no_rejected","accepted_only"))
 clauses=q["clauses"];need(type(clauses) is list and 1<=len(clauses)<=4);seen=set()
 for c in clauses:
  need(type(c) is dict and set(c)=={"target","min_qualifying_documents","min_fraction"})
  target=c["target"];need(target=="all" or type(target) is int and 0<=target<len(t));need(target not in seen);seen.add(target)
  n=c["min_qualifying_documents"];f=c["min_fraction"];need(n is not None or f is not None)
  if n is not None:count(n,256)
  if f is not None:rational(f)
 return minimum,policy,clauses
def verified(a,g,t):
 total=count(a["accepted_documents"],256);rejected=count(a["rejected_lines"],256);need(total+rejected<=256 and total==g["accepted_documents"] and rejected==g["rejected_lines"] and total+rejected==g["physical_lines"])
 rows=a["document_histogram"];need(type(rows) is list and len(rows)<=256)
 h={}
 for x in rows:
  need(type(x) is dict and set(x)=={"document_count","eligible_ancestors","qualifying_ancestors"})
  n=count(x["eligible_ancestors"],20000);k=count(x["qualifying_ancestors"],n);v=count(x["document_count"],256);need(v>0 and (n,k) not in h);h[n,k]=v
 need(sum(h.values())==total)
 elig=sum(v for (n,k),v in h.items() if n);positive=sum(v for (n,k),v in h.items() if k)
 need(elig==a["documents_with_eligible_ancestor"]==g["documents_with_eligible_descendant"] and positive==g["documents_with_any_qualifying_descendant"] and total-elig==a["documents_without_eligible_ancestor"])
 need(sum(n*v for (n,k),v in h.items())==a["eligible_ancestor_containers"]==g["eligible_ancestor_containers"] and sum(k*v for (n,k),v in h.items())==a["qualifying_ancestor_containers"]==g["ancestor_any_qualifying"])
 patterns=Counter()
 for (n,k),v in h.items():
  if not n:continue
  flags=tuple((x["min_count"] is None or k>=x["min_count"]) and (x["min_fraction"] is None or k*x["min_fraction"]["denominator"]>=n*x["min_fraction"]["numerator"]) for x in t)
  patterns[flags]+=v
 need(sum(patterns.values())==elig and a["pattern_counts"]==[dict(satisfied=list(f),document_count=v) for f,v in sorted(patterns.items())])
 margins=[sum(n for f,n in patterns.items() if f[i]) for i in range(len(t))]
 need(a["thresholds"]==[dict(threshold=x,qualifying_documents=n,rate=rate(n,elig)) for x,n in zip(t,margins)])
 joint=patterns[(True,)*len(t)];need(joint==a["all_thresholds_qualifying_documents"])
 return total,rejected,elig,margins,joint
def side(a,g,t,minimum,policy,clauses):
 total,rejected,elig,margins,joint=verified(a,g,t)
 reasons=[]
 if policy=="strict_no_rejected" and rejected:reasons.append("rejected_rows_present")
 if elig==0:reasons.append("zero_eligible_documents")
 elif elig<minimum:reasons.append("below_minimum_eligible_documents")
 reports=[]
 for c in clauses:
  n=joint if c["target"]=="all" else margins[c["target"]];floor=c["min_qualifying_documents"];f=c["min_fraction"]
  count_met=None if reasons or floor is None else n>=floor
  fraction_met=None if reasons or f is None else n*f["denominator"]>=elig*f["numerator"]
  met=None if reasons else (count_met is not False and fraction_met is not False)
  reports.append(dict(target=c["target"],qualifying_documents=n,observed_rate=rate(n,elig),minimum_count_met=count_met,minimum_fraction_met=fraction_met,clause_satisfied=met))
 classification="withheld" if reasons else "satisfied" if all(x["clause_satisfied"] for x in reports) else "not_satisfied"
 return dict(classification=classification,withhold_reasons=reasons,accepted_documents=total,rejected_lines=rejected,eligible_documents=elig,documents_without_eligible_ancestor=total-elig,scope="accepted_documents_only" if policy=="accepted_only" else "supplied_no_rejections_required",clauses=reports)
def audit(req):
 need(type(req) is dict and set(req)=={"threshold_request","a_stdout_sha256","contract"} and len(canon(req))<=LIMIT)
 q=req["threshold_request"];need(type(q) is dict and type(q.get("thresholds")) is list and 1<=len(q["thresholds"])<=4)
 t=q["thresholds"];minimum,policy,clauses=contract(req["contract"],t)
 a,g=actual(q,req["a_stdout_sha256"]);sides={s:side(a["sides"][s],g["sides"][s],t,minimum,policy,clauses) for s in ("before","after")}
 classifications={x["classification"] for x in sides.values()};overall="withheld" if "withheld" in classifications else "not_satisfied" if "not_satisfied" in classifications else "satisfied"
 return dict(schema="pocket.lattice.l15.nested_support_admission.v1",request_sha256=digest(req),a_stdout_sha256=req["a_stdout_sha256"],g_stdout_sha256=q["g_stdout_sha256"],contract=req["contract"],classification=overall,sides=sides,source_authenticity_verified=False,source_completeness_verified=False,cross_snapshot_identity_inferred=False,actual_mutation_performed=False,scope="Evidence-only evaluation of explicit supplied nested support contract; no inferred schema, data repair, selection, migration authorization or actual source assurance.")
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(LIMIT+1);need(len(raw)<=LIMIT)
  q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique,parse_int=integer,parse_float=no,parse_constant=no);out=canon(audit(q))+b"\n";need(len(out)<=262144);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.TimeoutExpired):print('{"error":"INVALID_NESTED_SUPPORT_ADMISSION"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
