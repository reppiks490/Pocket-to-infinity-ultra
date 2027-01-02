"""Bind explicit encoded nested documents to actual physical JSONL custody."""
import base64,hashlib,json,math,os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
MAX_SOURCE=262144
MAX_LINES=256
MAX_WIRE=2*1024*1024
MAX_OUT=4*1024*1024
MAX_WITNESS=8
PINS=(
    ("portable_lattice/l15/nested_shape.py",7604,"04ce1ba4d5ec6043aa5c82aa81e2fced4d2171c93873438e58ebe828b9dd125d"),
    ("portable_lattice/l15/parent-context/parent_context.py",14677,"d518f6da7a4e205b5fd39d5d564f6b943eebb196eed678002536d5a94a77dae4"),
    ("portable_lattice/l15/parent-joint-support/joint_support.py",8941,"4b1397e3925cb4d41d3c8acdce7cb1a92e75b5d42d2ba228f9a853042816f05e"),
    ("portable_lattice/l16/quarantine.py",4694,"7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0"),
    ("portable_lattice/l16/chunk-stream/stream_quarantine.py",6403,"9ff18bcfa6cbbc21635a06cb04b23c9db17de11fc3363837a3194747ebbc7c0d"),
    ("portable_lattice/l16/stream-resume/stream_resume.py",9453,"88e3b9738787dd3783e1f3c6ef8b241e8bf662b90a8def5d500ccca0ed2c15a0"),
)
RESUME="portable_lattice/l16/stream-resume/stream_resume.py"
QUARANTINE="portable_lattice/l16/quarantine.py"
JOINT="portable_lattice/l15/parent-joint-support/joint_support.py"
class Refusal(ValueError):pass
class PinError(ValueError):pass
def need(b):
    if not b:raise Refusal("INVALID_SOURCE_BOUND_JOINT_SUPPORT")
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
    out={}
    for k,v in pairs:
        need(k not in out);out[k]=v
    return out
def whole(token):
    need(token!="-0" and len(token)<=17);x=int(token);need(abs(x)<=(1<<53)-1);return x
def nope(_):raise Refusal("INVALID_SOURCE_BOUND_JOINT_SUPPORT")
def inner_int(token):
    need(len(token)<=17);x=int(token);need(abs(x)<=(1<<53)-1);return x
def inner_real(token):
    need(len(token)<=512);x=float(token);need(math.isfinite(x));return x
def inner(text):
    need(type(text) is str and len(text.encode("utf-8","strict"))<=32768)
    return json.loads(text,object_pairs_hook=unique,parse_int=inner_int,parse_float=inner_real,parse_constant=nope)
def pins():
    buffers=[]
    for f,n,d in PINS:
        try:
            with (ROOT/f).open("rb") as stream:b=stream.read(n+1)
        except OSError:raise PinError("DEPENDENCY_MISMATCH") from None
        if len(b)!=n or sha(b)!=d:raise PinError("DEPENDENCY_MISMATCH")
        buffers.append((f,b))
    return buffers
def run(root,entry,raw,max_result=MAX_OUT):
    p=subprocess.run([sys.executable,"-I","-B",str(root/entry)],input=raw,capture_output=True,cwd=root,
                     env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},timeout=30)
    need(p.returncode==0 and not p.stderr and len(p.stdout)<=max_result+1)
    return json.loads(p.stdout),sha(p.stdout)
def reconstruct(q):
    need(type(q) is dict and q.get("operation")=="resume" and type(q.get("total_bytes")) is int and 0<=q["total_bytes"]<=MAX_SOURCE)
    parts=q["prefix"]["chunks"]+q["suffix_chunks"];raw=bytearray()
    for part in parts:
        b=base64.b64decode(part["base64"],validate=True)
        need(part["offset"]==len(raw) and part["length"]==len(b) and sha(b)==part["sha256"])
        need(base64.b64encode(b).decode("ascii")==part["base64"] and len(raw)+len(b)<=MAX_SOURCE)
        raw.extend(b)
    need(len(raw)==q["total_bytes"] and sha(raw)==q["source_sha256"])
    return bytes(raw)
