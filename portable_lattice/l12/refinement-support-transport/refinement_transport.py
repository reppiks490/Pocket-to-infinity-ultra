"""Fixed, anonymous staged refinement support transport; no inferred eligibility."""
import hashlib,json,os,re,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(('portable_lattice/l12/attrition.py', 4857, '036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427'), ('portable_lattice/l12/roster-retention-bounds/retention_bounds.py', 6774, '9301093878f1ea62cc729e48123c8d1823df8a9d6bccc7643c7f9795f9333e48'), ('portable_lattice/l12/coupled-retention/coupled_retention.py', 8367, '303f31b0b159228785216342304d3e50057290c3e4052fa27305418d26ac79df'), ('portable_lattice/l12/cross-horizon-joint/cross_horizon.py', 9990, 'b369d3f7b513fb8916eaf11b30e801788838c9473a353dccf853f839b8db98cc'), ('portable_lattice/l12/common-eligible-denominators/common_eligible.py', 9917, '3c3d2c1e8da8193a54ae66477c2f292a5cd97566e88021dd7fdb63fd7b92fed2'), ('portable_lattice/l12/three-wave-common-support/three_common.py', 9652, 'f8abb39b6480ca656d51aeee40df6bfbbb9794fc488684af6cfa00bf7637d361'), ('portable_lattice/l12/triple-common-support-gate/triple_gate.py', 9599, '35a4247593a81d1dd4b8d9e48976c112cd1654f47791f2d2b40ef063cecc2912'), ('portable_lattice/l12/explicit-evidence-refinement/evidence_refinement.py', 10626, 'd2a161b8e1c3eccc17de6646e552bea00db3b65524e897d144c6987ad2869fd5'), ('portable_lattice/l14/inert_table.py', 6389, 'fcd500019cc63038ee7e2fde271a13311c788003423bee36e03b8b823dc91c2a'))
EDGE="portable_lattice/l12/explicit-evidence-refinement/evidence_refinement.py"
TABLE="portable_lattice/l14/inert_table.py"
LIMIT=5*(524288+4096)+4096
DOMAINS=("all_admissible","original_conjunction_true")
MASKS=tuple(range(16))+(None,)
STATES=("before","retained","removed")
METRICS=("completion_count","defined_common","undefined_common","below_minimum_common","joint_passing","joint_nonsatisfying")
class PinError(ValueError):pass
def need(x):
 if not x:raise ValueError("INVALID_REFINEMENT_TRANSPORT")
def exact(x,keys):need(type(x) is dict and set(x)==set(keys))
def canon(x):return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d);d[k]=v
 return d
def integer(s):
 need(s!="-0" and len(s)<=17);n=int(s);need(abs(n)<2**53);return n
def no(_):raise ValueError("INVALID_REFINEMENT_TRANSPORT")
def parse(b):return json.loads(b.decode("utf-8","strict"),object_pairs_hook=unique,parse_int=integer,parse_float=no,parse_constant=no)
def digest(s):need(type(s) is str and re.fullmatch("[0-9a-f]{64}",s) is not None)
def pinned():
 out=[]
 for path,size,h in PINS:
  try:
   p=ROOT/path
   if p.is_symlink() or p.parent.is_symlink():raise PinError()
   with p.open("rb") as f:b=f.read(size+1)
  except OSError:raise PinError() from None
  if len(b)!=size or sha(b)!=h:raise PinError()
  out.append((path,b))
 return out
def run(root,path,q,limit):
 # Only the two literal reviewed entrypoints are reachable by the call sites.
 p=subprocess.run([sys.executable,"-I","-B",str(root/path)],input=canon(q),capture_output=True,cwd=root,env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},timeout=240)
 need(p.returncode==0 and not p.stderr and len(p.stdout)<=limit)
 r=parse(p.stdout);need(type(r) is dict and canon(r)+b"\n"==p.stdout)
 return r,sha(p.stdout)
def count(x):need(type(x) is int and 0<=x<=6561);return x
def masks(x):
 d={m:0 for m in MASKS};d[None]=count(x["undefined_common"])
 seen=set()
 for row in x["condition_mask_counts"]:
  exact(row,("mask","completion_count"));m=row["mask"];need(type(m) is int and 0<=m<=15 and m not in seen);seen.add(m);d[m]=count(row["completion_count"]);need(d[m]>0)
 total=sum(d.values());defined=total-d[None];marg=[sum(d[m] for m in range(16) if m&(1<<j)) for j in range(4)]
 expected=[total,defined,d[None],defined-marg[0],d[15],defined-d[15]]
 need([count(x[k]) for k in METRICS]==expected and x["marginal_passing"]==marg)
 label="empty_domain" if not total else "no_defined_common" if not defined else "joint_supported" if d[15] else "joint_unsupported"
 need(x["classification"]==label and x["individually_attainable_joint_impossible"] is bool(defined and not d[15] and all(marg)))
 return d
