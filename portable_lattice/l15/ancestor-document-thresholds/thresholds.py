"""Anonymous document-level support of caller-nominated ancestor thresholds."""
import base64,hashlib,json,math,os,re,subprocess,sys,tempfile
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(('portable_lattice/l15/ancestor-context-support/ancestor.py', 14640, '9942cd437ba587f1a2305bf09da69e1029c1e6277a5717e4df02c876abd88e17'), ('portable_lattice/l15/nested_shape.py', 7604, '04ce1ba4d5ec6043aa5c82aa81e2fced4d2171c93873438e58ebe828b9dd125d'), ('portable_lattice/l15/parent-context/parent_context.py', 14677, 'd518f6da7a4e205b5fd39d5d564f6b943eebb196eed678002536d5a94a77dae4'), ('portable_lattice/l15/parent-joint-support/joint_support.py', 8941, '4b1397e3925cb4d41d3c8acdce7cb1a92e75b5d42d2ba228f9a853042816f05e'), ('portable_lattice/l15/source-bound-joint/source_bound.py', 11506, 'edea918877f3ff98d48fd834e9a31cf8fbd960a49bc9bf3b614141a068f9e1c6'), ('portable_lattice/l16/chunk-stream/stream_quarantine.py', 6403, '9ff18bcfa6cbbc21635a06cb04b23c9db17de11fc3363837a3194747ebbc7c0d'), ('portable_lattice/l16/quarantine.py', 4694, '7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0'), ('portable_lattice/l16/stream-resume/stream_resume.py', 9453, '88e3b9738787dd3783e1f3c6ef8b241e8bf662b90a8def5d500ccca0ed2c15a0'))
G=PINS[0][0];C="portable_lattice/l15/source-bound-joint/source_bound.py"
MAX=2*1024*1024+2048
class PinError(ValueError):pass
def need(x):
 if not x:raise ValueError("INVALID_ANCESTOR_THRESHOLD")
def sha(x):return hashlib.sha256(x).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d);d[k]=v
 return d
def integer(s):need(len(s)<=17 and s!="-0");v=int(s);need(abs(v)<=2**53-1);return v
def inner_int(s):need(len(s)<=17);v=int(s);need(abs(v)<=2**53-1);return v
def real(s):need(len(s)<=512);v=float(s);need(math.isfinite(v));return v
def no(_):raise ValueError("INVALID_ANCESTOR_THRESHOLD")
def load_inner(s):return json.loads(s,object_pairs_hook=unique,parse_float=real,parse_int=inner_int,parse_constant=no)
def rate(a,b):return dict(numerator=a,denominator=b) if b else None
def calls(q,pin):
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
 with tempfile.TemporaryDirectory(prefix="l15-ancestor-thresholds-") as td:
  root=Path(td)
  for rel,b in held:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  results=[]
  for entry,req,digest,cap,schema in ((G,q,pin,1024*1024,"pocket.lattice.l15.ancestor_context_support.v1"),(C,q["c_request"],q["c_stdout_sha256"],4*1024*1024,"pocket.lattice.l15.source_bound_joint_support.v1")):
   p=subprocess.run([sys.executable,"-I","-B",str(root/entry)],input=canon(req),capture_output=True,cwd=root,env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},timeout=180)
   need(p.returncode==0 and not p.stderr and len(p.stdout)<=cap and sha(p.stdout)==digest);r=json.loads(p.stdout)
   need(canon(r)+b"\n"==p.stdout and r["schema"]==schema and r["request_sha256"]==sha(canon(req)));results.append(r)
 return results
