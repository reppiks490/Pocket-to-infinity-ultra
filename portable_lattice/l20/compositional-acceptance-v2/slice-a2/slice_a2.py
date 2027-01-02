"""L20-V3-A2: fixed synthetic resumed-byte -> partition -> contract -> range proof."""
from __future__ import annotations
import base64
import builtins
import hashlib
import json
import pathlib
import sys
import types

HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[3]
MAX_RAW=256*1024
MAX_ROWS=256
MAX_FIELDS=8
MAX_WIRE=4*1024*1024
MAX_OUTPUT=1024*1024
# Fixed literal source paths, exact sizes, exact reviewed SHA. Never read
# dependency pins from user input or a mutable dispatch manifest.
PINS=(
 ("schema","portable_lattice/l01/schema_drift.py",6188,"ca63076b3b09a6a0e0fe85d10c600b98fdab8ab2a2e96d3d9003de3be02bd4a9"),
 ("chunks","portable_lattice/l01/chunks/schema_chunks.py",7895,"4fd7bdf641bca135d95235c4807465bbf8b4789409f3fd7b265084d0fb98d2f7"),
 ("partition","portable_lattice/l01/partition-proof/partition_proof.py",6803,"dadc926df98c9559a4525e58f517fe382eb4bc66a4b21ecb3cdeec501c6c46ec"),
 ("custody","portable_lattice/l16/custody/custody.py",5982,"f9f31f0d8aee130ace008b42101a0a04a99f2afa4653a3dd367856857bb49b83"),
 ("root","portable_lattice/l16/quarantine.py",4694,"7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0"),
 ("stream","portable_lattice/l16/chunk-stream/stream_quarantine.py",6403,"9ff18bcfa6cbbc21635a06cb04b23c9db17de11fc3363837a3194747ebbc7c0d"),
 ("resume","portable_lattice/l16/stream-resume/stream_resume.py",9453,"88e3b9738787dd3783e1f3c6ef8b241e8bf662b90a8def5d500ccca0ed2c15a0"),
 ("missing","portable_lattice/l06/missingness.py",6459,"ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7"),
 ("contract","portable_lattice/l13/contract-check/contract_check.py",10471,"a5f3ddb6e48e304dd810768224b2ae63f2fd4e50c59919be000bc12481683398"),
 ("inert","portable_lattice/l14/inert_table.py",6389,"fcd500019cc63038ee7e2fde271a13311c788003423bee36e03b8b823dc91c2a"),
 ("range","portable_lattice/l14/range-proof/range_proof.py",9284,"aa6fd0b080ced116b0ab4888ba92546d1581566d9eaf326be8e339f90697b114"),
)
_CACHE=None
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode("ascii")
def utf(v):return json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode("utf-8","strict")
def check(ok):
    if not ok:raise ValueError("Invalid fixed composed acceptance request.")
def keys(v,expected):check(type(v) is dict and set(v)==set(expected))
def same(a,b):return canon(a)==canon(b)

def _modules():
    """Preflight all literal reviewed bytes before activation; fixed project import map."""
    global _CACHE
    checked={}
    for name,relative,size,pin in PINS:
        path=ROOT/relative
        try:
            check(not path.is_symlink() and path.resolve()==path)
            with path.open("rb") as f:raw=f.read(size+1)
        except OSError:raise ValueError("Missing pinned dependency.") from None
        check(len(raw)==size and sha(raw)==pin);checked[name]=(path,raw)
    if _CACHE is not None:return _CACHE
    modules={}
    def fixed_import(name,globals=None,locals=None,fromlist=(),level=0):
        # The three legacy L01/custody modules use these exact static imports.
        direct={"portable_lattice.l01.schema_drift":"schema","portable_lattice.l16.quarantine":"root"}
        groups={"portable_lattice.l01":("schema_drift","schema"),
                "portable_lattice.l01.chunks":("schema_chunks","chunks"),
                "portable_lattice.l16.custody":("custody","custody")}
        if level==0 and name in direct:return modules[direct[name]]
        if level==0 and name in groups:
            attr,key=groups[name];check(tuple(fromlist)==(attr,));return types.SimpleNamespace(**{attr:modules[key]})
        check(level==0 and name in {"hashlib","json","math","re","sys","base64","binascii","pathlib","collections","html","types","unicodedata","builtins","__future__"})
        return builtins.__import__(name,globals,locals,fromlist,level)
    fixed={"chunks","custody","partition"}
    # Stream is preflighted above; reviewed resume loads it and root again
    # using their own same-byte pin gate. Contract/range likewise independently
    # verify their pinned dependencies using exact known source.
    for name in ("root","schema","missing","inert","chunks","custody","partition","contract","resume","range"):
        path,raw=checked[name];mod=types.ModuleType("_l20_a2_"+name);mod.__file__=str(path)
        if name in fixed:mod.__dict__["__builtins__"]={**vars(builtins),"__import__":fixed_import}
        old_path=list(sys.path)
        try:exec(compile(raw,str(path),"exec",dont_inherit=True),mod.__dict__)
        finally:sys.path[:]=old_path
        modules[name]=mod
    _CACHE=modules
    return modules