def transport(root,headers,rows):
 t={"headers":headers,"rows":rows};need(len(rows)<=136)
 r,_=run(root,TABLE,{"operation":"encode","table":t},524288)
 exact(r,("transport","manifest"))
 u,_=run(root,TABLE,{"operation":"decode",**r},524288)
 need(canon(u)==canon(t) and r["manifest"]["table_sha256"]==sha(canon(t)))
 return r
def audit(q):
 exact(q,("stages","refinement_stdout_sha256s"));need(len(canon(q))<=LIMIT)
 stages=q["stages"];ps=q["refinement_stdout_sha256s"]
 need(type(stages) is list and 3<=len(stages)<=5 and type(ps) is list and len(ps)==len(stages)-1)
 for s in stages:exact(s,("request","stdout_sha256"));digest(s["stdout_sha256"]);need(type(s["request"]) is dict)
 for h in ps:digest(h)
 held=pinned();summary=[];maskrows=[];first={d:{m:None for m in MASKS} for d in DOMAINS};last=None
 with tempfile.TemporaryDirectory(prefix="l12-refinement-transport-") as name:
  root=Path(name)
  for path,b in held:
   f=root/path;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b)
  for i,(a,b,h) in enumerate(zip(stages,stages[1:],ps)):
   r,actual=run(root,EDGE,{"before":a,"after":b},65536)
   need(actual==h and r["schema"]=="pocket.lattice.l12.explicit_evidence_refinement.v1" and r["retained_subset_verified"] is True)
   need(all(r[k] is False for k in ("actual_eligibility_inferred","assignment_selected","probability_inferred","raw_ids_disclosed","population_inference_verified")))
   classes=r["original_conjunction_counts"];exact(classes,STATES)
   for s in STATES:exact(classes[s],("true","false","undefined"))
   for k in ("true","false","undefined"):need(count(classes["before"][k])==count(classes["retained"][k])+count(classes["removed"][k]))
   if last is not None:need(canon(last["original_conjunction_counts"]["retained"])==canon(classes["before"]) and last["after_unknown_cells"]==r["before_unknown_cells"])
   need(type(r["additional_explicit_cells"]) is int and 1<=r["additional_explicit_cells"]<=8 and 0<=r["after_unknown_cells"]<r["before_unknown_cells"]<=8 and r["before_unknown_cells"]-r["after_unknown_cells"]==r["additional_explicit_cells"])
   for d in DOMAINS:
    edge=r["domains"][d];v={s:masks(edge[s]) for s in STATES}
    for s in STATES:
     need(sum(v[s].values())==(sum(classes[s].values()) if d=="all_admissible" else classes[s]["true"]))
     if d=="original_conjunction_true":
      need(all(v[s][m]<=masks(r["domains"]["all_admissible"][s])[m] for m in MASKS))
     x=edge[s]
     summary.append([i,d,s,*[x[k] for k in METRICS],classes[s]["true"],classes[s]["false"],classes[s]["undefined"],x["classification"]])
    if last is not None:
     need(canon(last["domains"][d]["retained"])==canon(edge["before"]))
    for m in MASKS:
     old,new,removed=(v[s][m] for s in STATES);need(old==new+removed)
     if old and not new and first[d][m] is None:first[d][m]=i+1
     if first[d][m] is not None:need(new==0)
     maskrows.append([i,d,m,old,new,removed,first[d][m]])
   last=r
  summary_receipt=transport(root,["edge_ordinal","domain","partition",*METRICS,"original_true","original_false","original_undefined","classification"],summary)
  mask_receipt=transport(root,["edge_ordinal","domain","condition_mask","before","retained","removed","loss_stage_observed_so_far"],maskrows)
 return {"schema":"pocket.lattice.l12.refinement_support_transport.v1","scope":"Anonymous counts of nested hypothetical completions under explicitly supplied refinement; no probability or actual eligibility.","request_sha256":sha(canon(q)),"refinement_stdout_sha256s":ps,"stage_count":len(stages),"first_joint_loss_stage":{d:first[d][15] for d in DOMAINS},"final_completion_count":last["domains"]["all_admissible"]["retained"]["completion_count"],"summary_transport":summary_receipt,"mask_transport":mask_receipt,"intermediate_support_verified":True,"roundtrip_verified":True,"actual_eligibility_inferred":False,"raw_ids_disclosed":False,"population_inference_verified":False}
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(LIMIT+1);need(len(raw)<=LIMIT);out=canon(audit(parse(raw)))+b"\n";need(len(out)<=524288);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.SubprocessError,ZeroDivisionError):print('{"error":"INVALID_REFINEMENT_TRANSPORT"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
