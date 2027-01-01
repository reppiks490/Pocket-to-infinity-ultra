"""Audit support continuity of a fixed caller-proposed hypothetical binding."""
import hashlib,json,math,os,re,subprocess,sys,tempfile
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(('portable_lattice/l07/ambiguity-explanation/ambiguity_explanation.py', 11784, 'd70307b9cc056630f7afb2a36a44b32c8ce8033e9b81b46451f2fa7ea29e85da'), ('portable_lattice/l07/candidate-delta/candidate_delta.py', 7052, '4d487bd43f97730f8c8897f782d61a948512691d6f27b32da0d5e2f3436bf6e9'), ('portable_lattice/l07/candidate-overlap/overlap.py', 6698, 'd8f47ce9f057f16ce54486c3c345c96aeb09e57b89c98ee9ae825237527c9115'), ('portable_lattice/l07/chain-impact/chain_impact.py', 7117, '07eb97729b050832c32677e13e8b6a6aac6b406530908b456ceb2811119dd3f4'), ('portable_lattice/l07/foreign_key_audit.py', 5004, '38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17'), ('portable_lattice/l07/group-candidate-support/group.py', 7995, '35f9efbed7b3bbb9cf4cd6321ae7749f356e3c4fc20f6c19c168ec930666fe99'), ('portable_lattice/l07/distinct-terminal-feasibility/feasibility.py', 8522, '84aad0e58009bbd4f96463d387cab0f72c66eb7ebbdbb1a6c992c4bc2036cb10'), ('portable_lattice/l07/typed-chain/typed_chain.py', 5222, '5a426c804f5c880bb1639dd5dc4667d3ddfb4229676ce3d33a21a14fadc4ecc9'), ('portable_lattice/l07/shared-terminal-count-profile/profile.py', 9076, 'dd5ca615bbb4e2c6891aa1b1af8b5e6bb8058d00c7967dbcc6f8a06733c58e91'), ('portable_lattice/l07/declared-binding-check/binding_check.py', 10117, '55e6d8d06d8073434385ef3126cba9cc20b897a61c336bf310ad1a7618a0e081'))
I=PINS[-1][0];H=PINS[-2][0];F="portable_lattice/l07/group-candidate-support/group.py";C=PINS[0][0]
LIMIT=1048576+6144
class PinError(ValueError):pass
def need(v):
 if not v:raise ValueError("INVALID_BINDING_PATH_CONTINUITY")
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(v):return sha(canon(v))
def is_digest(v):return type(v) is str and re.fullmatch("[0-9a-f]{64}",v) is not None
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d);d[k]=v
 return d
def integer(s):need(len(s)<=17);return int(s)
def real(s):v=float(s);need(math.isfinite(v));return v
def no(_):raise ValueError("INVALID_BINDING_PATH_CONTINUITY")
def typed(v):
 if type(v) is bool:return "bool",v
 if type(v) is int:need(abs(v)<=2**53-1);return "int",v
 if type(v) is float:need(math.isfinite(v));return "float",v.hex()
 if type(v) is str:need(len(v.encode("utf-8","strict"))<=4096);return "string",v
 raise ValueError("INVALID_BINDING_PATH_CONTINUITY")
def key(row,fields):return None if any(k not in row or row[k] is None for k in fields) else tuple(typed(row[k]) for k in fields)
def held_sources():
 held=[]
 for rel,n,h in PINS:
  p=ROOT/rel
  try:
   if p.is_symlink():raise PinError("DEPENDENCY_MISMATCH")
   with p.open("rb") as f:b=f.read(n+1)
  except OSError:raise PinError("DEPENDENCY_MISMATCH") from None
  if len(b)!=n or sha(b)!=h:raise PinError("DEPENDENCY_MISMATCH")
  held.append((rel,b))
 return held
def fixed(root,path,q,pin,lf,schema,reqkey):
 p=subprocess.run([sys.executable,"-I","-B",str(root/path)],input=canon(q),capture_output=True,cwd=root,env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},timeout=420)
 need(p.returncode==0 and not p.stderr and len(p.stdout)<=4*1048576+1)
 r=json.loads(p.stdout);need(p.stdout==canon(r)+b"\n" and (pin is None or sha(p.stdout if lf else canon(r))==pin) and r["schema"]==schema and r[reqkey]==digest(q))
 need(all(r[k] is False for k in ("actual_resolution_performed","actual_join_performed","actual_mutation_performed","identity_inferred","external_source_verified")))
 return r,sha(p.stdout)
