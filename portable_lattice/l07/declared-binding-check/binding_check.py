"""Verify one caller-supplied hypothetical binding, never construct or select one."""
import hashlib,json,math,os,re,subprocess,sys,tempfile
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(('portable_lattice/l07/ambiguity-explanation/ambiguity_explanation.py', 11784, 'd70307b9cc056630f7afb2a36a44b32c8ce8033e9b81b46451f2fa7ea29e85da'), ('portable_lattice/l07/candidate-delta/candidate_delta.py', 7052, '4d487bd43f97730f8c8897f782d61a948512691d6f27b32da0d5e2f3436bf6e9'), ('portable_lattice/l07/candidate-overlap/overlap.py', 6698, 'd8f47ce9f057f16ce54486c3c345c96aeb09e57b89c98ee9ae825237527c9115'), ('portable_lattice/l07/chain-impact/chain_impact.py', 7117, '07eb97729b050832c32677e13e8b6a6aac6b406530908b456ceb2811119dd3f4'), ('portable_lattice/l07/foreign_key_audit.py', 5004, '38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17'), ('portable_lattice/l07/group-candidate-support/group.py', 7995, '35f9efbed7b3bbb9cf4cd6321ae7749f356e3c4fc20f6c19c168ec930666fe99'), ('portable_lattice/l07/distinct-terminal-feasibility/feasibility.py', 8522, '84aad0e58009bbd4f96463d387cab0f72c66eb7ebbdbb1a6c992c4bc2036cb10'), ('portable_lattice/l07/typed-chain/typed_chain.py', 5222, '5a426c804f5c880bb1639dd5dc4667d3ddfb4229676ce3d33a21a14fadc4ecc9'), ('portable_lattice/l07/shared-terminal-count-profile/profile.py', 9076, 'dd5ca615bbb4e2c6891aa1b1af8b5e6bb8058d00c7967dbcc6f8a06733c58e91'))
H=PINS[-1][0];F="portable_lattice/l07/group-candidate-support/group.py";C=PINS[0][0]
LIMIT=1048576+4096
class PinError(ValueError):pass
def need(v):
 if not v:raise ValueError("INVALID_DECLARED_BINDING")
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
def no(_):raise ValueError("INVALID_DECLARED_BINDING")
def typed(v):
 if type(v) is bool:return "bool",v
 if type(v) is int:need(abs(v)<=2**53-1);return "int",v
 if type(v) is float:need(math.isfinite(v));return "float",v.hex()
 if type(v) is str:need(len(v.encode("utf-8","strict"))<=4096);return "string",v
 raise ValueError("INVALID_DECLARED_BINDING")
def key(row,fields):return None if any(k not in row or row[k] is None for k in fields) else tuple(typed(row[k]) for k in fields)
def calls(h,pin):
 need(is_digest(pin))
 held=[]
 for rel,n,d in PINS:
  p=ROOT/rel
  try:
   if p.is_symlink():raise PinError("DEPENDENCY_MISMATCH")
   with p.open("rb") as f:b=f.read(n+1)
  except OSError:raise PinError("DEPENDENCY_MISMATCH") from None
  if len(b)!=n or sha(b)!=d:raise PinError("DEPENDENCY_MISMATCH")
  held.append((rel,b))
 with tempfile.TemporaryDirectory(prefix="l07-declared-binding-") as td:
  root=Path(td)
  for rel,b in held:
   dest=root/rel;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
  def fixed(path,q,pin,lf,schema,reqkey):
   p=subprocess.run([sys.executable,"-I","-B",str(root/path)],input=canon(q),capture_output=True,cwd=root,env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},timeout=180)
   need(p.returncode==0 and not p.stderr and len(p.stdout)<=4*1048576+1)
   r=json.loads(p.stdout);need(p.stdout==canon(r)+b"\n" and sha(p.stdout if lf else canon(r))==pin and r["schema"]==schema and r[reqkey]==digest(q))
   need(all(r[k] is False for k in ("actual_resolution_performed","actual_join_performed","actual_mutation_performed","identity_inferred","external_source_verified")));return r
  hr=fixed(H,h,pin,True,"pocket.lattice.l07.shared_terminal_count_profile.v1","request_sha256")
  g=h["feasibility_request"];fq=g["group_request"]
  fr=fixed(F,fq,g["f_stdout_sha256"],True,"pocket.lattice.l07.group_candidate_support.v1","input_sha256")
  need(hr["comparison"]==fr["comparison"] and hr["group_size"]==len(fr["group"]) and hr["group_order_sha256"]==digest(fr["group"]) and hr["f_stdout_sha256"]==g["f_stdout_sha256"])
  if hr["comparison"]=="withheld":need(hr["snapshots"] is None and fr["snapshots"] is None and hr["withheld_child_count"]==len(fr["withheld_reasons"]));return hr,fr,None,None
  d=fq["overlap"]["delta"];cq=d["explanation"]
  cr=fixed(C,cq,d["explanation_sha256"],False,"pocket.lattice.l07.ambiguity_explanation.v1","input_sha256")
  need(fr["explanation_sha256"]==d["explanation_sha256"] and fr["impact_sha256"]==cr["impact_sha256"])
 return hr,fr,cr,cq
