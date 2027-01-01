"""Fixed exact physical-proof scope of supplied nested support evidence."""
import base64,collections,hashlib,json,math,os,re,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=[["portable_lattice/l15/source-bound-joint/source_bound.py",11506,"edea918877f3ff98d48fd834e9a31cf8fbd960a49bc9bf3b614141a068f9e1c6"],["portable_lattice/l15/nested_shape.py",7604,"04ce1ba4d5ec6043aa5c82aa81e2fced4d2171c93873438e58ebe828b9dd125d"],["portable_lattice/l15/parent-context/parent_context.py",14677,"d518f6da7a4e205b5fd39d5d564f6b943eebb196eed678002536d5a94a77dae4"],["portable_lattice/l15/parent-joint-support/joint_support.py",8941,"4b1397e3925cb4d41d3c8acdce7cb1a92e75b5d42d2ba228f9a853042816f05e"],["portable_lattice/l16/quarantine.py",4694,"7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0"],["portable_lattice/l16/chunk-stream/stream_quarantine.py",6403,"9ff18bcfa6cbbc21635a06cb04b23c9db17de11fc3363837a3194747ebbc7c0d"],["portable_lattice/l16/stream-resume/stream_resume.py",9453,"88e3b9738787dd3783e1f3c6ef8b241e8bf662b90a8def5d500ccca0ed2c15a0"],["portable_lattice/l16/checkpoint-consensus/checkpoint_consensus.py",11117,"1e8cada1780367cd7fd471ceaeb02090ad3e5a3484aaea2c3601ce4691ab49a7"],["portable_lattice/l16/physical-line-proof/physical_proof.py",11216,"1817d508bbb95de10e315d2b0095fd7b85f63ff15a657f85fe31098e5d1c8f84"]]
C="portable_lattice/l15/source-bound-joint/source_bound.py"
D="portable_lattice/l16/physical-line-proof/physical_proof.py"
LIMIT=6*1048576;OUT=262144;SOURCE=262144;LINES=256;MAX_SELECTED=64
class PinError(ValueError):pass
def need(x):
    if not x:raise ValueError("INVALID_PROOF_QUALIFIED_NESTED_SUPPORT")
def fields(x,ks):need(type(x) is dict and set(x)==set(ks))
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def pairs(xs):
    d={}
    for k,v in xs:need(k not in d);d[k]=v
    return d
def integer(s):need(s!="-0" and len(s)<=17);v=int(s);need(abs(v)<=2**53-1);return v
def inner_int(s):need(len(s)<=17);v=int(s);need(abs(v)<=2**53-1);return v
def inner_real(s):need(len(s)<=512);v=float(s);need(math.isfinite(v));return v
def bad(_):raise ValueError("INVALID_NUMBER")
def decode(x):return json.loads(x.decode("utf-8","strict"),object_pairs_hook=pairs,parse_int=integer,parse_float=bad,parse_constant=bad)
def inner(s):return json.loads(s,object_pairs_hook=pairs,parse_int=inner_int,parse_float=inner_real,parse_constant=bad)
def outer_int(s):
    # Accepted outer scalar envelope follows the actual L16 lexical domain,
    # not the separate selected nested portable document range.
    need(len(s.lstrip("-"))<=512);return int(s)
def accepted_envelope(s):
    v=json.loads(s,object_pairs_hook=pairs,parse_int=outer_int,parse_float=inner_real,parse_constant=bad)
    need(type(v) is dict and all(type(x) in (str,int,float,bool,type(None)) for x in v.values()));return v