def reconstruct(side,group,c,cq,f):
 imp=cq["impact"];snap=imp[side];children=imp["children"];bridges=snap["bridges"];parents=snap["parents"]
 childids=[key(x,imp["child_identity_keys"]) for x in children];need(None not in childids and len(set(childids))==len(childids))
 childmap={digest(k):i for i,k in enumerate(childids)};need(len(childmap)==len(childids))
 tids=[key(x,imp["terminal_identity_keys"]) for x in parents];tc=Counter(tids)
 bids=[key(x,cq["bridge_identity_keys"]) for x in bridges];bc=Counter(bids)
 rows={x["child_index"]:x for x in c["snapshots"][side]["ambiguous_children"]};edge_sets=[]
 for uid in group:
  i=childmap[uid];r=rows[i];need(r["child_identity_sha256"]==uid and r["actual_bridge_status"]=="ambiguous" and r["actual_terminal_status"]=="blocked_upstream" and r["actual_bridge_index"] is None and r["actual_terminal_parent_index"] is None)
  match=key(children[i],imp["child_keys"]);need(match is not None)
  bi=[j for j,b in enumerate(bridges) if key(b,imp["bridge_keys"])==match]
  need(len(bi)>1 and bi==[x["candidate_bridge_index"] for x in r["candidate_bridge_paths"]] and len(bi)==r["candidate_bridge_count"])
  edges=set()
  for j,path in zip(bi,r["candidate_bridge_paths"]):
   b=bids[j];need(b is not None and bc[b]==1 and path["bridge_identity_status"]=="valid" and path["bridge_identity_sha256"]==digest(b))
   match=key(bridges[j],imp["bridge_parent_keys"]);need(match is not None)
   pi=[k for k,p in enumerate(parents) if key(p,imp["parent_keys"])==match]
   need(pi and pi==[x["candidate_terminal_parent_index"] for x in path["terminal_candidates"]] and len(pi)==path["terminal_candidate_count"])
   for k,tr in zip(pi,path["terminal_candidates"]):
    t=tids[k];need(t is not None and tc[t]==1 and tr["terminal_identity_status"]=="valid" and tr["terminal_identity_sha256"]==digest(t))
    edges.add((b,t))
  need(len(edges)==r["terminal_candidate_incidence_count"] and len({t for b,t in edges})==r["distinct_complete_terminal_identity_count"]);edge_sets.append(edges)
 terminal_sets=[{t for b,t in e} for e in edge_sets];bridge_sets=[{b for b,t in e} for e in edge_sets]
 def edge_id(x):return dict(bridge_identity_sha256=digest(x[0]),terminal_identity_sha256=digest(x[1]))
 terminal_masks=None
 for name,sets,encode in (("bridges",bridge_sets,digest),("terminals",terminal_sets,digest),("edges",edge_sets,edge_id)):
  union=set().union(*sets);membership={v:sum(1<<i for i,s in enumerate(sets) if v in s) for v in union};counts=Counter(membership.values());r=f["snapshots"][side][name]
  want=[dict(mask=m,count=n,first_witness=min((encode(v) for v,k in membership.items() if k==m),key=canon)) for m,n in sorted(counts.items())]
  need(r["union_count"]==len(union) and r["individual_counts"]==[len(s) for s in sets] and r["occupied_masks"]==want)
  need(r["inclusive_subsets"]==[dict(mask=m,shared_count=sum(n for k,n in counts.items() if k&m==m)) for m in range(1,1<<len(group))])
  if name=="terminals":need(len(union)<=256);terminal_masks=membership
 return edge_sets,terminal_masks