def _expected_lines(raw,q):
    accepted={x["line"]:x for x in q["accepted"]};rejected={x["line"]:x for x in q["rejected"]}
    check(not (set(accepted)&set(rejected)))
    out=[];start=0
    while start<len(raw):
        end=raw.find(b"\n",start)
        end=len(raw) if end<0 else end+1
        line=len(out)+1;digest=sha(raw[start:end]);row=dict(line=line,offset=start,length=end-start,sha256=digest)
        if line in accepted:
            check(accepted[line]["sha256"]==digest);row["status"]="accepted"
        else:
            check(line in rejected and rejected[line]["sha256"]==digest)
            row.update(status="rejected",reason=rejected[line]["reason"])
        out.append(row);start=end
    check(len(out)==q["counts"]["lines"]==len(accepted)+len(rejected))
    return out

def _kind(v):return {bool:"BOOLEAN",int:"INTEGER",float:"REAL",str:"STRING"}[type(v)]
def _headers(fields):
    result=["line","line_sha256"]
    for i,name in enumerate(fields):result.extend((f"{i}:state:{name}",f"{i}:value:{name}"))
    return result
def _table(accepted,fields):
    rows=[]
    for entry in accepted:
        r=entry["record"];check(set(r)<=set(fields));out=[entry["line"],entry["sha256"]]
        for name in fields:
            if name not in r:out.extend(("ABSENT",None))
            elif r[name] is None:out.extend(("NULL",None))
            else:out.extend((_kind(r[name]),r[name]))
        rows.append(out)
    return dict(headers=_headers(fields),rows=rows)
def _rebuild(table,fields):
    keys(table,("headers","rows"));check(table["headers"]==_headers(fields))
    out=[]
    for row in table["rows"]:
        check(type(row) is list and len(row)==2+2*len(fields) and type(row[0]) is int and type(row[1]) is str)
        record={}
        for i,name in enumerate(fields):
            state,value=row[2+2*i:4+2*i]
            if state=="ABSENT":check(value is None)
            elif state=="NULL":check(value is None);record[name]=None
            else:check(value is not None and _kind(value)==state);record[name]=value
        out.append(dict(line=row[0],sha256=row[1],record=record))
    return out

