"""Exact same-accepted-document cross-parent support from two bound C receipts."""
import base64,hashlib,json,math,os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS={'portable_lattice/l15/nested_shape.py': {'bytes': 7604, 'git_blob': 'b67be5d6328c52fdd5c56bb6767262ce7e739ae4', 'sha256': '04ce1ba4d5ec6043aa5c82aa81e2fced4d2171c93873438e58ebe828b9dd125d'}, 'portable_lattice/l15/parent-context/parent_context.py': {'bytes': 14677, 'git_blob': '9cb43118d4750717fdd29bd37e42a3b1c9ed809c', 'sha256': 'd518f6da7a4e205b5fd39d5d564f6b943eebb196eed678002536d5a94a77dae4'}, 'portable_lattice/l15/parent-joint-support/joint_support.py': {'bytes': 8941, 'git_blob': '9da6f35e61db7349f3fca337af5ac05ac8ce0856', 'sha256': '4b1397e3925cb4d41d3c8acdce7cb1a92e75b5d42d2ba228f9a853042816f05e'}, 'portable_lattice/l15/source-bound-joint/source_bound.py': {'bytes': 11506, 'git_blob': '755762e3cd0f17e84c99828d12f0e2133a61bcea', 'sha256': 'edea918877f3ff98d48fd834e9a31cf8fbd960a49bc9bf3b614141a068f9e1c6'}, 'portable_lattice/l16/chunk-stream/stream_quarantine.py': {'bytes': 6403, 'git_blob': '66d6403d0ba7f8df6ca238ab052a6c3d2c13e22a', 'sha256': '9ff18bcfa6cbbc21635a06cb04b23c9db17de11fc3363837a3194747ebbc7c0d'}, 'portable_lattice/l16/quarantine.py': {'bytes': 4694, 'git_blob': 'a079c03bc89dfa470a80cede7d726d7414058ee0', 'sha256': '7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0'}, 'portable_lattice/l16/stream-resume/stream_resume.py': {'bytes': 9453, 'git_blob': 'c1322bd2fe0e837cbdca06d6e3c24a04b3601682', 'sha256': '88e3b9738787dd3783e1f3c6ef8b241e8bf662b90a8def5d500ccca0ed2c15a0'}}
MAX_WIRE=2*1024*1024
MAX_SOURCE=262144
MAX_OUT=4*1024*1024
class Refused(ValueError):pass
def bad(code="INVALID_INPUT"):raise Refused(code)
def need(ok):
    if not ok:bad("INVARIANT_FAILURE")
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(x):return sha(canon(x))
def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:bad()
        out[k]=v
    return out
def fail_number(_):bad()
def whole(s):
    if s=="-0" or len(s)>17 or abs(int(s))>2**53-1:bad()
    return int(s)
def inner_integer(s):
    if len(s)>17 or abs(int(s))>2**53-1:bad()
    return int(s)
def real(s):
    if len(s)>512 or not math.isfinite(float(s)):bad()
    return float(s)
def pins():
    buffers={}
    for path,pin in PINS.items():
        try:
            with (ROOT/path).open("rb") as f:b=f.read(pin["bytes"]+1)
        except OSError:bad("DEPENDENCY_MISMATCH")
        if len(b)!=pin["bytes"] or sha(b)!=pin["sha256"]:bad("DEPENDENCY_MISMATCH")
        buffers[path]=b
    return buffers
def c_call(root,q):
    p=subprocess.run([sys.executable,"-I","-B",str(root/"portable_lattice/l15/source-bound-joint/source_bound.py")],input=canon(q),capture_output=True,cwd=root,env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},timeout=150)
    if p.returncode!=0 or p.stderr or len(p.stdout)>MAX_OUT+1:bad("C_REFUSAL")
    out=json.loads(p.stdout)
    need(out["schema"]=="pocket.lattice.l15.source_bound_joint_support.v1" and out["request_sha256"]==digest(q))
    return out
