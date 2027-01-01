"""Receiver-side explicit expected ordinal coverage contract from detached H proofs."""
import hashlib,json,os,re,subprocess,sys,tempfile
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(('portable_lattice/l14/inert_table.py', 6389, 'fcd500019cc63038ee7e2fde271a13311c788003423bee36e03b8b823dc91c2a'), ('portable_lattice/l14/range-proof/range_proof.py', 9284, 'aa6fd0b080ced116b0ab4888ba92546d1581566d9eaf326be8e339f90697b114'), ('portable_lattice/l14/multi-range-proof/multi_range.py', 7075, '95fa929a0c64867fbe11ec35fd4ad1eeb345ffd253e1c43c950b64c4ac267181'), ('portable_lattice/l14/detached-group-admission/detached_group_admission.py', 10624, 'a87858fa4d7954bad49337706eb7d2c7f3d3c8fe337574fc6cbc79d66cbf28d4'))
H=PINS[-1][0];LIMIT=4*1048576+2048
class PinError(ValueError):pass
def need(v):
 if not v:raise ValueError("INVALID_DETACHED_COVERAGE_ADMISSION")
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d);d[k]=v
 return d
def integer(s):need(len(s)<=17 and s!="-0");v=int(s);need(abs(v)<=2**53-1);return v
def no(_):raise ValueError("INVALID_DETACHED_COVERAGE_ADMISSION")
def pins():
 held=[]
 for rel,n,h in PINS:
  p=ROOT/rel
  try:
   if p.is_symlink():raise PinError()
   with p.open("rb") as f:b=f.read(n+1)
  except OSError:raise PinError() from None
  if len(b)!=n or sha(b)!=h:raise PinError()
  held.append((rel,b))
 return held
def actual(root,d):
 need(type(d) is dict and set(d)=={"request","stdout_sha256"} and type(d["request"]) is dict and len(canon(d["request"]))<=1048576 and type(d["stdout_sha256"]) is str and re.fullmatch("[0-9a-f]{64}",d["stdout_sha256"]) is not None)
 p=subprocess.run([sys.executable,"-I","-B",str(root/H)],input=canon(d["request"]),capture_output=True,cwd=root,env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},timeout=45)
 need(p.returncode==0 and not p.stderr and len(p.stdout)<=1048576 and sha(p.stdout)==d["stdout_sha256"]);r=json.loads(p.stdout)
 need(p.stdout==canon(r)+b"\n" and r["schema"]=="pocket.lattice.l14.detached_group_admission.v1");return r
def indices(rs,n,empty=False):
 need(type(rs) is list and len(rs)<=16 and (empty or rs));out=[];last=-1
 for x in rs:
  need(type(x) is dict and set(x)=={"start","end"});a,b=x["start"],x["end"];need(type(a) is int and type(b) is int and 0<=a<b<=n and last<a)
  out.extend(range(a,b));last=b
 return out