def audit(q):
 need(type(q) is dict and set(q)=={"binding_request","i_stdout_sha256"} and len(canon(q))<=LIMIT and is_digest(q["i_stdout_sha256"]))
 req=q["binding_request"];need(type(req) is dict and req.get("side")=="before")
 held=held_sources()
 with tempfile.TemporaryDirectory(prefix="l07-binding-continuity-") as td:
  root=Path(td)
  for rel,b in held:
   dest=root/rel;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
  ib,_=fixed(root,I,req,q["i_stdout_sha256"],True,"pocket.lattice.l07.declared_binding_check.v1","request_sha256")
  need(ib["side"]=="before" and ib["actual_assignment_selected"] is False)
  h=req["profile_request"];hr,_=fixed(root,H,h,req["h_stdout_sha256"],True,"pocket.lattice.l07.shared_terminal_count_profile.v1","request_sha256")
  g=h["feasibility_request"];fq=g["group_request"];f,_=fixed(root,F,fq,g["f_stdout_sha256"],True,"pocket.lattice.l07.group_candidate_support.v1","input_sha256")
  result=dict(schema="pocket.lattice.l07.declared_binding_path_continuity.v1",request_sha256=digest(q),i_stdout_sha256=q["i_stdout_sha256"],group_size=ib["group_size"],actual_resolution_performed=False,actual_join_performed=False,actual_mutation_performed=False,actual_assignment_selected=False,identity_inferred=False,external_source_verified=False,scope="Only caller-proposed hypothetical typed binding support across supplied snapshots; no selected route, inferred identity or physical persistence.")
  need(hr["comparison"]==f["comparison"] and hr["group_size"]==ib["group_size"]==len(f["group"]) and hr["group_order_sha256"]==digest(f["group"]))
  if ib["classification"]=="withheld":
   need(hr["comparison"]=="withheld" and req["bindings"] is None);return dict(result,classification="withheld",support_categories=None,support_edge_counts=None,after_full_feasible=None,after_i_stdout_sha256=None,before_shared_count=None,after_shared_count=None,after_within_shared_interval=None)
  need(ib["classification"] in ("valid_within_shared_interval","valid_outside_shared_interval") and hr["comparison"]=="compared")
  d=fq["overlap"]["delta"];cq=d["explanation"];c,_=fixed(root,C,cq,d["explanation_sha256"],False,"pocket.lattice.l07.ambiguity_explanation.v1","input_sha256")
  need(f["explanation_sha256"]==d["explanation_sha256"] and f["impact_sha256"]==c["impact_sha256"])
  group=f["group"];b,bm=reconstruct("before",group,c,cq,f);a,am=reconstruct("after",group,c,cq,f)
  proposed={x["child_identity_sha256"]:tuple(typed(v) for v in x["terminal_identity_values"]) for x in req["bindings"]}
  need(set(proposed)==set(group) and len(set(proposed.values()))==len(group))
  categories=Counter();total=Counter()
  for i,uid in enumerate(group):
   t=proposed[uid];left={edge[0] for edge in b[i] if edge[1]==t};right={edge[0] for edge in a[i] if edge[1]==t};need(left)
   shared=left&right;total.update(before=len(left),after=len(right),retained=len(shared),lost=len(left-right),added=len(right-left))
   status="terminal_no_longer_candidate" if not right else "exact_same_support" if left==right else "changed_with_retained_support" if shared else "all_support_replaced";categories[status]+=1
  need(sum(categories.values())==len(group) and total["before"]==total["retained"]+total["lost"] and total["after"]==total["retained"]+total["added"])
  bs=sum(bm[v].bit_count()>1 for v in proposed.values());need(bs==ib["shared_terminal_count"] and hr["snapshots"]["before"]["full_shared_count_profile"][bs]>0)
  af=hr["snapshots"]["after"]["full_total"]>0
  after_sha=after_shared=after_allowed=None
  if not categories["terminal_no_longer_candidate"]:
   aq=dict(req,side="after");ar,after_sha=fixed(root,I,aq,None,True,"pocket.lattice.l07.declared_binding_check.v1","request_sha256")
   after_shared=sum(am[v].bit_count()>1 for v in proposed.values());after_allowed=hr["minimum_shared"]<=after_shared<=hr["maximum_shared"]
   need(af and hr["snapshots"]["after"]["full_shared_count_profile"][after_shared]>0 and ar["shared_terminal_count"]==after_shared and ar["within_shared_interval"]==after_allowed and ar["actual_assignment_selected"] is False)
  cl="binding_not_candidate_after" if categories["terminal_no_longer_candidate"] else "binding_still_candidate"
  return dict(result,classification=cl,support_categories={k:categories[k] for k in ("terminal_no_longer_candidate","exact_same_support","changed_with_retained_support","all_support_replaced")},support_edge_counts={k:total[k] for k in ("before","after","retained","lost","added")},after_full_feasible=af,after_i_stdout_sha256=after_sha,before_shared_count=bs,after_shared_count=after_shared,after_within_shared_interval=after_allowed,actual_terminal_status="blocked_upstream_for_all_group_children")
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(LIMIT+1);need(len(raw)<=LIMIT)
  q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique,parse_int=integer,parse_float=real,parse_constant=no)
  out=canon(audit(q))+b"\n";need(len(out)<=262144);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.TimeoutExpired):print('{"error":"INVALID_BINDING_PATH_CONTINUITY"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
