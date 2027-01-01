"""Exact ancestor-container context support partition from one C receipt."""
import base64,hashlib,json,math,os,subprocess,sys,tempfile
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[3]
PINS={'portable_lattice/l15/nested_shape.py': {'bytes': 7604, 'git_blob': 'b67be5d6328c52fdd5c56bb6767262ce7e739ae4', 'sha256': '04ce1ba4d5ec6043aa5c82aa81e2fced4d2171c93873438e58ebe828b9dd125d'}, 'portable_lattice/l15/parent-context/parent_context.py': {'bytes': 14677, 'git_blob': '9cb43118d4750717fdd29bd37e42a3b1c9ed809c', 'sha256': 'd518f6da7a4e205b5fd39d5d564f6b943eebb196eed678002536d5a94a77dae4'}, 'portable_lattice/l15/parent-joint-support/joint_support.py': {'bytes': 8941, 'git_blob': '9da6f35e61db7349f3fca337af5ac05ac8ce0856', 'sha256': '4b1397e3925cb4d41d3c8acdce7cb1a92e75b5d42d2ba228f9a853042816f05e'}, 'portable_lattice/l15/source-bound-joint/source_bound.py': {'bytes': 11506, 'git_blob': '755762e3cd0f17e84c99828d12f0e2133a61bcea', 'sha256': 'edea918877f3ff98d48fd834e9a31cf8fbd960a49bc9bf3b614141a068f9e1c6'}, 'portable_lattice/l16/chunk-stream/stream_quarantine.py': {'bytes': 6403, 'git_blob': '66d6403d0ba7f8df6ca238ab052a6c3d2c13e22a', 'sha256': '9ff18bcfa6cbbc21635a06cb04b23c9db17de11fc3363837a3194747ebbc7c0d'}, 'portable_lattice/l16/quarantine.py': {'bytes': 4694, 'git_blob': 'a079c03bc89dfa470a80cede7d726d7414058ee0', 'sha256': '7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0'}, 'portable_lattice/l16/stream-resume/stream_resume.py': {'bytes': 9453, 'git_blob': 'c1322bd2fe0e837cbdca06d6e3c24a04b3601682', 'sha256': '88e3b9738787dd3783e1f3c6ef8b241e8bf662b90a8def5d500ccca0ed2c15a0'}}
MAX_WIRE=2*1024*1024+1024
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
    need(canon(out)+b"\n"==p.stdout)
    return out,sha(p.stdout)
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
def selected_matrix(docs,info,criterion,receipt,side,buckets):
    keys=sorted(criterion["witness_subset"]["keys"]);mode=criterion["witness_subset"]["mode"]
    contracts={a["key"]:a for a in criterion["child_contracts"]}
    counters={m:[0,0] for m in ("present","nonnull","conform")};witnesses=[];flags=[]
    eligible=total=0
    for (line,doc),binding,objects in zip(docs,info["accepted_document_bindings"],buckets):
        eligible+=bool(objects);total+=len(objects)
        by_mode={m:[all(condition(p,contracts[k],m) for k in keys) for p in objects] for m in counters}
        for m,found in by_mode.items():
            counters[m][0]+=sum(found);counters[m][1]+=any(found)
        chosen=by_mode[mode];flags.append(chosen)
        if any(chosen):witnesses.append(dict(binding,eligible_parent_count=len(objects),qualifying_parent_count=sum(chosen)))
    report=receipt["joint_support"];selected=next(x for x in report["subsets"] if x["keys"]==keys)
    need(report["denominators"][side]==dict(eligible_parents=total,documents=len(docs),documents_with_eligible_parent=eligible))
    for m,v in counters.items():need([selected[m][side]["parents"],selected[m][side]["documents"]]==v)
    need(info["selected_support"]==dict(parent_count=counters[mode][0],document_count=counters[mode][1],
        witnesses=witnesses[:8],omitted_document_count=max(0,len(witnesses)-8)))
    return flags
def expand(doc,path):
    # Concrete typed structural coordinates are retained only internally.
    out=[((),doc)]
    for node in path:
        nxt=[]
        for prefix,v in out:
            if "key" in node:
                k=node["key"]
                if type(v) is dict and k in v:nxt.append((prefix+(("key",k),),v[k]))
            elif type(v) is list:
                indices=[node["index"]] if "index" in node else range(len(v))
                for i in indices:
                    if 0<=i<len(v):nxt.append((prefix+(("index",i),),v[i]))
        out=nxt
    return out