def physical(raw):
    parts=raw.split(b"\n")
    return [p+b"\n" for p in parts[:-1]]+([parts[-1]] if parts[-1] else [])
def custody(root,q,field):
    # The actual resume producer validates all prefix/suffix bytes, checkpoint,
    # chunk ordering, exact hashes and physical line classification first.
    need(type(q) is dict and q.get("operation")=="resume" and type(q.get("total_bytes")) is int and 0<=q["total_bytes"]<=MAX_SOURCE)
    resumed,resume_sha=run(root,RESUME,canon(q));need(resumed["schema"]=="l16-stream-resume-v1")
    raw=reconstruct(q);lines=physical(raw);need(len(lines)<=MAX_LINES)
    monolithic,root_sha=run(root,QUARANTINE,raw)
    need(monolithic["input_sha256"]==sha(raw)==resumed["audit"]["source_sha256"] and resumed["audit"]["total_bytes"]==len(raw))
    accepted={x["line"]:x for x in monolithic["accepted"]};rejected={x["line"]:x for x in monolithic["rejected"]}
    need(len(accepted)==len(monolithic["accepted"]) and len(rejected)==len(monolithic["rejected"]) and not set(accepted)&set(rejected))
    need(set(accepted)|set(rejected)==set(range(1,len(lines)+1)))
    counts=dict(lines=len(lines),accepted=len(accepted),rejected=len(rejected))
    need(monolithic["counts"]==resumed["audit"]["counts"]==counts)
    docs=[];bindings=[];inventory=[];offset=0;rejects=[]
    for i,line in enumerate(lines,1):
        d=sha(line)
        item=dict(line=i,offset=offset,length=len(line),sha256=d);offset+=len(line)
        if i in rejected:
            r=rejected[i];need(r["sha256"]==d)
            inventory.append(dict(item,status="rejected",reason=r["reason"]))
            rejects.append(dict(physical_line=i,physical_line_sha256=d,reason=r["reason"]))
            continue
        a=accepted[i];need(a["sha256"]==d)
        # Independently decode the actual physical accepted input
        # and compare its complete scalar record against original L16 receipt.
        # No guessed encoding: only the explicitly requested field is parsed.
        rec=json.loads(line.decode("utf-8","strict"),object_pairs_hook=unique,parse_constant=nope)
        need(canon(rec)==canon(a["record"]) and type(rec) is dict and field in rec)
        document=inner(rec[field]);docs.append(document)
        bindings.append(dict(accepted_document_ordinal=len(docs),physical_line=i,physical_line_sha256=d,document_sha256=sha(canon(document))))
        inventory.append(dict(item,status="accepted"))
    need(offset==len(raw) and inventory==resumed["audit"]["line_receipts"] and len(docs)==counts["accepted"])
    return docs,dict(source_sha256=sha(raw),source_bytes=len(raw),counts=counts,resume_stdout_sha256=resume_sha,
                     monolithic_stdout_sha256=root_sha,checkpoint_sha256=resumed["checkpoint_sha256"],
                     complete_line_inventory_sha256=sha(canon(inventory)),accepted_document_bindings=bindings,
                     accepted_documents_sha256=sha(canon(docs)),rejected_lines=rejects)
def select(v,path,i=0):
    if i==len(path):
        if type(v) is dict:yield v
        return
    s=path[i]
    if "key" in s:
        if type(v) is dict and s["key"] in v:yield from select(v[s["key"]],path,i+1)
    elif type(v) is list:
        if "index" in s:
            j=s["index"]
            if j<len(v):yield from select(v[j],path,i+1)
        else:
            for child in v:yield from select(child,path,i+1)
def condition(p,c,m):
    k=c["key"]
    if m=="present":return k in p
    if m=="nonnull":return k in p and p[k] is not None
    if k not in p:return not c["required"]
    x=p[k]
    if x is None:return c["nullable"]
    kind={"string":str,"boolean":bool,"integer":int,"real":float,"object":dict,"array":list}[c["allowed_kind"]]
    card=c["cardinality"]
    return type(x) is kind and (card is None or card["min"]<=len(x)<=card["max"])
