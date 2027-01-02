"""Fixed synthetic seam-adjacent selected revision-payload binding."""
import base64,hashlib,json,sys,subprocess
from pathlib import Path
from types import ModuleType
ROOT=Path(__file__).resolve().parents[3]
PINS=(
("portable_lattice/l16/partition-seam-audit/partition_seam.py",9624,"35e39a1fc3d0d73d214aaf78e352de6003844ba5d6bb529c0e47555d7b6e6962"),
("portable_lattice/l05/detached-physical-binding/detached_binding.py",6655,"589bcbb732e92a7ea0729e4c78ccf1e3b9bb6b85d56d63c7e5deea09f734cbf8"),
("portable_lattice/l16/cross-root-byte-concordance/cross_root_concordance.py",10467,"5be1ae23823365696301a9e1067f2de6ef8f5671abee629421ce987ccfc44c92"),
("portable_lattice/l16/byte-range-cover/byte_range_cover.py",11509,"5f0790d37daf89369a9bd1aefe2c0532711ba4a4cdac26d6983e9115e3c3d8b7"),
("portable_lattice/l16/physical-line-proof/physical_proof.py",11216,"1817d508bbb95de10e315d2b0095fd7b85f63ff15a657f85fe31098e5d1c8f84"),
("portable_lattice/l16/checkpoint-consensus/checkpoint_consensus.py",11117,"1e8cada1780367cd7fd471ceaeb02090ad3e5a3484aaea2c3601ce4691ab49a7"),
("portable_lattice/l16/stream-resume/stream_resume.py",9453,"88e3b9738787dd3783e1f3c6ef8b241e8bf662b90a8def5d500ccca0ed2c15a0"),
("portable_lattice/l16/chunk-stream/stream_quarantine.py",6403,"9ff18bcfa6cbbc21635a06cb04b23c9db17de11fc3363837a3194747ebbc7c0d"),
("portable_lattice/l16/quarantine.py",4694,"7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0"),
("portable_lattice/l05/detached-payload-membership/membership_core.py",5014,"4d76e67cea47e21987af699d0f2b45a20d791015da853d812b6e9ec035fb3556"),
("portable_lattice/l05/detached-payload-membership/verify_witness.py",1216,"af3efdc91d8ac6ad27ace679dc43d40fe7ec00cdd311c046ff3dc401fafa62d0"))
MAX_INPUT=32*1024*1024+8192
MAX_OUTPUT=4096
def require(x):
 if not x:raise ValueError("INVALID_SEAM_BINDING")
def exact(x,keys):require(type(x) is dict and set(x)==set(keys))
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def digest(v):return sha(canon(v))
def pins():
 out=[]
 for rel,n,h in PINS:
  p=ROOT/rel;require(not p.is_symlink())
  with p.open("rb") as f:b=f.read(n+1)
  require(len(b)==n and sha(b)==h);out.append((p,b))
 return out
try:
 held=pins();mods=[]
 for j,(p,b) in enumerate(held[:2]):
  m=ModuleType("_reviewed_l16_i_"+str(j));m.__file__=str(p);exec(compile(b,str(p),"exec",dont_inherit=True),m.__dict__);mods.append(m)
 H,I=mods;del held
except (ValueError,ImportError,OSError,SyntaxError):
 if __name__=="__main__":print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
 raise
def header(p):
 proof=p["proof"];return (proof["source_sha256"],proof["total_bytes"],proof["counts"])
def selected(p):
 m=p["proof"]["selected_lines"];wire=p["selected_raw_lines"];require(len(m)==len(wire)<=64)
 out={}
 for x,y in zip(m,wire):
  require(type(x["line"]) is int and x["line"]==y["line"] and x["line"] not in out)
  raw=base64.b64decode(y["base64"],validate=True);require(base64.b64encode(raw).decode()==y["base64"] and len(raw)==x["length"] and sha(raw)==x["sha256"])
  out[x["line"]]=(x,raw)
 return out
