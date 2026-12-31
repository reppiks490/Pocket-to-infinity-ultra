"""Exact selective physical-line proof to complete anchored byte-chain binding."""
import base64,hashlib,json,os,re,struct,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
MAX_INPUT=12*1024*1024
MAX_OUTPUT=1024*1024
PINS=(
    ('portable_lattice/l05/payload-chain/payload_chain.py',11814,'eb98640ca3d664e1fb3c44fededbf97a95d62caba27485c4fe877beecf9de710'),
    ('portable_lattice/l05/revision_audit.py',6903,'d5816edccc7fc71006387f957174c8565157c07d0adf86ade8ae879f996711e5'),
    ('portable_lattice/l05/segment-custody/segment_custody.py',11278,'3b82031605db30555cb9ed8630fa074aa4a48fb2d6e0a7175c10e786378b76f1'),
    ('portable_lattice/l16/checkpoint-consensus/checkpoint_consensus.py',11117,'1e8cada1780367cd7fd471ceaeb02090ad3e5a3484aaea2c3601ce4691ab49a7'),
    ('portable_lattice/l16/chunk-stream/stream_quarantine.py',6403,'9ff18bcfa6cbbc21635a06cb04b23c9db17de11fc3363837a3194747ebbc7c0d'),
    ('portable_lattice/l16/physical-line-proof/physical_proof.py',11216,'1817d508bbb95de10e315d2b0095fd7b85f63ff15a657f85fe31098e5d1c8f84'),
    ('portable_lattice/l16/quarantine.py',4694,'7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0'),
    ('portable_lattice/l16/stream-resume/stream_resume.py',9453,'88e3b9738787dd3783e1f3c6ef8b241e8bf662b90a8def5d500ccca0ed2c15a0'),
)
class Refused(ValueError):pass
class PinError(ValueError):pass
def require(x):
    if not x:raise Refused("INVALID_PHYSICAL_CHAIN_BINDING")
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
    out={}
    for k,v in pairs:
        require(k not in out);out[k]=v
    return out
def integer(s):
    require(s!="-0" and len(s)<=17);n=int(s);require(abs(n)<=(1<<53)-1);return n
def nope(_):raise Refused("INVALID_PHYSICAL_CHAIN_BINDING")
def pinned():
    files=[]
    for rel,size,d in PINS:
        try:
            with (ROOT/rel).open("rb") as f:b=f.read(size+1)
        except OSError:raise PinError("DEPENDENCY_MISMATCH") from None
        if len(b)!=size or sha(b)!=d:raise PinError("DEPENDENCY_MISMATCH")
        files.append((rel,b))
    return files
def frame(b):return struct.pack(">I",len(b))+b
def original_rows(c):
    """Independent baseline exact framed digest + copy consensus, once."""
    entity=c["entity_id"].encode("utf-8");lo=c["anchor"]["sequence"];hi=c["expected_end"]
    rows={};rev={};cache={}
    for segment in c["segments"]:
        data=[]
        for r in segment["chain"]["entries"]:
            seq=r["sequence"];raw=base64.b64decode(r["payload_base64"],validate=True)
            require(base64.b64encode(raw).decode("ascii")==r["payload_base64"] and sha(raw)==r["payload_sha256"])
            digest=sha(b"pocket.lattice.l05.payload-chain.v1"+bytes([0])+frame(entity)+struct.pack(">Q",seq)
                +frame(r["revision_id"].encode("utf-8"))+struct.pack(">Q",len(raw))+hashlib.sha256(raw).digest()
                +bytes.fromhex(r["previous_entry_sha256"]))
            require(digest==r["entry_sha256"] and lo<seq<=hi)
            row_key=canon(r)
            if seq in rows:require(rows[seq][0]==row_key)
            else:rows[seq]=(row_key,r,len(raw))
            rid=r["revision_id"];require(rid not in rev or rev[rid]==seq);rev[rid]=seq
            data.append(seq)
        cache[segment["segment_id"]]=tuple(data)
    require(len(rows)==hi-lo)
    prior=c["anchor"]["entry_sha256"];pseq=lo
    for seq,(_,r,size) in sorted(rows.items()):
        require(seq==pseq+1 and r["previous_entry_sha256"]==prior)
        pseq=seq;prior=r["entry_sha256"]
    require(pseq==hi)
    for s in c["segments"]:
        anchor=s["chain"]["anchor"];pred=c["anchor"]["entry_sha256"] if anchor["sequence"]==lo else rows[anchor["sequence"]][1]["entry_sha256"]
        require(anchor["entry_sha256"]==pred)
    return rows,cache