def physical(q,info,field):
    # C has already validated both actual L16 receipts. Independently rebuild
    # exact physical bytes and every accepted and rejected binding.
    raw=bytearray()
    for p in q["prefix"]["chunks"]+q["suffix_chunks"]:
        b=base64.b64decode(p["base64"],validate=True)
        need(base64.b64encode(b).decode()==p["base64"] and len(b)==p["length"] and p["offset"]==len(raw) and sha(b)==p["sha256"] and len(raw)+len(b)<=MAX_SOURCE)
        raw.extend(b)
    raw=bytes(raw)
    need(len(raw)==q["total_bytes"]==info["source_bytes"] and sha(raw)==q["source_sha256"]==info["source_sha256"])
    chunks=raw.split(b"\n");lines=[b+b"\n" for b in chunks[:-1]]+([chunks[-1]] if chunks[-1] else [])
    binding=info["accepted_document_bindings"];rejected=info["rejected_lines"]
    bm={x["physical_line"]:x for x in binding};rm={x["physical_line"]:x for x in rejected}
    need(len(binding)==len(bm) and len(rejected)==len(rm) and set(bm).isdisjoint(rm) and set(bm)|set(rm)==set(range(1,len(lines)+1)))
    need(info["counts"]==dict(lines=len(lines),accepted=len(bm),rejected=len(rm)))
    docs=[];inventory=[];expected=[];offset=0
    for i,line in enumerate(lines,1):
        h=sha(line);item=dict(line=i,offset=offset,length=len(line),sha256=h);offset+=len(line)
        if i in rm:
            need(rm[i]["physical_line_sha256"]==h);inventory.append(dict(item,status="rejected",reason=rm[i]["reason"]));continue
        # Exact selected field from accepted physical source; strict duplicate
        # and nonfinite refusal, no parsing of other fields as nested text.
        rec=json.loads(line.decode("utf-8","strict"),object_pairs_hook=unique,parse_constant=fail_number,parse_float=real)
        need(type(rec) is dict and field in rec and type(rec[field]) is str)
        doc=json.loads(rec[field],object_pairs_hook=unique,parse_constant=fail_number,parse_int=inner_integer,parse_float=real)
        docs.append((i,doc));expected.append(dict(accepted_document_ordinal=len(docs),physical_line=i,physical_line_sha256=h,document_sha256=digest(doc)));inventory.append(dict(item,status="accepted"))
    need(expected==binding and offset==len(raw) and digest(inventory)==info["complete_line_inventory_sha256"] and digest([x[1] for x in docs])==info["accepted_documents_sha256"])
    return docs
def parents(doc,path):
    current=[doc]
    for node in path:
        nxt=[]
        for v in current:
            if "key" in node:
                if type(v) is dict and node["key"] in v:nxt.append(v[node["key"]])
            elif type(v) is list:
                if "index" in node:
                    if 0<=node["index"]<len(v):nxt.append(v[node["index"]])
                else:nxt.extend(v)
        current=nxt
    return [v for v in current if type(v) is dict]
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
def qualify(docs,info,c,receipt,side):
    keys=sorted(c["witness_subset"]["keys"]);selected_mode=c["witness_subset"]["mode"]
    contracts={a["key"]:a for a in c["child_contracts"]};eligible=set();qualifies=set();w=[];total=0
    counters={mode:[0,0] for mode in ("present","nonnull","conform")}
    for (i,doc),binding in zip(docs,info["accepted_document_bindings"]):
        buckets=parents(doc,c["parent_path"]);total+=len(buckets)
        if buckets:eligible.add(i)
        direct={m:sum(all(condition(p,contracts[k],m) for k in keys) for p in buckets) for m in counters}
        for m,n in direct.items():counters[m][0]+=n;counters[m][1]+=bool(n)
        n=direct[selected_mode]
        if n:
            qualifies.add(i);w.append(dict(binding,eligible_parent_count=len(buckets),qualifying_parent_count=n))
    report=receipt["joint_support"];selected=next(x for x in report["subsets"] if x["keys"]==keys)
    need(report["denominators"][side]==dict(eligible_parents=total,documents=len(docs),documents_with_eligible_parent=len(eligible)))
    for m,v in counters.items():need([selected[m][side]["parents"],selected[m][side]["documents"]]==v)
    need(info["selected_support"]==dict(parent_count=counters[selected_mode][0],document_count=len(qualifies),witnesses=w[:8],omitted_document_count=max(0,len(w)-8)))
    return eligible,qualifies
