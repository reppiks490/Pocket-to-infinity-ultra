"""Fixed explicit collection length vs eligible object-item cardinality."""
import base64,collections,hashlib,json,math,os,re,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=[["portable_lattice/l15/source-bound-joint/source_bound.py",11506,"edea918877f3ff98d48fd834e9a31cf8fbd960a49bc9bf3b614141a068f9e1c6"],["portable_lattice/l15/nested_shape.py",7604,"04ce1ba4d5ec6043aa5c82aa81e2fced4d2171c93873438e58ebe828b9dd125d"],["portable_lattice/l15/parent-context/parent_context.py",14677,"d518f6da7a4e205b5fd39d5d564f6b943eebb196eed678002536d5a94a77dae4"],["portable_lattice/l15/parent-joint-support/joint_support.py",8941,"4b1397e3925cb4d41d3c8acdce7cb1a92e75b5d42d2ba228f9a853042816f05e"],["portable_lattice/l16/quarantine.py",4694,"7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0"],["portable_lattice/l16/chunk-stream/stream_quarantine.py",6403,"9ff18bcfa6cbbc21635a06cb04b23c9db17de11fc3363837a3194747ebbc7c0d"],["portable_lattice/l16/stream-resume/stream_resume.py",9453,"88e3b9738787dd3783e1f3c6ef8b241e8bf662b90a8def5d500ccca0ed2c15a0"]]
C="portable_lattice/l15/source-bound-joint/source_bound.py";A="portable_lattice/l15/parent-context/parent_context.py"
LIMIT=2*1048576+4096;OUTPUT=262144;SOURCE=262144;LINES=256
CLASSES=("below_min","within","above_max")
KINDS=("object","array","null","boolean","integer","real","string")
FAILURES=("missing_key","index_out_of_range","empty_wildcard","null_intermediate","wrong_kind_intermediate")
class PinError(ValueError):pass
def need(v):
    if not v:raise ValueError("INVALID_COLLECTION_CARDINALITY")
def exact(v,ks):need(type(v) is dict and set(v)==set(ks))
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
def decode(b):return json.loads(b.decode("utf-8","strict"),object_pairs_hook=pairs,parse_int=integer,parse_float=bad,parse_constant=bad)
def inner(s):return json.loads(s,object_pairs_hook=pairs,parse_int=inner_int,parse_float=inner_real,parse_constant=bad)
def outer_int(s):
    # Actual C already verifies entire accepted scalar envelope through
    # the original L16 quarantine. Its integer lexical cap is 512 digits
    # excluding a minus sign, not the selected nested document int range.
    need(len(s.lstrip("-"))<=512);return int(s)
def accepted_envelope(s):
    v=json.loads(s,object_pairs_hook=pairs,parse_int=outer_int,parse_float=inner_real,parse_constant=bad)
    need(type(v) is dict and all(type(x) in (str,int,float,bool,type(None)) for x in v.values()));return v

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
def actual(root,entry,q,d,cap):
    need(entry in (C,A) and type(d) is str and re.fullmatch("[0-9a-f]{64}",d) is not None)
    b=canon(q);need(len(b)<=cap)
    p=subprocess.run([sys.executable,"-I","-B",str(root/entry)],input=b,cwd=root,env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},capture_output=True,timeout=180)
    need(p.returncode==0 and not p.stderr and len(p.stdout)<=4*1048576 and sha(p.stdout)==d)
    r=decode(p.stdout);need(canon(r)+b"\n"==p.stdout);return r