D="portable_lattice/l16/physical-line-proof/physical_proof.py"
C="portable_lattice/l05/segment-custody/segment_custody.py"
def produce(root,entry,q,claim,limit):
    require(type(claim) is str and re.fullmatch("[0-9a-f]{64}",claim) is not None)
    p=subprocess.run([sys.executable,"-I","-B",str(root/entry)],input=canon(q),capture_output=True,
                     cwd=root,env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},timeout=30)
    require(p.returncode==0 and not p.stderr and len(p.stdout)<=limit and sha(p.stdout)==claim)
    result=json.loads(p.stdout)
    require(canon(result)+b"\n"==p.stdout)
    return result
def decoded(s):
    require(type(s) is str)
    raw=base64.b64decode(s,validate=True)
    require(base64.b64encode(raw).decode("ascii")==s)
    return raw
def u(n):return struct.pack(">Q",n)
def h(tag,*parts):
    return hashlib.sha256(b"L16-PHYSICAL-LINE-v1\0"+tag+b"\0"+b"".join(parts)).digest()
def physical_rows(q,r):
    p=q["proof"];m=p["selected_lines"];w=q["selected_raw_lines"];n=p["counts"]["lines"]
    require(len(m)==len(w) and 1<=len(m)<=64 and r["selected_count"]==len(m))
    rows={};nodes={};total=acc=rej=0
    for meta,wire in zip(m,w):
        i=meta["line"];raw=decoded(wire["base64"])
        require(i==wire["line"] and i not in rows and 1<=i<=n and len(raw)==meta["length"]
                and sha(raw)==meta["sha256"] and b"\n" not in raw[:-1]
                and raw.endswith(b"\n")==meta["terminated_by_lf"])
        accepted=meta["status"]=="accepted";acc+=accepted;rej+=not accepted;total+=len(raw)
        reason=meta.get("reason","").encode("utf-8")
        nodes[0,i-1]=h(b"line",u(i),u(meta["offset"]),u(len(raw)),hashlib.sha256(raw).digest(),
                      b"A" if accepted else b"R",u(len(reason))+reason,bytes([meta["terminated_by_lf"]]))
        rows[i]=(meta,raw)
    # Independent recursive subtree reconstruction: consume the exact supplied
    # sibling frontier only for a subtree having no selected descendant.
    frontier={(s["level"],s["index"]):bytes.fromhex(s["sha256"]) for s in p["siblings"]}
    used=set();widths=[n]
    while widths[-1]>1:widths.append((widths[-1]+1)//2)
    def subtree(l,i):
        if (l,i) in frontier:
            used.add((l,i));return frontier[l,i]
        if l==0:return nodes[l,i]
        a=subtree(l-1,2*i)
        if 2*i+1>=widths[l-1]:return h(b"odd",u(l),u(i),a)
        return h(b"pair",u(l),u(i),a,subtree(l-1,2*i+1))
    tree=subtree(len(widths)-1,0)
    root=h(b"root",bytes.fromhex(p["source_sha256"]),u(p["total_bytes"]),u(n),u(p["counts"]["accepted"]),u(p["counts"]["rejected"]),tree).hex()
    require(used==set(frontier) and root==q["expected_root"]==p["root_sha256"]==r["root_sha256"])
    require(r==dict(schema="l16-physical-line-verification-v1",verified=True,root_sha256=root,
                    proof_sha256=sha(canon(p)),selected_count=len(rows),selected_accepted=acc,selected_rejected=rej,
                    selected_byte_count=total,whole_source_verified=False,source_authenticity_verified=False,raw_payload_disclosed=False))
    return rows
def audit(q):
    require(type(q) is dict and set(q)=={"physical_request","physical_stdout_sha256","custody_request",
        "custody_stdout_sha256","expected_chain_anchor","mapping"} and len(canon(q))<=MAX_INPUT)
    physical=q["physical_request"];c=q["custody_request"];mapping=q["mapping"]
    require(type(physical) is dict and physical.get("operation")=="verify" and type(c) is dict)
    anchor=q["expected_chain_anchor"]
    require(type(anchor) is dict and set(anchor)=={"sequence","entry_sha256"} and type(anchor["sequence"]) is int
            and type(anchor["entry_sha256"]) is str and re.fullmatch("[0-9a-f]{64}",anchor["entry_sha256"]) is not None
            and canon(anchor)==canon(c.get("anchor")))
    require(type(mapping) is list and 1<=len(mapping)<=64)
    for pair in mapping:
        require(type(pair) is dict and set(pair)=={"line","sequence"} and type(pair["line"]) is int and type(pair["sequence"]) is int)
    require(len({x["line"] for x in mapping})==len(mapping)==len({x["sequence"] for x in mapping}))
    source=pinned()
    with tempfile.TemporaryDirectory(prefix="l05-physical-binding-") as tmp:
        root=Path(tmp)
        for f,b in source:
            path=root/f;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b)
        d=produce(root,D,physical,q["physical_stdout_sha256"],MAX_OUTPUT)
        cr=produce(root,C,c,q["custody_stdout_sha256"],4*MAX_OUTPUT)
    require(cr["schema"]=="pocket-lattice-l05-v3-c/1" and cr["complete_relative_to_expected_anchor"] is True
            and cr["all_segments_complete"] is True and cr["anchor"]==anchor and cr["expected_end"]==c["expected_end"]
            and cr["source_authenticity_verified"] is False and cr["source_completeness_verified"] is False)
    require(all(not cr[x] for x in ("contested_coordinates","overlap_conflicts","revision_id_conflicts",
          "adjacent_link_mismatches","segment_anchor_mismatches","unresolved_segment_anchors","qualified_missing_ranges")))
    physical_by_line=physical_rows(physical,d)
    rows,_=original_rows(c);require(cr["counts"]["globally_anchored_coordinates"]==len(rows)
        and cr["anchored_prefix"]["count"]==len(rows) and cr["counts"]["qualified_unique_coordinates"]==len(rows))
    require(set(physical_by_line)=={x["line"] for x in mapping})
    bindings=[]
    for pair in sorted(mapping,key=lambda x:x["line"]):
        i,s=pair["line"],pair["sequence"];meta,raw=physical_by_line[i]
        require(s in rows)
        row=rows[s][1];require(decoded(row["payload_base64"])==raw and row["payload_sha256"]==meta["sha256"])
        bindings.append(dict(line=i,sequence=s,offset=meta["offset"],length=len(raw),sha256=sha(raw),
           entry_sha256=row["entry_sha256"],status=meta["status"],terminated_by_lf=meta["terminated_by_lf"]))
    result=dict(schema="pocket.lattice.l05.physical_chain_binding.v1",request_sha256=sha(canon(q)),
      physical_stdout_sha256=q["physical_stdout_sha256"],custody_stdout_sha256=q["custody_stdout_sha256"],
      physical_root_sha256=d["root_sha256"],chain_anchor=anchor,chain_end=c["expected_end"],
      selected_count=len(bindings),selected_accepted=d["selected_accepted"],selected_rejected=d["selected_rejected"],
      selected_byte_count=d["selected_byte_count"],anchored_coordinate_count=len(rows),bindings=bindings,
      mapping_caller_asserted=True,whole_source_verified=False,source_authenticity_verified=False,
      unselected_source_recovered=False,raw_payload_disclosed=False)
    require(len(canon(result))+1<=MAX_OUTPUT)
    return result
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique,parse_int=integer,parse_float=nope,parse_constant=nope)
        out=canon(audit(q))+b"\n"
    except PinError:
        print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,struct.error,subprocess.TimeoutExpired):
        print('{"error":"INVALID_PHYSICAL_CHAIN_BINDING"}',file=sys.stderr);return 2
    sys.stdout.buffer.write(out);return 0
if __name__=="__main__":raise SystemExit(main())