def candidates(side,group,c,cq,f):
 imp=cq["impact"];snap=imp[side];children=imp["children"];bridges=snap["bridges"];parents=snap["parents"]
 childids=[key(x,imp["child_identity_keys"]) for x in children];need(None not in childids and len(set(childids))==len(childids))
 childmap={digest(k):i for i,k in enumerate(childids)};need(len(childmap)==len(childids))
 tids=[key(x,imp["terminal_identity_keys"]) for x in parents];tc=Counter(tids)
 bids=[key(x,cq["bridge_identity_keys"]) for x in bridges];bc=Counter(bids)
 crows={r["child_index"]:r for r in c["snapshots"][side]["ambiguous_children"]};sets=[]
 for uid in group:
  i=childmap[uid];row=crows[i]
  need(row["child_identity_sha256"]==uid and row["actual_bridge_status"]=="ambiguous" and row["actual_terminal_status"]=="blocked_upstream" and row["actual_bridge_index"] is None and row["actual_terminal_parent_index"] is None)
  ch=key(children[i],imp["child_keys"]);need(ch is not None)
  bix=[j for j,x in enumerate(bridges) if key(x,imp["bridge_keys"])==ch]
  need(len(bix)>1 and [p["candidate_bridge_index"] for p in row["candidate_bridge_paths"]]==bix)
  ts=set()
  for j,path in zip(bix,row["candidate_bridge_paths"]):
   need(bids[j] is not None and bc[bids[j]]==1 and path["bridge_identity_status"]=="valid" and path["bridge_identity_sha256"]==digest(bids[j]))
   lookup=key(bridges[j],imp["bridge_parent_keys"]);need(lookup is not None)
   pix=[k for k,x in enumerate(parents) if key(x,imp["parent_keys"])==lookup]
   need(pix and [p["candidate_terminal_parent_index"] for p in path["terminal_candidates"]]==pix and path["terminal_candidate_count"]==len(pix))
   for k,terminal in zip(pix,path["terminal_candidates"]):
    need(tids[k] is not None and tc[tids[k]]==1 and terminal["terminal_identity_status"]=="valid" and terminal["terminal_identity_sha256"]==digest(tids[k]))
    ts.add(tids[k])
  need(len(ts)==row["distinct_complete_terminal_identity_count"]);sets.append(ts)
 union=set().union(*sets);need(len(union)<=256)
 masks={v:sum(1<<i for i,s in enumerate(sets) if v in s) for v in union};counts=Counter(masks.values());r=f["snapshots"][side]["terminals"]
 need(r["union_count"]==len(union) and r["individual_counts"]==[len(s) for s in sets])
 expected=[dict(mask=m,count=n,first_witness=min(digest(v) for v,k in masks.items() if k==m)) for m,n in sorted(counts.items())]
 need(expected==r["occupied_masks"])
 need(r["inclusive_subsets"]==[dict(mask=m,shared_count=sum(n for k,n in counts.items() if k&m==m)) for m in range(1,1<<len(group))])
 return sets,masks
def audit(q):
 need(type(q) is dict and set(q)=={"profile_request","h_stdout_sha256","side","bindings"} and len(canon(q))<=LIMIT and q["side"] in ("before","after"))
 h=q["profile_request"];hr,f,c,cq=calls(h,q["h_stdout_sha256"])
 n=hr["group_size"];side=q["side"]
 result=dict(schema="pocket.lattice.l07.declared_binding_check.v1",request_sha256=digest(q),h_stdout_sha256=q["h_stdout_sha256"],side=side,group_size=n,actual_resolution_performed=False,actual_join_performed=False,actual_mutation_performed=False,identity_inferred=False,actual_assignment_selected=False,external_source_verified=False,scope="Validate one caller-supplied hypothetical typed binding only; no actual selection, recommendation or repair.")
 if hr["comparison"]=="withheld":
  need(q["bindings"] is None);return dict(result,classification="withheld",shared_terminal_count=None,within_shared_interval=None)
 need(hr["comparison"]=="compared" and f["snapshots"][side]["actual_terminal_status"]==hr["snapshots"][side]["actual_terminal_status"]=="blocked_upstream_for_all_group_children")
 group=f["group"];need(group==sorted(group) and len(group)==n)
 sets,masks=candidates(side,group,c,cq,f);proposed=q["bindings"];need(type(proposed) is list and len(proposed)==n)
 seen={};arity=len(cq["impact"]["terminal_identity_keys"])
 for row in proposed:
  need(type(row) is dict and set(row)=={"child_identity_sha256","terminal_identity_values"} and is_digest(row["child_identity_sha256"]) and row["child_identity_sha256"] in group and row["child_identity_sha256"] not in seen)
  vals=row["terminal_identity_values"];need(type(vals) is list and len(vals)==arity);seen[row["child_identity_sha256"]]=tuple(typed(v) for v in vals)
 need(set(seen)==set(group) and len(set(seen.values()))==n)
 chosen=[seen[x] for x in group];need(all(v in s for v,s in zip(chosen,sets)))
 shared=sum(masks[v].bit_count()>1 for v in chosen);profile=hr["snapshots"][side]
 need(profile["full_shared_count_profile"][shared]>0 and profile["full_total"]>0)
 allowed=hr["minimum_shared"]<=shared<=hr["maximum_shared"]
 need(not allowed or profile["full_allowed"]>0)
 return dict(result,classification="valid_within_shared_interval" if allowed else "valid_outside_shared_interval",shared_terminal_count=shared,within_shared_interval=allowed,actual_terminal_status="blocked_upstream_for_all_group_children")
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(LIMIT+1);need(len(raw)<=LIMIT)
  q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique,parse_int=integer,parse_float=real,parse_constant=no)
  sys.stdout.buffer.write(canon(audit(q))+b"\n");return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.TimeoutExpired):print('{"error":"INVALID_DECLARED_BINDING"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