def reconstruct(res,info,field):
    need(res["operation"]=="resume" and type(res["total_bytes"]) is int and 0<=res["total_bytes"]<=SOURCE)
    raw=bytearray()
    for x in res["prefix"]["chunks"]+res["suffix_chunks"]:
        cap=SOURCE-len(raw);s=x["base64"];need(type(s) is str and len(s)<=4*((cap+2)//3))
        b=base64.b64decode(s,validate=True);need(len(b)<=cap and base64.b64encode(b).decode("ascii")==s and x["offset"]==len(raw) and x["length"]==len(b) and x["sha256"]==sha(b));raw.extend(b)
    raw=bytes(raw);need(len(raw)==res["total_bytes"]==info["source_bytes"] and sha(raw)==res["source_sha256"]==info["source_sha256"])
    acc={x["physical_line"]:x for x in info["accepted_document_bindings"]};rej={x["physical_line"]:x for x in info["rejected_lines"]}
    need(len(acc)==len(info["accepted_document_bindings"]) and len(rej)==len(info["rejected_lines"]) and not set(acc)&set(rej))
    i=0;off=0;inventory=[];docs=[];bind=[]
    while off<len(raw):
        end=raw.find(b"\n",off);end=len(raw) if end<0 else end+1
        line=raw[off:end];i+=1;need(i<=LINES)
        h=sha(line);m=dict(line=i,offset=off,length=len(line),sha256=h)
        if i in rej:
            need(rej[i]["physical_line_sha256"]==h);m.update(status="rejected",reason=rej[i]["reason"])
        else:
            need(i in acc and acc[i]["physical_line_sha256"]==h)
            rec=accepted_envelope(line.decode("utf-8","strict"));s=rec[field];need(type(s) is str)
            d=inner(s);docs.append(d);v=dict(accepted_document_ordinal=len(docs),physical_line=i,physical_line_sha256=h,document_sha256=sha(canon(d)));need(v==acc[i]);bind.append(v);m["status"]="accepted"
        inventory.append(m);off=end
    need(set(acc)|set(rej)==set(range(1,i+1)) and bind==info["accepted_document_bindings"] and info["counts"]==dict(lines=i,accepted=len(acc),rejected=len(rej)))
    need(info["accepted_documents_sha256"]==sha(canon(docs)) and info["complete_line_inventory_sha256"]==sha(canon(inventory)))
    return docs,bind
def kind(v):
    return "null" if v is None else {dict:"object",list:"array",bool:"boolean",int:"integer",float:"real",str:"string"}[type(v)]
def terminal(doc,path,fail,states):
    # Iterative independent expansion with one branch attempt per visited node.
    pending=[(doc,0)];out=[]
    while pending:
        v,pos=pending.pop();states[0]+=1;need(states[0]<=8192)
        if pos==len(path):out.append(v);continue
        x=path[pos]
        if v is None:fail["null_intermediate"]+=1
        elif "key" in x:
            if type(v) is not dict:fail["wrong_kind_intermediate"]+=1
            elif x["key"] not in v:fail["missing_key"]+=1
            else:pending.append((v[x["key"]],pos+1))
        elif type(v) is not list:fail["wrong_kind_intermediate"]+=1
        elif "index" in x:
            if x["index"]>=len(v):fail["index_out_of_range"]+=1
            else:pending.append((v[x["index"]],pos+1))
        elif not v:fail["empty_wildcard"]+=1
        else:pending.extend((child,pos+1) for child in reversed(v))
    return out
def range_class(n,c):return "below_min" if n<c["min"] else "above_max" if n>c["max"] else "within"
def contract(c):exact(c,("min","max"));need(type(c["min"]) is int and type(c["max"]) is int and 0<=c["min"]<=c["max"]<=1000)
def predicate(r,c,mode):
    key=c["key"]
    if mode=="present":return key in r
    if mode=="nonnull":return key in r and r[key] is not None
    if key not in r:return not c["required"]
    x=r[key]
    if x is None:return c["nullable"]
    if kind(x)!=c["allowed_kind"]:return False
    card=c["cardinality"];return card is None or card["min"]<=len(x)<=card["max"]
def fraction(n,d):return dict(numerator=n,denominator=d) if d else None
def side(q,cr,ar,label,docs,bindings):
    path=q["collection_path"];rr=q["raw_cardinality"];oc=q["object_cardinality"]
    cs={x["key"]:x for x in cr["joint_support"]["child_contracts"]};chosen=q["nested_request"]["witness_subset"];keys=sorted(chosen["keys"]);mode=chosen["mode"]
    modes=("present","nonnull","conform");pcounts=collections.Counter();fail=collections.Counter();tt=collections.Counter();it=collections.Counter();joint=collections.Counter();docm=collections.Counter();qparents=collections.Counter();qdocs=collections.Counter();w=[];states=[0]
    for doc,b in zip(docs,bindings):
        terminals=terminal(doc,path,fail,states);tt.update(kind(x) for x in terminals);arr=[x for x in terminals if type(x) is list]
        pcounts["terminal_occurrences"]+=len(terminals);need(pcounts["terminal_occurrences"]<=2048)
        docm["documents_with_terminal"]+=bool(terminals);docm["documents_with_array"]+=bool(arr)
        docm["documents_without_terminal"]+=not terminals;docm["documents_without_array"]+=not arr
        docm["documents_with_null_terminal"]+=any(x is None for x in terminals)
        docm["documents_with_wrong_kind_terminal"]+=any(x is not None and type(x) is not list for x in terminals)
        doc_qual=collections.Counter();doc_eligible=0;dc=[]
        for a in arr:
            kinds=collections.Counter(kind(x) for x in a);it.update(kinds)
            objs=[x for x in a if type(x) is dict];n=len(objs);doc_eligible+=n
            pcounts["arrays"]+=1;pcounts["empty_arrays"]+=not a;pcounts["arrays_without_object_items"]+=not n;pcounts["arrays_with_nonobject_items"]+=len(a)!=n
            r,o=range_class(len(a),rr),range_class(n,oc);joint[r,o]+=1;dc.append((r,o))
            for m in modes:
                k=sum(all(predicate(x,cs[z],m) for z in keys) for x in objs);doc_qual[m]+=k
        docm["documents_with_raw_violation"]+=any(r!="within" for r,o in dc)
        docm["documents_with_object_violation"]+=any(o!="within" for r,o in dc)
        docm["documents_with_any_both_within"]+=any(r==o=="within" for r,o in dc)
        docm["documents_with_every_array_both_within"]+=bool(dc) and all(r==o=="within" for r,o in dc)
        docm["documents_with_eligible_object_item"]+=doc_eligible>0;docm["documents_with_qualifying_object_item"]+=doc_qual[mode]>0
        for m in modes:qparents[m]+=doc_qual[m];qdocs[m]+=bool(doc_qual[m])
        if doc_qual[mode]:w.append(dict(b,eligible_parent_count=doc_eligible,qualifying_parent_count=doc_qual[mode]))
    total=pcounts["arrays"];obj=it["object"];raw=sum(it.values());n=len(docs)
    rm={k:sum(joint[k,z] for z in CLASSES) for k in CLASSES};om={k:sum(joint[z,k] for z in CLASSES) for k in CLASSES}
    matrix={x:{y:joint[x,y] for y in CLASSES} for x in CLASSES}
    need(total==sum(rm.values())==sum(om.values())==sum(joint.values()) and tt["array"]==total)
    exp=dict(documents=n,documents_with_terminal=docm["documents_with_terminal"],documents_without_terminal=docm["documents_without_terminal"],documents_with_eligible_parent=docm["documents_with_array"],documents_without_eligible_parent=docm["documents_without_array"],documents_with_parent_violation=docm["documents_with_raw_violation"],terminal_occurrences=sum(tt.values()),eligible_parent_occurrences=total,null_parent_occurrences=tt["null"],wrong_kind_parent_occurrences=sum(tt.values())-total-tt["null"],parents_with_violation=total-rm["within"],parents_without_violation=rm["within"])
    need(ar[label]["counts"]==exp and ar[label]["path_failures"]=={k:fail[k] for k in FAILURES} and ar[label]["terminal_types"]==dict(sorted(tt.items())) and ar[label]["expansion_states"]==states[0] and ar[label]["parent_cardinality"]==dict(checked=total,**rm))
    need(all(x is True for x in ar[label]["conservation"].values()))
    need(cr["joint_support"]["denominators"][label]==dict(eligible_parents=obj,documents=n,documents_with_eligible_parent=docm["documents_with_eligible_object_item"]))
    j=next(x for x in cr["joint_support"]["subsets"] if x["keys"]==keys)
    for m in modes:
        k=qparents[m];d=qdocs[m];need(j[m][label]==dict(parents=k,documents=d,parent_fraction=fraction(k,obj),document_fraction=fraction(d,n),eligible_document_fraction=fraction(d,docm["documents_with_eligible_object_item"])))
    need(cr["sources"][label]["selected_support"]==dict(parent_count=qparents[mode],document_count=qdocs[mode],witnesses=w[:8],omitted_document_count=max(0,len(w)-8)))
    names=("documents_with_terminal","documents_without_terminal","documents_with_array","documents_without_array","documents_with_null_terminal","documents_with_wrong_kind_terminal","documents_with_raw_violation","documents_with_object_violation","documents_with_any_both_within","documents_with_every_array_both_within","documents_with_eligible_object_item","documents_with_qualifying_object_item")
    return dict(accepted_documents=n,rejected_physical_lines=cr["sources"][label]["counts"]["rejected"],collection_path_failures={k:fail[k] for k in FAILURES},terminal_type_counts={k:tt[k] for k in KINDS},array_count=total,empty_arrays=pcounts["empty_arrays"],arrays_without_object_items=pcounts["arrays_without_object_items"],arrays_with_nonobject_items=pcounts["arrays_with_nonobject_items"],raw_items=raw,item_type_counts={k:it[k] for k in KINDS},eligible_object_items=obj,qualifying_object_items=qparents[mode],raw_cardinality_counts=rm,object_cardinality_counts=om,cardinality_joint=matrix,both_within_arrays=joint["within","within"],document_counts={k:docm[k] for k in names},both_within_array_fraction=fraction(joint["within","within"],total),every_reached_array_both_within_document_fraction=fraction(docm["documents_with_every_array_both_within"],docm["documents_with_array"]))
def audit(q):
    exact(q,("nested_request","nested_stdout_sha256","collection_path","raw_cardinality","object_cardinality","array_context_stdout_sha256"))
    r=q["nested_request"];path=q["collection_path"];need(type(path) is list and len(path)<=23 and canon(r["parent_path"])==canon(path+[{"any_index":True}]))
    contract(q["raw_cardinality"]);contract(q["object_cardinality"]);source=pinned()
    with tempfile.TemporaryDirectory(prefix="l15-collection-cardinality-") as td:
        root=Path(td)
        for rel,b in source:
            p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        cr=actual(root,C,r,q["nested_stdout_sha256"],2*1048576)
        need(cr["schema"]=="pocket.lattice.l15.source_bound_joint_support.v1" and cr["request_sha256"]==sha(canon(r)) and cr["source_completeness_verified"] is False and cr["identity_inferred"] is False)
        data={label:reconstruct(r[label+"_resume"],cr["sources"][label],r["document_field"]) for label in ("before","after")}
        arq=dict(before=data["before"][0],after=data["after"][0],parent_path=path,parent_kind="array",child_contracts=[],parent_cardinality=q["raw_cardinality"],co_occurrence=None)
        ar=actual(root,A,arq,q["array_context_stdout_sha256"],1048576)
    need(ar["schema"]=="pocket.lattice.l15.parent_context.v1" and ar["canonical_request_sha256"]==sha(canon(arq)) and ar["parent_kind"]=="array" and ar["parent_path"]==path and ar["parent_cardinality"]==q["raw_cardinality"] and all(ar[z] is False for z in ("source_completeness_verified","array_identity_inferred","schema_inferred")))
    sides={label:side(q,cr,ar,label,*data[label]) for label in ("before","after")}
    return dict(schema="pocket.lattice.l15.collection_cardinality_reconciliation.v1",input_sha256=sha(canon(q)),nested_stdout_sha256=q["nested_stdout_sha256"],array_context_stdout_sha256=q["array_context_stdout_sha256"],raw_cardinality=q["raw_cardinality"],object_cardinality=q["object_cardinality"],scope="Caller explicit raw array item range and eligible object-item range on identical supplied collection paths; only actual reached arrays enter cardinality denominator. No inferred schema, identity, source truth, repair or selection.",sides=sides,schema_inferred=False,array_identity_inferred=False,source_completeness_verified=False,raw_payload_disclosed=False,automatic_action_performed=False)
def main():
    try:
        need(len(sys.argv)==1);raw=sys.stdin.buffer.read(LIMIT+1);need(len(raw)<=LIMIT);q=decode(raw);need(len(canon(q))<=LIMIT)
        out=canon(audit(q))+b"\n";need(len(out)<=OUTPUT);sys.stdout.buffer.write(out);return 0
    except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,StopIteration,RecursionError,OverflowError,OSError,subprocess.SubprocessError):print('{"error":"INVALID_COLLECTION_CARDINALITY"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