def audit(q):
 pins();exact(q,("seam_request","seam_receipt_sha256","binding_request","binding_stdout_sha256","expected_root","nominations"));require(len(canon(q))<=MAX_INPUT)
 hq=q["seam_request"];iq=q["binding_request"];root=q["expected_root"]
 require(type(root) is str and len(root)==64 and all(c in "0123456789abcdef" for c in root))
 require(hq["expected_root"]==iq["expected_root"]==iq["physical_request"]["expected_root"]==root)
 h=H.audit(hq);require(digest(h)==q["seam_receipt_sha256"] and h["root_sha256"]==root)
 i=I.verify(iq);require(sha(canon(i)+b"\n")==q["binding_stdout_sha256"] and i["exact_selected_bytes_equal"] is True)
 require(h["whole_source_verified"] is False and h["missing_bytes_recovered"] is False and i["whole_physical_source_verified"] is False and i["hidden_payload_bytes_verified"] is False)
 ip=iq["physical_request"];bound=selected(ip);ih=header(ip)
 mapping={x["line"]:x["sequence"] for x in iq["mapping"]}
 chain={x["sequence"]:base64.b64decode(x["payload_base64"],validate=True) for x in iq["chain_request"]["selected_payloads"]}
 require(set(mapping)==set(bound) and len(set(mapping.values()))==len(bound)==i["bound_count"] and set(mapping.values())==set(chain))
 require(all(raw==chain[mapping[n]] for n,(m,raw) in bound.items()) and sum(len(raw) for _,raw in bound.values())==i["bound_bytes"])
 merged=dict(bound);parts=[]
 for part in hq["partitions"]:
  r=part["range"];a,b=r["start_offset"],r["end_offset_exclusive"];d=part["disclosure"];ls={}
  if d is not None:
   p=d["cover_request"]["physical_request"];require(p["expected_root"]==root and header(p)==ih)
   ls=selected(p)
   for n,m in ls.items():
    if n in merged:require(merged[n]==m)
    else:merged[n]=m
  parts.append((a,b,ls))
 # Same-root cross-disclosure geometry must not silently overlap
 # differing committed ordinals, even if separately proof-valid.
 H.check_global({n:(m["offset"],m["offset"]+m["length"],m,raw) for n,(m,raw) in merged.items()},ih)
 def side(part,k):
  a,b,ls=part;require(a<=k<b);hits=[(n,m,raw) for n,(m,raw) in ls.items() if m["offset"]<=k<m["offset"]+m["length"]];require(len(hits)<=1)
  if not hits:return None
  n,m,raw=hits[0];return n,m,raw,raw[k-m["offset"]]
 # Independent full H seam status check, strictly own partition ranges.
 seam_data=[]
 for j,(left,right) in enumerate(zip(parts,parts[1:]),1):
  k=left[1];require(k==right[0]);l=side(left,k-1);r=side(right,k)
  status="withheld_both" if l is None and r is None else "withheld_left" if l is None else "withheld_right" if r is None else "interior_crlf" if l[0]==r[0] and l[3]==13 and r[3]==10 else "interior_line" if l[0]==r[0] else "physical_line_boundary"
  require(h["seams"][j-1]==dict(seam_ordinal=j,offset=k,left_present=l is not None,right_present=r is not None,status=status))
  seam_data.append((l,r,status))
 require(len(seam_data)==len(h["seams"])<=3)
 ns=q["nominations"];require(type(ns) is list and 1<=len(ns)<=len(seam_data))
 seen=set();sides=dict(bound=0,not_bound=0,withheld=0);whole=dict(both_bound=0,left_only_bound=0,right_only_bound=0,neither_bound=0,withheld=0);geometry={k:0 for k in h["seam_counts"]}
 for x in ns:
  exact(x,("seam_ordinal","left_line","right_line"));j=x["seam_ordinal"];require(type(j) is int and 1<=j<=len(seam_data) and j not in seen);seen.add(j)
  l,r,status=seam_data[j-1];geometry[status]+=1
  flags=[]
  for raw,k in ((l,"left_line"),(r,"right_line")):
   n=x[k]
   if raw is None:require(n is None);flag="withheld"
   else:
    require(type(n) is int and n==raw[0])
    # Matching bytes alone cannot establish identity: require exact
    # committed ordinal, metadata, byte equality and explicit mapping.
    if n in bound:require(bound[n]==(raw[1],raw[2]) and chain[mapping[n]]==raw[2]);flag="bound"
    else:flag="not_bound"
   sides[flag]+=1;flags.append(flag)
  l,r=flags
  whole["withheld" if "withheld" in flags else "both_bound" if l==r=="bound" else "left_only_bound" if l=="bound" else "right_only_bound" if r=="bound" else "neither_bound"]+=1
 require(sum(sides.values())==2*len(ns) and sum(whole.values())==len(ns)==sum(geometry.values()))
 out=dict(schema="pocket.lattice.l16.seam_revision_binding.v1",scope="Explicit caller nominated H own-scope adjacent synthetic evidence and actual I selected-byte binding only; no inferred identity or hidden data.",
  input_sha256=digest(q),seam_receipt_sha256=q["seam_receipt_sha256"],binding_stdout_sha256=q["binding_stdout_sha256"],nominated_seam_count=len(ns),seam_geometry_counts=geometry,side_counts=sides,seam_binding_counts=whole,
  whole_source_verified=False,mapping_authenticity_verified=False,source_authenticity_verified=False,hidden_payload_bytes_verified=False,missing_bytes_recovered=False,raw_payload_disclosed=False)
 require(len(canon(out))+1<=MAX_OUTPUT);return out
def main():
 try:
  require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
  q=I.parse(raw);sys.stdout.buffer.write(canon(audit(q))+b"\n");return 0
 except (ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError,RecursionError,OSError,subprocess.SubprocessError):
  print('{"error":"INVALID_SEAM_BINDING"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