def documents(q,info,field):
 raw=bytearray()
 for chunk in q["prefix"]["chunks"]+q["suffix_chunks"]:
  b=base64.b64decode(chunk["base64"],validate=True);need(base64.b64encode(b).decode()==chunk["base64"] and len(b)==chunk["length"] and chunk["offset"]==len(raw) and sha(b)==chunk["sha256"] and len(raw)+len(b)<=262144);raw.extend(b)
 raw=bytes(raw);need(len(raw)==q["total_bytes"]==info["source_bytes"] and sha(raw)==q["source_sha256"]==info["source_sha256"])
 parts=raw.split(b"\n");lines=[x+b"\n" for x in parts[:-1]]+([parts[-1]] if parts[-1] else [])
 ok={x["physical_line"]:x for x in info["accepted_document_bindings"]};bad={x["physical_line"]:x for x in info["rejected_lines"]}
 need(set(ok).isdisjoint(bad) and set(ok)|set(bad)==set(range(1,len(lines)+1)) and info["counts"]==dict(lines=len(lines),accepted=len(ok),rejected=len(bad)))
 out=[];inventory=[];offset=0
 for i,b in enumerate(lines,1):
  h=sha(b);item=dict(line=i,offset=offset,length=len(b),sha256=h);offset+=len(b)
  if i in bad:
   need(bad[i]["physical_line_sha256"]==h);inventory.append(dict(item,status="rejected",reason=bad[i]["reason"]));continue
  rec=load_inner(b.decode("utf-8","strict"));need(type(rec) is dict and type(rec[field]) is str);doc=load_inner(rec[field]);out.append(doc)
  need(ok[i]==dict(accepted_document_ordinal=len(out),physical_line=i,physical_line_sha256=h,document_sha256=sha(canon(doc))))
  inventory.append(dict(item,status="accepted"))
 need(sha(canon(out))==info["accepted_documents_sha256"] and sha(canon(inventory))==info["complete_line_inventory_sha256"] and offset==len(raw));return out
def walk(v,path):
 if not path:return [v]
 node,*rest=path
 if "key" in node:return walk(v[node["key"]],rest) if type(v) is dict and node["key"] in v else []
 if type(v) is not list:return []
 if "index" in node:return walk(v[node["index"]],rest) if 0<=node["index"]<len(v) else []
 return [x for child in v for x in walk(child,rest)]
def predicate(p,contracts,keys,mode):
 for k in keys:
  c=contracts[k]
  if mode=="present":ok=k in p
  elif mode=="nonnull":ok=k in p and p[k] is not None
  elif k not in p:ok=not c["required"]
  elif p[k] is None:ok=c["nullable"]
  else:
   ok=type(p[k]) is {"string":str,"integer":int,"real":float,"boolean":bool,"array":list,"object":dict}[c["allowed_kind"]]
   if ok and c["cardinality"] is not None:ok=c["cardinality"]["min"]<=len(p[k])<=c["cardinality"]["max"]
  if not ok:return False
 return True