def counts(universe,l,r):
    l=l&universe;r=r&universe;n=len(universe);both=len(l&r);either=len(l|r)
    need(both<=min(len(l),len(r)) and either<=n)
    return dict(denominator=n,left=len(l),right=len(r),both=both,either=either,neither=n-either,left_only=len(l-r),right_only=len(r-l),both_rate=None if n==0 else dict(numerator=both,denominator=n))
def audit(req):
    if type(req) is not dict or set(req)!={"before_resume","after_resume","document_field","left_criterion","right_criterion","left_receipt_sha256","right_receipt_sha256"} or len(canon(req))>MAX_WIRE:bad()
    common={k:req[k] for k in ("before_resume","after_resume","document_field")}
    cs=[req["left_criterion"],req["right_criterion"]]
    if any(type(c) is not dict or set(c)!={"parent_path","child_contracts","witness_subset"} for c in cs):bad("CRITERION_GATE")
    if cs[0]["parent_path"]==cs[1]["parent_path"]:bad("CRITERION_GATE")
    src=pins()
    with tempfile.TemporaryDirectory(prefix="l15-cross-parent-") as tmp:
        root=Path(tmp)
        for path,b in src.items():
            dest=root/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
        receipts=[c_call(root,dict(**common,**c)) for c in cs]
    if [digest(x) for x in receipts]!=[req["left_receipt_sha256"],req["right_receipt_sha256"]]:bad("RECEIPT_BINDING")
    sides={}
    for side in ("before","after"):
        l,r=(v["sources"][side] for v in receipts)
        need({k:v for k,v in l.items() if k!="selected_support"}=={k:v for k,v in r.items() if k!="selected_support"})
        docs=physical(req[side+"_resume"],l,req["document_field"])
        le,lq=qualify(docs,l,cs[0],receipts[0],side);re,rq=qualify(docs,r,cs[1],receipts[1],side)
        all_ids={i for i,d in docs};shared=le&re
        a=counts(all_ids,lq,rq);b=counts(shared,lq,rq)
        need(a["both"]==b["both"])
        sides[side]=dict(source_sha256=l["source_sha256"],physical_lines=l["counts"]["lines"],accepted_documents=len(all_ids),rejected_lines=l["counts"]["rejected"],left_eligible_documents=len(le),right_eligible_documents=len(re),all_accepted=a,both_eligible=b)
    out=dict(schema="pocket.lattice.l15.cross_parent_document_support.v1",scope="Same accepted physical document only; distinct typed parent paths, no shared parent/index, cross-document identity, source truth, or value disclosure.",left_receipt_sha256=digest(receipts[0]),right_receipt_sha256=digest(receipts[1]),request_sha256=digest(req),sides=sides,delta={k:sides["after"]["all_accepted"][k]-sides["before"]["all_accepted"][k] for k in ("denominator","left","right","both","either","neither","left_only","right_only")},dependency_pins=PINS)
    if len(canon(out))>MAX_OUT:bad("OUTPUT_CAP")
    return out
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_WIRE+1)
        if len(raw)>MAX_WIRE:bad()
        req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique,parse_int=whole,parse_float=fail_number,parse_constant=fail_number)
        out=audit(req)
    except Refused as e:
        print(canon({"error":str(e)}).decode(),file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,StopIteration,RuntimeError,UnicodeError,RecursionError,OverflowError,subprocess.TimeoutExpired):
        print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
    sys.stdout.buffer.write(canon(out)+b"\n");return 0
if __name__=="__main__":raise SystemExit(main())