def audit(request):
    keys(request,("resume","partition","contract","accepted_sha256","range"))
    check(len(canon(request))<=MAX_WIRE)
    m=_modules();p=request["partition"];r=request["resume"];c=request["contract"]
    keys(p,("policy","before_base64","after_base64","chunks"))
    check(p["policy"]=="accepted_only" and p["before_base64"]=="")
    raw=m["custody"]._decode(p["after_base64"],MAX_RAW)
    keys(c,("fields","unknown_fields"));check(type(c["fields"]) is list and 1<=len(c["fields"])<=MAX_FIELDS and c["unknown_fields"]=="reject")
    check(type(r) is dict and r.get("total_bytes")==len(raw) and r.get("source_sha256")==sha(raw))
    q=m["root"].quarantine(raw);check(q["counts"]["lines"]<=MAX_ROWS)
    check(sha(utf(q["accepted"]))==request["accepted_sha256"])
    # Exact actual prefix replay, scanner receipt, and whole raw-byte binding.
    resumed=m["resume"].resume(r)
    for chunk in r["prefix"]["chunks"]+r["suffix_chunks"]:
        a=chunk["offset"];b=a+chunk["length"]
        check(base64.b64decode(chunk["base64"],validate=True)==raw[a:b])
    expected=dict(source_sha256=sha(raw),total_bytes=len(raw),counts=q["counts"],line_receipts=_expected_lines(raw,q))
    check(same(resumed["audit"],expected))
    # Caller-supplied L01 receipts are fully recomputed by exact pinned proof.
    result=m["partition"].audit(p)
    check(result["partition_proof_verified"] and result["after"]["source_sha256"]==sha(raw))
    check(all(result["after"][k]==v for k,v in q["counts"].items()))
    check(result["before"]["source_length"]==0 and result["before"]["lines"]==0)
    accepted=q["accepted"];rows=[x["record"] for x in accepted]
    contract=m["contract"].audit(dict(source_base64=p["after_base64"],source_sha256=sha(raw),accepted_sha256=request["accepted_sha256"],contract=c))
    fields=[f["name"] for f in c["fields"]]
    missing=m["missing"].report(rows,fields)
    check(contract["source_sha256"]==sha(raw) and contract["accepted_sha256"]==request["accepted_sha256"])
    check(contract["producer_count_agreement"] and contract["producer_receipts"]["l06_sha256"]==sha(utf(missing)))
    check(contract["producer_receipts"]["l01_sha256"]==sha(utf(result["schema_result"])))
    check(same(result["schema_result"],m["schema"].compare([],rows)))
    check(contract["counts"]["accepted_rows"]==q["counts"]["accepted"] and contract["counts"]["rejected_lines"]==q["counts"]["rejected"])
    # Independent three-state per-field margins, no absent/null conflation.
    for i,name in enumerate(fields):
        absent=sum(name not in row for row in rows);null=sum(name in row and row[name] is None for row in rows)
        check(missing["column_counts"][i]==dict(column=name,denominator=len(rows),absent=absent,null=null,observed=len(rows)-absent-null,unobserved=absent+null))
    bad=contract["counts"]["invalid_accepted_rows"]
    counts=dict(lines=q["counts"]["lines"],accepted=q["counts"]["accepted"],rejected=q["counts"]["rejected"],contract_invalid=bad)
    out=dict(schema="pocket.lattice.l20.v3-a2/1",status="verified",source_sha256=sha(raw),source_bytes=len(raw),
             accepted_sha256=request["accepted_sha256"],counts=counts,
             stages=dict(resume_sha256=sha(canon(resumed)),checkpoint_sha256=resumed["checkpoint_sha256"],
                         partition_sha256=sha(canon(result)),contract_sha256=sha(canon(contract)),l06_sha256=sha(canon(missing))),
             profiles=missing["column_counts"])
    reasons=[]
    if counts["rejected"]:reasons.append("quarantined_lines")
    if bad:reasons.append("contract_invalid")
    if not rows:reasons.append("no_accepted_rows")
    if reasons:
        out.update(status="withheld",withheld_reasons=reasons)
        # No range computation, table generation, source payload or proof.
        check(request["range"] is None)
    else:
        check(contract["supplied_source_conforms"] is True)
        rr=request["range"];keys(rr,("start","end","expected_root","proof","header_tokens","selected_rows"))
        start,end=rr["start"],rr["end"]
        check(type(start) is int and type(end) is int and 0<=start<end<=len(rows))
        table=_table(accepted,fields)
        inert=m["inert"].encode(table);decoded=m["inert"].decode(inert["transport"],inert["manifest"])
        check(same(table,decoded) and same(_rebuild(decoded,fields),accepted))
        commitment=m["range"].commit(inert);proof=m["range"].prove(inert,start,end)
        check(commitment["root_sha256"]==rr["expected_root"] and same(proof,rr["proof"]))
        tokens=[line.split(",") for line in inert["transport"][:-1].split("\n")]
        check(same(tokens[0],rr["header_tokens"]) and same(tokens[start+1:end+1],rr["selected_rows"]))
        verified=m["range"].verify(rr["proof"],rr["expected_root"],rr["header_tokens"],rr["selected_rows"])
        check(verified["verified"] is True and verified["root_sha256"]==rr["expected_root"] and verified["membership_rows"]==end-start)
        selected=dict(headers=[m["inert"]._untoken(t) for t in rr["header_tokens"]],
                      rows=[[m["inert"]._untoken(t) for t in row] for row in rr["selected_rows"]])
        check(same(_rebuild(selected,fields),accepted[start:end]))
        out["table"]=dict(table_sha256=inert["manifest"]["table_sha256"],transport_sha256=inert["manifest"]["transport_sha256"],rows=len(rows),columns=len(table["headers"]))
        out["range"]=dict(root_sha256=rr["expected_root"],proof_sha256=sha(canon(proof)),verification_sha256=sha(canon(verified)),
                          selected_line_ordinals=[x["line"] for x in accepted[start:end]],start=start,end=end,membership_rows=end-start)
    check(len(canon(out))<=MAX_OUTPUT)
    return out

def _pairs(pairs):
    result={}
    for k,v in pairs:check(k not in result);result[k]=v
    return result
def _constant(_):raise ValueError("Invalid numeric metadata.")
def _integer(token):
    check(len(token)<=9 and token!="-0");return int(token)
def main():
    try:
        check(len(sys.argv)==1)
        raw=sys.stdin.buffer.read(MAX_WIRE+1);check(len(raw)<=MAX_WIRE)
        request=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_pairs,parse_int=_integer,parse_float=_constant,parse_constant=_constant)
        out=audit(request);sys.stdout.buffer.write(canon(out)+b"\n");return 0
    except (ValueError,TypeError,KeyError,RuntimeError,RecursionError,OverflowError):
        sys.stderr.write('{"error":{"code":"INVALID_INPUT"}}\n');return 2
if __name__=="__main__":raise SystemExit(main())