def b64(s,cap):
    need(type(s) is str and len(s)<=4*((cap+2)//3))
    b=base64.b64decode(s,validate=True);need(len(b)<=cap and base64.b64encode(b).decode("ascii")==s);return b
def pinned():
    out=[]
    for rel,n,h in PINS:
        p=ROOT/rel
        try:
            if p.is_symlink() or p.parent.is_symlink():raise PinError()
            with p.open("rb") as f:b=f.read(n+1)
        except OSError:raise PinError() from None
        if len(b)!=n or sha(b)!=h:raise PinError()
        out.append((rel,b))
    return out
def actual(root,entry,q,d,cap,resultcap):
    need(entry in (C,D) and type(d) is str and re.fullmatch("[0-9a-f]{64}",d) is not None)
    raw=canon(q);need(len(raw)<=cap)
    p=subprocess.run([sys.executable,"-I","-B",str(root/entry)],input=raw,cwd=root,env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},capture_output=True,timeout=180)
    need(p.returncode==0 and not p.stderr and len(p.stdout)<=resultcap and sha(p.stdout)==d)
    r=decode(p.stdout);need(canon(r)+b"\n"==p.stdout);return r
def supplied(r):
    need(r["operation"]=="resume" and type(r["total_bytes"]) is int and 0<=r["total_bytes"]<=SOURCE)
    raw=bytearray()
    for chunk in r["prefix"]["chunks"]+r["suffix_chunks"]:
        b=b64(chunk["base64"],SOURCE-len(raw))
        need(chunk["offset"]==len(raw) and chunk["length"]==len(b) and chunk["sha256"]==sha(b));raw.extend(b)
    need(len(raw)==r["total_bytes"] and sha(raw)==r["source_sha256"])
    return bytes(raw)
def physical(raw):
    result=[];p=0
    while p<len(raw):
        end=raw.find(b"\n",p);end=len(raw) if end<0 else end+1
        result.append((p,raw[p:end]));p=end
    need(len(result)<=LINES);return result
# Independent full root reproduction, never computes hidden/unprovided bytes.
def u(n):need(type(n) is int and 0<=n<2**64);return n.to_bytes(8,"big")
def domain(tag,data):return hashlib.sha256(b"L16-PHYSICAL-LINE-v1\0"+tag+b"\0"+data).digest()
def commitment(source,total,counts,meta):
    nodes=[]
    for m in meta:
        reason=m.get("reason","").encode("utf-8","strict")
        data=u(m["line"])+u(m["offset"])+u(m["length"])+bytes.fromhex(m["sha256"])+(b"A" if m["status"]=="accepted" else b"R")+u(len(reason))+reason+bytes([int(m["terminated_by_lf"])])
        nodes.append(domain(b"line",data))
    level=0
    while len(nodes)>1:
        level+=1;temp=[]
        for i in range(0,len(nodes),2):
            coords=u(level)+u(i//2)
            temp.append(domain(b"pair",coords+nodes[i]+nodes[i+1]) if i+1<len(nodes) else domain(b"odd",coords+nodes[i]))
        nodes=temp
    return domain(b"root",bytes.fromhex(source)+u(total)+u(counts["lines"])+u(counts["accepted"])+u(counts["rejected"])+(nodes[0] if nodes else domain(b"empty",b""))).hex()
def traverse(doc,path):
    current=[doc]
    for token in path:
        next_nodes=[]
        for node in current:
            if "key" in token:
                if type(node) is dict and token["key"] in node:next_nodes.append(node[token["key"]])
            elif type(node) is list:
                if "index" in token:
                    if token["index"]<len(node):next_nodes.append(node[token["index"]])
                else:next_nodes.extend(node)
        current=next_nodes
    return [x for x in current if type(x) is dict]
def predicate(parent,c,mode):
    k=c["key"]
    if mode=="present":return k in parent
    if mode=="nonnull":return k in parent and parent[k] is not None
    if k not in parent:return not c["required"]
    v=parent[k]
    if v is None:return c["nullable"]
    kind={"integer":int,"real":float,"boolean":bool,"string":str,"array":list,"object":dict}[c["allowed_kind"]]
    if type(v) is not kind:return False
    card=c["cardinality"]
    return card is None or card["min"]<=len(v)<=card["max"]
def metrics(entries,mode):
    e=list(entries)
    return dict(accepted_documents=len(e),eligible_documents=sum(n>0 for n,_ in e),eligible_parents=sum(n for n,_ in e),qualifying_documents=sum(d[mode]>0 for _,d in e),qualifying_parents=sum(d[mode] for _,d in e))
def side(req,cr,label,pin,dr):
    r=req[label+"_resume"];raw=supplied(r);lines=physical(raw);n=len(lines);info=cr["sources"][label]
    ac=info["accepted_document_bindings"];re=info["rejected_lines"]
    acc={x["physical_line"]:x for x in ac};rej={x["physical_line"]:x for x in re}
    need(len(acc)==len(ac) and len(rej)==len(re) and not(set(acc)&set(rej)) and set(acc)|set(rej)==set(range(1,n+1)))
    counts=dict(lines=n,accepted=len(acc),rejected=len(rej))
    need(info["counts"]==counts and info["source_sha256"]==sha(raw) and info["source_bytes"]==len(raw))
    docs=[];meta=[];bound=[];entries={};allw=[];modes=("present","nonnull","conform")
    chosen=req["witness_subset"];mode=chosen["mode"]
    cs={x["key"]:x for x in cr["joint_support"]["child_contracts"]};keys=sorted(chosen["keys"])
    for i,(off,line) in enumerate(lines,1):
        d=sha(line);m=dict(line=i,offset=off,length=len(line),sha256=d,status="accepted" if i in acc else "rejected")
        if i in rej:
            need(rej[i]["physical_line_sha256"]==d);m["reason"]=rej[i]["reason"]
        else:
            envelope=accepted_envelope(line.decode("utf-8","strict"));s=envelope[req["document_field"]];need(type(s) is str)
            doc=inner(s);docs.append(doc)
            binding=dict(accepted_document_ordinal=len(docs),physical_line=i,physical_line_sha256=d,document_sha256=sha(canon(doc)))
            bound.append(binding);need(binding==acc[i])
            group=traverse(doc,req["parent_path"])
            result={m:sum(all(predicate(parent,cs[k],m) for k in keys) for parent in group) for m in modes}
            entries[i]=(len(group),result)
            if result[mode]:allw.append(dict(binding,eligible_parent_count=len(group),qualifying_parent_count=result[mode]))
        meta.append(m)
    need(bound==ac and info["accepted_documents_sha256"]==sha(canon(docs)) and info["complete_line_inventory_sha256"]==sha(canon(meta)))
    # Full physical root from C's complete independently verified exact bytes
    # and classifications. D selective proof does not itself establish this.
    full_meta=[dict(m,terminated_by_lf=lines[i][1].endswith(b"\n")) for i,m in enumerate(meta)]
    root=commitment(sha(raw),len(raw),counts,full_meta)
    proof=pin["request"]["proof"];selected=proof["selected_lines"];wire=pin["request"]["selected_raw_lines"]
    need(proof["source_sha256"]==sha(raw) and proof["counts"]==counts and proof["total_bytes"]==len(raw) and root==proof["root_sha256"]==pin["request"]["expected_root"]==dr["root_sha256"])
    need(dr["schema"]=="l16-physical-line-verification-v1" and dr["verified"] is True and all(dr[x] is False for x in ("whole_source_verified","source_authenticity_verified","raw_payload_disclosed")))
    need(dr["proof_sha256"]==sha(canon(proof)) and len(selected)==len(wire)<=MAX_SELECTED)
    ords=set();nbytes=0
    for m,w in zip(selected,wire):
        i=m["line"];need(type(i) is int and 1<=i<=n and i not in ords and m==full_meta[i-1] and w["line"]==i)
        b=b64(w["base64"],SOURCE);need(b==lines[i-1][1]);ords.add(i);nbytes+=len(b)
    pa=len(ords&set(acc));pr=len(ords&set(rej));need((dr["selected_count"],dr["selected_accepted"],dr["selected_rejected"],dr["selected_byte_count"])==(len(ords),pa,pr,nbytes))
    allmetrics=metrics(entries.values(),mode)
    need(cr["joint_support"]["denominators"][label]==dict(eligible_parents=allmetrics["eligible_parents"],documents=len(acc),documents_with_eligible_parent=allmetrics["eligible_documents"]))
    row=next(x for x in cr["joint_support"]["subsets"] if x["keys"]==keys)
    for md in modes:
        z=metrics(entries.values(),md)
        ratio=lambda n,d:dict(numerator=n,denominator=d) if d else None
        expected=dict(parents=z["qualifying_parents"],documents=z["qualifying_documents"],parent_fraction=ratio(z["qualifying_parents"],z["eligible_parents"]),document_fraction=ratio(z["qualifying_documents"],z["accepted_documents"]),eligible_document_fraction=ratio(z["qualifying_documents"],z["eligible_documents"]))
        need(row[md][label]==expected)
    need(info["selected_support"]==dict(parent_count=allmetrics["qualifying_parents"],document_count=allmetrics["qualifying_documents"],witnesses=allw[:8],omitted_document_count=max(0,len(allw)-8)))
    backing=metrics((x for i,x in entries.items() if i in ords),mode);other=metrics((x for i,x in entries.items() if i not in ords),mode)
    need(all(backing[k]+other[k]==allmetrics[k] for k in allmetrics))
    return dict(full_supplied=allmetrics,proof_backed=backing,other_supplied=other,physical_counts=dict(total_lines=n,proof_selected_lines=len(ords),other_supplied_lines=n-len(ords),proof_selected_bytes=nbytes,other_supplied_bytes=len(raw)-nbytes,proof_selected_accepted=pa,proof_selected_rejected=pr,other_supplied_accepted=len(acc)-pa,other_supplied_rejected=len(rej)-pr),full_root_matches_explicit_proof=True,selective_verifier_whole_source_verified=False)
def audit(q):
    fields(q,("nested_request","nested_stdout_sha256","before","after"))
    r=q["nested_request"]
    for label in ("before","after"):
        fields(q[label],("request","stdout_sha256"))
        need(q[label]["request"]["operation"]=="verify")
    source=pinned()
    with tempfile.TemporaryDirectory(prefix="l15-proof-qualified-") as td:
        root=Path(td)
        for rel,b in source:
            p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        cr=actual(root,C,r,q["nested_stdout_sha256"],2*1048576,4*1048576)
        dr={label:actual(root,D,q[label]["request"],q[label]["stdout_sha256"],3*1048576,1048576) for label in ("before","after")}
    need(cr["schema"]=="pocket.lattice.l15.source_bound_joint_support.v1" and cr["request_sha256"]==sha(canon(r)) and cr["document_field"]==r["document_field"] and cr["witness_subset"]==dict(keys=sorted(r["witness_subset"]["keys"]),mode=r["witness_subset"]["mode"]) and cr["identity_inferred"] is False and cr["source_completeness_verified"] is False)
    sides={label:side(r,cr,label,q[label],dr[label]) for label in ("before","after")}
    return dict(schema="pocket.lattice.l15.proof_qualified_nested_support.v1",request_sha256=sha(canon(q)),nested_stdout_sha256=q["nested_stdout_sha256"],verification_stdout_sha256={label:q[label]["stdout_sha256"] for label in ("before","after")},scope="Exact full caller supplied source and independently verified selected physical line membership on the same computed root. Other supplied documents are C-verified but not selected by these proofs. No hidden bytes or privacy guarantee.",sides=sides,source_authenticity_verified=False,source_completeness_verified=False,identity_inferred=False,raw_payload_disclosed=False,automatic_action_performed=False)
def main():
    try:
        need(len(sys.argv)==1);raw=sys.stdin.buffer.read(LIMIT+1);need(len(raw)<=LIMIT);q=decode(raw);need(len(canon(q))<=LIMIT)
        b=canon(audit(q))+b"\n";need(len(b)<=OUT);sys.stdout.buffer.write(b);return 0
    except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,RecursionError,OverflowError,UnicodeError,OSError,StopIteration,subprocess.SubprocessError):print('{"error":"INVALID_PROOF_QUALIFIED_NESTED_SUPPORT"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
