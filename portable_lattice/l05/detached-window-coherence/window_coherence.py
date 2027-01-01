"""Fixed detached metadata-window continuity; no hidden payload reconstruction."""
import base64,hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
ENTRY="portable_lattice/l05/detached-payload-membership/verify_witness.py"
PINS=(
(ENTRY,1216,"af3efdc91d8ac6ad27ace679dc43d40fe7ec00cdd311c046ff3dc401fafa62d0"),
("portable_lattice/l05/detached-payload-membership/membership_core.py",5014,"4d76e67cea47e21987af699d0f2b45a20d791015da853d812b6e9ec035fb3556"))
MAX_INPUT=16*1024*1024+4096
MAX_OUTPUT=4096
class PinError(ValueError):pass
def require(x):
 if not x:raise ValueError("INVALID_DETACHED_WINDOWS")
def exact(x,keys):require(type(x) is dict and set(x)==set(keys))
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def unique(pairs):
 d={}
 for k,v in pairs:require(k not in d);d[k]=v
 return d
def integer(s):require(s!="-0" and len(s)<=17);n=int(s);require(abs(n)<(1<<53));return n
def no(_):raise ValueError("INVALID_DETACHED_WINDOWS")
def parse(b):return json.loads(b.decode("utf-8","strict"),object_pairs_hook=unique,parse_int=integer,parse_float=no,parse_constant=no)
def pins():
 out=[]
 for rel,n,h in PINS:
  p=ROOT/rel
  try:
   if p.is_symlink():raise PinError()
   with p.open("rb") as f:b=f.read(n+1)
  except OSError:raise PinError() from None
  if len(b)!=n or sha(b)!=h:raise PinError()
  out.append((rel,b))
 return out
def verify_both(q):
 held=pins();out=[]
 with tempfile.TemporaryDirectory(prefix="l05-detached-window-") as td:
  root=Path(td)
  for rel,b in held:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  for side in ("earlier","later"):
   v=q[side+"_request"];b=canon(v);require(len(b)<=8*1024*1024)
   h=q[side+"_stdout_sha256"];require(type(h) is str and len(h)==64 and all(c in "0123456789abcdef" for c in h))
   p=subprocess.run([sys.executable,"-I","-B",str(root/ENTRY)],input=b,capture_output=True,cwd=root,env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},timeout=30)
   require(p.returncode==0 and not p.stderr and len(p.stdout)<=1024*1024 and sha(p.stdout)==h)
   r=parse(p.stdout);require(canon(r)+b"\n"==p.stdout);out.append(r)
 return out
def frame(e,n,r):
 def field(x):b=x.encode("utf-8");return len(b).to_bytes(4,"big")+b
 return sha(b"pocket.lattice.l05.payload-chain.v1\0"+field(e)+n.to_bytes(8,"big")+field(r["revision_id"])+r["payload_length"].to_bytes(8,"big")+bytes.fromhex(r["payload_sha256"])+bytes.fromhex(r["previous_entry_sha256"]))
def reconstruct(q,r):
 w=q["witness"];a=q["expected_anchor"];t=q["expected_tip"];lo,hi=a["sequence"],t["sequence"];require(r["schema"]=="pocket.lattice.l05.detached_payload_verification.v1" and r["metadata_frame_chain_verified"] is True)
 require(r["custody_stdout_receipt_recomputed"] is False and r["source_authenticity_verified"] is False and r["immutability_verified"] is False and r["missing_bytes_recovered"] is False)
 require(r["witness_sha256"]==sha(canon(w))==q["expected_witness_sha256"] and r["anchor"]==a==w["anchor"] and r["tip"]==t==w["tip"])
 rows={};prev=a["entry_sha256"];declared=0
 for n,x in enumerate(w["entries"],lo+1):
  require(n==x["sequence"] and x["previous_entry_sha256"]==prev and frame(w["entity_id"],n,x)==x["entry_sha256"])
  rows[n]=x;prev=x["entry_sha256"];declared+=x["payload_length"]
 require(prev==t["entry_sha256"] and len(rows)==hi-lo==r["coordinate_count"] and declared==r["declared_payload_bytes"])
 selected={}
 for x in q["selected_payloads"]:
  n=x["sequence"];b=base64.b64decode(x["payload_base64"],validate=True);m=rows[n];require(n not in selected and base64.b64encode(b).decode()==x["payload_base64"] and len(b)==m["payload_length"] and sha(b)==m["payload_sha256"]);selected[n]=b
 require(sorted(selected)==q["expected_selected_sequences"]==r["selected_sequences"] and len(selected)==r["selected_payload_verified_count"])
 total=sum(len(b) for b in selected.values());require(total==r["selected_verified_payload_bytes"] and declared-total==r["hidden_declared_payload_bytes"] and len(rows)-len(selected)==r["hidden_payload_unverified_count"])
 return a,t,rows,selected