def summarize(docs,c,cut,g,thresholds):
 path=c["parent_path"];contracts={x["key"]:x for x in c["child_contracts"]};keys=c["witness_subset"]["keys"];mode=c["witness_subset"]["mode"]
 hist=Counter();dh=Counter();scalar=Counter();no_prefix=doc_container=doc_eligible=doc_any=doc_every=doc_every_eligible=0;prefix_count=0
 for doc in docs:
  local=[];anc=walk(doc,path[:cut]);prefix_count+=len(anc);no_prefix+=not anc
  for a in anc:
   if type(a) not in (dict,list):
    scalar[{type(None):"null",bool:"boolean",int:"integer",float:"real",str:"string"}[type(a)]]+=1;continue
   parents=[p for p in walk(a,path[cut:]) if type(p) is dict];local.append((len(parents),sum(predicate(p,contracts,keys,mode) for p in parents)))
  direct=[p for p in walk(doc,path) if type(p) is dict]
  need(sum(n for n,k in local)==len(direct) and sum(k for n,k in local)==sum(predicate(p,contracts,keys,mode) for p in direct))
  hist.update(local);n=sum(1 for a,b in local if a);k=sum(1 for a,b in local if b)
  dh[n,k]+=1;doc_container+=bool(local);doc_eligible+=bool(n);doc_any+=bool(k);doc_every+=bool(local) and k==len(local);doc_every_eligible+=bool(n) and k==n
 total=sum(hist.values());e=sum(v for (n,k),v in hist.items() if n);a=sum(v for (n,k),v in hist.items() if k);allq=sum(v for (n,k),v in hist.items() if n and n==k)
 expected=dict(accepted_documents=len(docs),prefix_occurrences=prefix_count,noncontainer_prefix_occurrences=sum(scalar.values()),noncontainer_kind_counts={k:scalar[k] for k in ("null","boolean","integer","real","string")},documents_without_prefix=no_prefix,ancestor_container_count=total,eligible_ancestor_containers=e,ancestor_containers_without_eligible_parent=total-e,ancestor_none_qualifying=e-a,ancestor_any_qualifying=a,ancestor_all_qualifying=allq,ancestor_partial_qualifying=a-allq,ancestor_any_rate=rate(a,total),eligible_ancestor_any_rate=rate(a,e),ancestor_histogram=[dict(eligible_parents=n,qualifying_parents=k,ancestor_count=v) for (n,k),v in sorted(hist.items())],eligible_parents=sum(n*v for (n,k),v in hist.items()),qualifying_parents=sum(k*v for (n,k),v in hist.items()),documents_with_ancestor_container=doc_container,documents_with_eligible_descendant=doc_eligible,documents_with_any_qualifying_descendant=doc_any,documents_with_every_container_qualifying=doc_every,documents_with_every_eligible_container_qualifying=doc_every_eligible,every_container_qualifying_rate=rate(doc_every,doc_container),every_eligible_container_qualifying_rate=rate(doc_every_eligible,doc_eligible))
 need(all(g[k]==v for k,v in expected.items()) and sum(dh.values())==len(docs) and sum(n*v for (n,k),v in dh.items())==e and sum(k*v for (n,k),v in dh.items())==a)
 patterns=Counter()
 for (n,k),v in dh.items():
  if not n:continue
  flags=tuple((x["min_count"] is None or k>=x["min_count"]) and (x["min_fraction"] is None or k*x["min_fraction"]["denominator"]>=n*x["min_fraction"]["numerator"]) for x in thresholds)
  patterns[flags]+=v
 need(sum(patterns.values())==doc_eligible)
 reports=[]
 for i,x in enumerate(thresholds):
  v=sum(n for flags,n in patterns.items() if flags[i]);reports.append(dict(threshold=x,qualifying_documents=v,rate=rate(v,doc_eligible)))
 return dict(accepted_documents=len(docs),rejected_lines=g["rejected_lines"],documents_with_eligible_ancestor=doc_eligible,documents_without_eligible_ancestor=len(docs)-doc_eligible,eligible_ancestor_containers=e,qualifying_ancestor_containers=a,document_histogram=[dict(eligible_ancestors=n,qualifying_ancestors=k,document_count=v) for (n,k),v in sorted(dh.items())],thresholds=reports,all_thresholds_qualifying_documents=patterns[(True,)*len(thresholds)],pattern_counts=[dict(satisfied=list(f),document_count=n) for f,n in sorted(patterns.items())])
def audit(q):
 need(type(q) is dict and set(q)=={"g_request","g_stdout_sha256","thresholds"} and len(canon(q))<=MAX)
 t=q["thresholds"];need(type(t) is list and 1<=len(t)<=4)
 for x in t:
  need(type(x) is dict and set(x)=={"min_count","min_fraction"});n=x["min_count"];f=x["min_fraction"];need(n is not None or f is not None)
  if n is not None:need(type(n) is int and 1<=n<=20000)
  if f is not None:need(type(f) is dict and set(f)=={"numerator","denominator"} and all(type(v) is int for v in f.values()) and 0<=f["numerator"]<=f["denominator"]<=10**9 and f["denominator"]>0)
 gr=q["g_request"];g,c=calls(gr,q["g_stdout_sha256"]);cr=gr["c_request"];sides={}
 for s in ("before","after"):
  info=c["sources"][s];d=documents(cr[s+"_resume"],info,cr["document_field"])
  need(g["sides"][s]["source_sha256"]==info["source_sha256"] and g["sides"][s]["physical_lines"]==info["counts"]["lines"] and g["sides"][s]["rejected_lines"]==info["counts"]["rejected"])
  sides[s]=summarize(d,cr,gr["ancestor_prefix_length"],g["sides"][s],t)
 return dict(schema="pocket.lattice.l15.ancestor_document_thresholds.v1",request_sha256=sha(canon(q)),g_stdout_sha256=q["g_stdout_sha256"],sides=sides,scope="Anonymous observed document support under explicitly nominated structural ancestor thresholds; no inferred schema, identity, source completeness, actual selection or population inference.",source_authenticity_verified=False,source_completeness_verified=False,cross_snapshot_identity_inferred=False)
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX+1);need(len(raw)<=MAX)
  q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique,parse_int=integer,parse_float=no,parse_constant=no);out=canon(audit(q))+b"\n";need(len(out)<=1024*1024);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.TimeoutExpired):print('{"error":"INVALID_ANCESTOR_THRESHOLD"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