def summarize(docs,info,c,cut,receipt,side):
    path=c["parent_path"];prefix=path[:cut];suffix=path[cut:]
    buckets=[parents(doc,path) for _,doc in docs]
    flags=selected_matrix(docs,info,c,receipt,side,buckets)
    hist=Counter();scalars=Counter();no_prefix=0;doc_container=doc_eligible=doc_any=doc_every=doc_every_eligible=0
    prefix_count=0;total_parents=total_qualifying=0
    for (_,doc),objects,hits in zip(docs,buckets,flags):
        found=expand(doc,prefix);prefix_count+=len(found);no_prefix+=not found
        full=expand(doc,path);direct=[(coord,v) for coord,v in full if type(v) is dict]
        need(len(direct)==len(objects)==len(hits) and all(v is o for (_,v),o in zip(direct,objects)))
        direct_positions={coord:i for i,(coord,_) in enumerate(direct)}
        need(len(direct_positions)==len(direct))
        seen=set();local=[]
        for coord,a in found:
            if type(a) not in (dict,list):
                # A strict nonempty suffix cannot lead through a scalar.
                need(not expand(a,suffix))
                kind={type(None):"null",bool:"boolean",int:"integer",float:"real",str:"string"}[type(a)]
                scalars[kind]+=1;continue
            descendants=[(coord+tail,v) for tail,v in expand(a,suffix) if type(v) is dict]
            n=len(descendants);k=0
            for full_coord,v in descendants:
                need(full_coord in direct_positions and full_coord not in seen)
                j=direct_positions[full_coord];need(v is objects[j]);seen.add(full_coord);k+=hits[j]
            need(0<=k<=n);hist[n,k]+=1;local.append((n,k));total_parents+=n;total_qualifying+=k
        need(seen==set(direct_positions))
        doc_container+=bool(local);doc_eligible+=any(n for n,k in local);doc_any+=any(k for n,k in local)
        doc_every+=bool(local) and all(k for n,k in local)
        eligible=[k for n,k in local if n]
        doc_every_eligible+=bool(eligible) and all(eligible)
    containers=sum(hist.values());eligible=sum(v for (n,k),v in hist.items() if n)
    none=sum(v for (n,k),v in hist.items() if n and k==0)
    any_q=sum(v for (n,k),v in hist.items() if k)
    all_q=sum(v for (n,k),v in hist.items() if n and n==k)
    need(containers+sum(scalars.values())==prefix_count and any_q+none==eligible
         and total_parents==sum(len(x) for x in buckets) and total_qualifying==sum(sum(x) for x in flags)
         and total_qualifying==info["selected_support"]["parent_count"] and doc_any==info["selected_support"]["document_count"])
    def rate(a,b):return None if b==0 else dict(numerator=a,denominator=b)
    return dict(source_sha256=info["source_sha256"],physical_lines=info["counts"]["lines"],accepted_documents=len(docs),
        rejected_lines=info["counts"]["rejected"],prefix_occurrences=prefix_count,noncontainer_prefix_occurrences=sum(scalars.values()),
        noncontainer_kind_counts={k:scalars[k] for k in ("null","boolean","integer","real","string")},
        documents_without_prefix=no_prefix,ancestor_container_count=containers,eligible_ancestor_containers=eligible,
        ancestor_containers_without_eligible_parent=containers-eligible,ancestor_none_qualifying=none,ancestor_any_qualifying=any_q,
        ancestor_all_qualifying=all_q,ancestor_partial_qualifying=any_q-all_q,
        ancestor_any_rate=rate(any_q,containers),eligible_ancestor_any_rate=rate(any_q,eligible),
        ancestor_histogram=[dict(eligible_parents=n,qualifying_parents=k,ancestor_count=v) for (n,k),v in sorted(hist.items())],
        eligible_parents=total_parents,qualifying_parents=total_qualifying,
        documents_with_ancestor_container=doc_container,documents_with_eligible_descendant=doc_eligible,
        documents_with_any_qualifying_descendant=doc_any,documents_with_every_container_qualifying=doc_every,
        documents_with_every_eligible_container_qualifying=doc_every_eligible,
        every_container_qualifying_rate=rate(doc_every,doc_container),
        every_eligible_container_qualifying_rate=rate(doc_every_eligible,doc_eligible))
def audit(q):
    if type(q) is not dict or set(q)!={"c_request","c_stdout_sha256","ancestor_prefix_length"} or len(canon(q))>MAX_WIRE:bad()
    req,pin,cut=q["c_request"],q["c_stdout_sha256"],q["ancestor_prefix_length"]
    if type(req) is not dict or len(canon(req))>2*1024*1024 or type(req.get("parent_path")) is not list:bad()
    if type(cut) is not int or not 1<=cut<len(req["parent_path"]):bad("PREFIX_GATE")
    if type(pin) is not str or len(pin)!=64 or any(v not in "0123456789abcdef" for v in pin):bad()
    src=pins()
    with tempfile.TemporaryDirectory(prefix="l15-ancestor-context-") as tmp:
        root=Path(tmp)
        for path,b in src.items():
            dest=root/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
        receipt,h=c_call(root,req)
    if h!=pin:bad("RECEIPT_BINDING")
    sides={}
    for side in ("before","after"):
        info=receipt["sources"][side];docs=physical(req[side+"_resume"],info,req["document_field"])
        sides[side]=summarize(docs,info,req,cut,receipt,side)
    result=dict(schema="pocket.lattice.l15.ancestor_context_support.v1",request_sha256=digest(q),c_stdout_sha256=h,
        ancestor_prefix_length=cut,sides=sides,cross_snapshot_identity_inferred=False,
        source_completeness_verified=False,source_authenticity_verified=False)
    if len(canon(result))+1>1024*1024:bad("OUTPUT_CAP")
    return result
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_WIRE+1)
        if len(raw)>MAX_WIRE:bad()
        q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique,parse_int=whole,parse_float=fail_number,parse_constant=fail_number)
        out=canon(audit(q))+b"\n"
    except Refused as e:
        print(canon({"error":str(e)}).decode(),file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,IndexError,StopIteration,RuntimeError,UnicodeError,RecursionError,OverflowError,subprocess.TimeoutExpired):
        print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
    sys.stdout.buffer.write(out);return 0
if __name__=="__main__":raise SystemExit(main())