def independent(docs,info,path,contracts,report,side,query):
    cs={c["key"]:c for c in contracts};keys=sorted(query["keys"]);mode=query["mode"]
    need(set(keys)<=set(cs))
    selected_row=next(s for s in report["subsets"] if s["keys"]==keys)
    # Independent direct grouped enumeration, all conditions for selected
    # subset. Only an eligible parent satisfying all children contributes.
    total=0;eligible_docs=0;counts={m:[0,0] for m in ("present","nonnull","conform")};ws=[]
    for doc,b in zip(docs,info["accepted_document_bindings"]):
        group=list(select(doc,path));total+=len(group);eligible_docs+=bool(group)
        direct={m:sum(all(condition(p,cs[k],m) for k in keys) for p in group) for m in counts}
        for m,n in direct.items():counts[m][0]+=n;counts[m][1]+=bool(n)
        if direct[mode]:ws.append(dict(b,eligible_parent_count=len(group),qualifying_parent_count=direct[mode]))
    need(report["denominators"][side]==dict(eligible_parents=total,documents=len(docs),documents_with_eligible_parent=eligible_docs))
    for m,c in counts.items():need([selected_row[m][side]["parents"],selected_row[m][side]["documents"]]==c)
    return dict(parent_count=counts[mode][0],document_count=counts[mode][1],witnesses=ws[:MAX_WITNESS],omitted_document_count=max(0,len(ws)-MAX_WITNESS))
def audit(request):
    need(type(request) is dict and set(request)=={"before_resume","after_resume","document_field","parent_path","child_contracts","witness_subset"} and len(canon(request))<=MAX_WIRE)
    field=request["document_field"];need(type(field) is str and len(field.encode("utf-8","strict"))<=128)
    query=request["witness_subset"];need(type(query) is dict and set(query)=={"keys","mode"} and query["mode"] in ("present","nonnull","conform"))
    keys=query["keys"];need(type(keys) is list and 1<=len(keys)<=8 and all(type(k) is str and len(k.encode("utf-8","strict"))<=128 for k in keys) and len(set(keys))==len(keys))
    source=pins()
    with tempfile.TemporaryDirectory(prefix="l15-source-bound-") as tmp:
        root=Path(tmp)
        # All six exact source buffers staged before any producer is invoked.
        for f,b in source:
            path=root/f;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b)
        b,bi=custody(root,request["before_resume"],field)
        a,ai=custody(root,request["after_resume"],field)
        jointreq=dict(before=b,after=a,parent_path=request["parent_path"],child_contracts=request["child_contracts"])
        joint,joint_sha=run(root,JOINT,canon(jointreq))
    need(joint["schema"]=="pocket.lattice.l15.parent_joint_support.v1" and joint["canonical_request_sha256"]==sha(canon(jointreq)))
    for side,docs,info in (("before",b,bi),("after",a,ai)):
        info["selected_support"]=independent(docs,info,jointreq["parent_path"],joint["child_contracts"],joint,side,query)
    result=dict(schema="pocket.lattice.l15.source_bound_joint_support.v1",
                scope="Explicit nested JSON text field of every accepted scalar-envelope physical JSONL record. Rejected lines excluded from document denominators; not source completeness, inferred format/schema, array identity or raw values.",
                document_field=field,witness_subset=dict(keys=sorted(keys),mode=query["mode"]),
                sources=dict(before=bi,after=ai),joint_support=joint,joint_support_stdout_sha256=joint_sha,
                request_sha256=sha(canon(request)),source_completeness_verified=False,identity_inferred=False)
    need(len(canon(result))+1<=MAX_OUT)
    return result
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_WIRE+1);need(len(raw)<=MAX_WIRE)
        request=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique,parse_int=whole,parse_float=nope,parse_constant=nope)
        out=canon(audit(request))+b"\n"
    except PinError:
        print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,StopIteration,RecursionError,OverflowError,subprocess.TimeoutExpired):
        print('{"error":"INVALID_SOURCE_BOUND_JOINT_SUPPORT"}',file=sys.stderr);return 2
    sys.stdout.buffer.write(out);return 0
if __name__=="__main__":raise SystemExit(main())