def audit(q):
 exact(q,("earlier_request","earlier_stdout_sha256","later_request","later_stdout_sha256"));require(len(canon(q))<=MAX_INPUT)
 r=verify_both(q);a=q["earlier_request"];b=q["later_request"]
 require(a["witness"]["entity_id"]==b["witness"]["entity_id"])
 aa,at,ar,ap=reconstruct(a,r[0]);ba,bt,br,bp=reconstruct(b,r[1]);require(aa["sequence"]<ba["sequence"])
 overlap=set(ar)&set(br);both=set(ap)&set(bp);require(both<=overlap)
 same_metadata=sum(ar[i]==br[i] for i in overlap)
 same_commit=sum((ar[i]["payload_length"],ar[i]["payload_sha256"])==(br[i]["payload_length"],br[i]["payload_sha256"]) for i in overlap)
 eq=sum(ap[i]==bp[i] for i in both);eq_bytes=sum(len(ap[i]) for i in both if ap[i]==bp[i])
 common_counts=dict(both=len(both),earlier_only=len((set(ap)&overlap)-set(bp)),later_only=len((set(bp)&overlap)-set(ap)),neither=len(overlap-set(ap)-set(bp)))
 require(sum(common_counts.values())==len(overlap) and same_metadata<=same_commit<=len(overlap) and eq<=len(both))
 if ba["sequence"]>at["sequence"]:
  status="disjoint_gap_withheld";link=None;gap=ba["sequence"]-at["sequence"];require(not overlap)
 else:
  earlier_digest=ar[ba["sequence"]]["entry_sha256"];link=earlier_digest==ba["entry_sha256"];gap=0
  if not link:status="anchor_mismatch"
  elif not overlap:require(ba["sequence"]==at["sequence"]);status="linked_adjacent"
  elif same_metadata==len(overlap):status="linked_overlap"
  else:status="linked_anchor_metadata_divergence"
 out=dict(schema="pocket.lattice.l05.detached_window_coherence.v1",scope="Two explicitly caller-pinned detached synthetic metadata windows; common supplied payload bytes compared separately, no hidden-byte or issuer truth.",
    input_sha256=sha(canon(q)),metadata_window_status=status,later_anchor_matches_earlier_commitment=link,declared_unbridged_gap_coordinate_count=gap,earlier_declared_coordinate_count=len(ar),later_declared_coordinate_count=len(br),
    overlap_metadata_coordinate_count=len(overlap),overlap_exact_metadata_count=same_metadata,overlap_different_metadata_count=len(overlap)-same_metadata,overlap_same_payload_commitment_count=same_commit,overlap_different_payload_commitment_count=len(overlap)-same_commit,
    overlap_selected_membership_counts=common_counts,common_selected_count=len(both),common_selected_equal_bytes_count=eq,common_selected_different_bytes_count=len(both)-eq,common_selected_equal_payload_bytes=eq_bytes,
    declared_entity_labels_match=True,issuer_authenticity_verified=False,source_authenticity_verified=False,hidden_payload_bytes_verified=False,custody_stdout_receipt_recomputed=False,merged_chain_produced=False,missing_bytes_recovered=False,raw_payload_disclosed=False)
 require(len(canon(out))+1<=MAX_OUTPUT);return out
def main():
 try:
  require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
  sys.stdout.buffer.write(canon(audit(parse(raw)))+b"\n");return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.SubprocessError):
  print('{"error":"INVALID_DETACHED_WINDOWS"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