def inspect(q,r):
 need(all(r[k] is True for k in ("partition_report_digest_matched","partition_structure_consistent","nominated_group_membership_verified","nominated_group_root_independently_recomputed")))
 need(all(r[k] is False for k in ("partition_execution_recomputed","parent_membership_reverified","entire_parent_membership_reverified","covered_union_membership_reverified","other_group_memberships_reverified","raw_token_disclosed","source_authenticity_verified","hidden_rows_recovered")))
 n=r["original_declared_row_count"];need(type(n) is int and 1<=n<=1000)
 proof=q["partition_report"]["groups"][q["expected_group_ordinal"]]["proof"];c=proof["columns"];need(type(c) is int and 1<=c<=64 and proof["row_count"]==n)
 ix=indices(q["expected_group_ranges"],n);selected=set(ix);parent=set(indices(q["expected_parent_ranges"],n));res=set(indices(q["expected_residual_ranges"],n,True))
 need(proof["ranges"]==q["expected_group_ranges"] and len(selected)==r["nominated_group_verified_count"] and selected<=parent and not selected&res)
 need(len(parent)==r["parent_declared_selected_count"] and len(res)==r["parent_residual_unverified_count"] and len(parent-res-selected)==r["parent_other_groups_unverified_count"] and n-len(parent)==r["original_hidden_row_count"] and n-len(selected)==r["original_all_other_rows_not_verified_count"])
 # Original A framing; H verifies exact canonical tokens, this reconstructs only
 # supplied selected paths and supplied sibling nodes, never hidden children.
 u=lambda x:x.to_bytes(8,"big")
 def frame(b):return u(len(b))+b
 def hh(tag,*parts):return hashlib.sha256(b"L14-RANGE-v1\0"+tag+b"\0"+b"".join(parts)).digest()
 def line(ts):return (",".join(ts)+"\n").encode("ascii")
 header=q["header_tokens"];hd=hh(b"header",u(c),frame(line(header)));need(hd.hex()==proof["header_sha256"])
 rows=q["selected_rows"];need(len(rows)==len(ix));rowmap=dict(zip(ix,rows))
 nodes={(0,j):hh(b"leaf",hd,u(n),u(j),frame(line(rowmap[j]))) for j in ix}
 for node in proof["siblings"]:
  k=(node["level"],node["index"]);need(k not in nodes);nodes[k]=bytes.fromhex(node["sha256"])
 active=selected;width=n;level=0
 while width>1:
  nxt={j//2 for j in active}
  for j in nxt:
   need((level,2*j) in nodes);l=nodes[level,2*j]
   if 2*j+1<width:
    need((level,2*j+1) in nodes);v=hh(b"pair",u(level+1),u(j),l,nodes[level,2*j+1])
   else:v=hh(b"odd",u(level+1),u(j),l)
   k=(level+1,j);need(k not in nodes or nodes[k]==v);nodes[k]=v
  active=nxt;width=(width+1)//2;level+=1
 need((level,0) in nodes and hh(b"root",hd,u(n),u(c),nodes[level,0]).hex()==q["expected_root"]==proof["root_sha256"])
 return n,c,header,rowmap,nodes
def audit(q):
 need(type(q) is dict and set(q)=={"deliveries","expected_root","expected_ranges","coverage_mode","overlap_policy"} and len(canon(q))<=LIMIT)
 deliveries=q["deliveries"];rootpin=q["expected_root"];need(type(deliveries) is list and 1<=len(deliveries)<=4 and type(rootpin) is str and re.fullmatch("[0-9a-f]{64}",rootpin) is not None)
 mode=q["coverage_mode"];policy=q["overlap_policy"];need(mode in ("exact","at_least") and policy in ("forbid","allow"))
 held=pins();seen=Counter();checked={};tokens={};node_seen=Counter();request_bytes=set();meta=None
 with tempfile.TemporaryDirectory(prefix="l14-detached-coverage-") as td:
  root=Path(td)
  for rel,b in held:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  for d in deliveries:
   r=actual(root,d);request=d["request"];need(request["expected_root"]==rootpin);request_bytes.add(canon(d))
   n,c,h,rowmap,nodes=inspect(request,r)
   if meta is None:meta=(n,c,canon(h))
   else:need(meta==(n,c,canon(h)))
   for k,v in nodes.items():
    need(k not in checked or checked[k]==v);checked[k]=v;node_seen[k]+=1
   for i,row in rowmap.items():
    b=canon(row);need(i not in tokens or tokens[i]==b);tokens[i]=b;seen[i]+=1
 expected=set(indices(q["expected_ranges"],n));verified=set(seen);common=expected&verified;missing=expected-verified;extra=verified-expected
 received=sum(seen.values());overlap=sum(1 for v in seen.values() if v>1);duplicate=received-len(verified);multiplicity=Counter(seen.values())
 need(len(common)+len(missing)==len(expected) and len(common)+len(extra)==len(verified) and verified<=set(range(n)) and duplicate==sum((k-1)*v for k,v in multiplicity.items()) and sum(multiplicity.values())==len(verified) and sum(k*v for k,v in multiplicity.items())==received)
 coverage_ok=not missing and (mode=="at_least" or not extra);overlap_ok=policy=="allow" or not duplicate
 reasons=[]
 if missing:reasons.append("missing_expected_rows")
 if mode=="exact" and extra:reasons.append("unexpected_verified_rows")
 if policy=="forbid" and duplicate:reasons.append("overlapping_deliveries")
 counts=dict(expected_rows=len(expected),verified_unique_rows=len(verified),expected_verified_rows=len(common),missing_expected_rows=len(missing),extra_rows=len(extra),original_other_rows=n-len(verified),received_row_occurrences=received,overlapping_ordinals=overlap,duplicate_row_occurrences=duplicate,repeated_delivery_count=len(deliveries)-len(request_bytes))
 return dict(schema="pocket.lattice.l14.detached_coverage_admission.v1",request_sha256=sha(canon(q)),scope="Explicit expected ordinal coverage over independently verified nominated detached groups only; no parent/union membership proof, hidden row recovery, source authenticity or actual sharing.",coverage_mode=mode,overlap_policy=policy,contract_satisfied=coverage_ok and overlap_ok,coverage_satisfied=coverage_ok,overlap_policy_satisfied=overlap_ok,mismatch_reasons=reasons,original_declared_row_count=n,actual_detached_admissions=len(deliveries),counts=counts,delivery_multiplicity_histogram=[dict(multiplicity=k,ordinal_count=v) for k,v in sorted(multiplicity.items())],caller_root_labels_match=True,header_tokens_match=True,shared_checked_node_coordinate_count=sum(v>1 for v in node_seen.values()),overlapping_selected_token_bytes_match=True if overlap else None,all_shared_checked_node_hashes_match=True,parent_memberships_reverified=False,other_group_memberships_reverified=False,covered_union_memberships_reverified=False,partition_executions_recomputed=False,generated_union_proof=False,source_authenticity_verified=False,hidden_rows_recovered=False,raw_tokens_disclosed=False,actual_sharing_performed=False)
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(LIMIT+1);need(len(raw)<=LIMIT)
  q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique,parse_int=integer,parse_float=no,parse_constant=no);out=canon(audit(q))+b"\n";need(len(out)<=262144);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.TimeoutExpired):print('{"error":"INVALID_DETACHED_COVERAGE_ADMISSION"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
