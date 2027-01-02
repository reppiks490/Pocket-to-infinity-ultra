"""Fixed source-bound named diagnosis → diagnostic table → two proofs → proof-only union."""
import hashlib,json,sys,types
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parents[3]
PINS=(
("diagnosis","portable_lattice/l13/contract-diagnosis/contract_diagnosis.py",12191,"9716d70c2636791d3e12e4a89dd85ddf623ee71ed8323cbab464cd7d333c2ebb"),
("contract","portable_lattice/l13/contract-check/contract_check.py",10471,"a5f3ddb6e48e304dd810768224b2ae63f2fd4e50c59919be000bc12481683398"),
("schema","portable_lattice/l01/schema_drift.py",6188,"ca63076b3b09a6a0e0fe85d10c600b98fdab8ab2a2e96d3d9003de3be02bd4a9"),
("missing","portable_lattice/l06/missingness.py",6459,"ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7"),
("quarantine","portable_lattice/l16/quarantine.py",4694,"7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0"),
("union","portable_lattice/l14/proof-union/proof_union.py",7704,"7294c070bfcc9fafb4c08d25f3d4bcc3e82e7e5cb33b773dbf4becfd5d03bd74"),
("multi","portable_lattice/l14/multi-range-proof/multi_range.py",7075,"95fa929a0c64867fbe11ec35fd4ad1eeb345ffd253e1c43c950b64c4ac267181"),
("range","portable_lattice/l14/range-proof/range_proof.py",9284,"aa6fd0b080ced116b0ab4888ba92546d1581566d9eaf326be8e339f90697b114"),
("inert","portable_lattice/l14/inert_table.py",6389,"fcd500019cc63038ee7e2fde271a13311c788003423bee36e03b8b823dc91c2a"),
)
MAX_INPUT=4*1024*1024
MAX_OUTPUT=1024*1024
MAX_RANGES=16
HEADERS=["physical_ordinal","line_sha256","left_support","right_support"]
class DependencyError(ValueError):pass
def check(x):
    if not x:raise ValueError("INVALID_INPUT")
def keys(v,k):check(type(v) is dict and set(v)==set(k))
def sha(b):return hashlib.sha256(b).hexdigest()
def utf(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode("utf-8","strict")
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def digest(v):return sha(canon(v))
def load():
    checked={}
    # Preflight the complete fixed reviewed closure before any project source
    # activation; original diagnosis and union loaders recheck nested pins.
    for name,rel,size,h in PINS:
        p=ROOT/rel
        try:
            if p.is_symlink() or p.resolve()!=p:raise DependencyError()
            with p.open("rb") as f:b=f.read(size+1)
            if len(b)!=size or sha(b)!=h:raise DependencyError()
        except OSError:raise DependencyError() from None
        checked[name]=(p,b)
    modules={}
    for name in ("diagnosis","union"):
        p,b=checked[name];m=types.ModuleType("_reviewed_a3_"+name);m.__file__=str(p)
        exec(compile(b,str(p),"exec",dont_inherit=True),m.__dict__);modules[name]=m
    return modules
try:M=load()
except DependencyError:
    print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
def kind(v):
    return {type(None):"null",bool:"boolean",int:"integer",float:"real",str:"string"}[type(v)]
def issue_set(row,contract):
    # Independent complete issue enumeration, not C's first witnesses or
    # internal _issues function. Explicit named predicates only.
    out=set();fields={f["name"]:f for f in contract["fields"]}
    for n,f in fields.items():
        present=n in row
        if not present and f["required"]:out.add((n,"missing_required","absent"))
        elif present:
            k=kind(row[n])
            if k=="null":
                if not f["nullable"]:out.add((n,"null_disallowed","null"))
            elif k not in f["types"]:out.add((n,"type_disallowed",k))
    if contract["unknown_fields"]=="reject":
        for n in set(row)-set(fields):out.add((n,"unknown_field",kind(row[n])))
    return out
def ranges(indices):
    out=[]
    for i in sorted(indices):
        if out and out[-1]["end"]==i:out[-1]["end"]=i+1
        else:out.append(dict(start=i,end=i+1))
    check(len(out)<=MAX_RANGES)
    return out
def query(q,names):
    keys(q,("rule_names","ranges"));ns=q["rule_names"]
    check(type(ns) is list and 1<=len(ns)<=len(names))
    check(all(type(n) is str and n in names for n in ns) and len(ns)==len(set(ns)))
    return sum(1<<names.index(n) for n in ns)
def audit(req):
    keys(req,("diagnosis_request","diagnosis_receipt_sha256","left_query","right_query","expected_root"))
    d=M["diagnosis"];u=M["union"];q=req["diagnosis_request"]
    # Actual C on caller byte-bound contract receipt and named rules; no
    # untrusted precomputed diagnostic row selection or partial witness use.
    rep=d.audit(q)
    check(type(req["diagnosis_receipt_sha256"]) is str and req["diagnosis_receipt_sha256"]==sha(utf(rep)))
    raw=d.A._b64(q["source_base64"]);cust=d.A.l16.quarantine(raw)
    accepted=cust["accepted"];rejected=cust["rejected"]
    check(cust["input_sha256"]==q["source_sha256"]==rep["source_sha256"]==sha(raw))
    check(sha(utf(accepted))==q["accepted_sha256"]==rep["accepted_sha256"])
    # Independent literal physical LF segmentation, verify every ordinal and
    # digest for accepted and quarantined lines, not just a capped witness.
    physical={};start=0
    while start<len(raw):
        end=raw.find(b"\n",start);end=len(raw) if end<0 else end+1
        physical[len(physical)+1]=sha(raw[start:end]);start=end
    table_entries=accepted+rejected
    check(len(physical)==len(table_entries)==cust["counts"]["lines"]==rep["counts"]["lines"])
    check({e["line"]:e["sha256"] for e in table_entries}==physical and len(accepted)==rep["counts"]["accepted_rows"] and len(rejected)==rep["counts"]["rejected_lines"])
    check([e["line"] for e in accepted]==sorted(e["line"] for e in accepted))
    rules=rep["rule_order"];names=[r["name"] for r in rules]
    pred=[(r["field"],r["reason"],r["observed_kind"]) for r in rules]
    lm=query(req["left_query"],names);rm=query(req["right_query"],names);check(lm!=rm)
    classes=Counter();other_counts=Counter();first={};table=[];left=set();right=set()
    for i,e in enumerate(accepted):
        issues=issue_set(e["record"],q["contract"])
        mask=sum(1<<j for j,p in enumerate(pred) if p in issues)
        other=len(issues-set(pred));k=(mask,bool(other))
        classes[k]+=1;other_counts[k]+=other
        first.setdefault(k,dict(line=e["line"],line_sha256=e["sha256"]))
        l=mask&lm==lm;r=mask&rm==rm
        if l:left.add(i)
        if r:right.add(i)
        table.append([e["line"],e["sha256"],l,r])
    expected=[]
    for mask in range(1<<len(names)):
        match=[n for i,n in enumerate(names) if mask&(1<<i)]
        for residual in (False,True):
            k=(mask,residual);cnt=classes[k]
            expected.append(dict(mask=mask,matched_rules=match,has_other_violations=residual,accepted_rows=cnt,
                named_violation_occurrences=cnt*len(match),other_violation_occurrences=other_counts[k],first_witness=first.get(k)))
    check(canon(expected)==canon(rep["exact_classes"]))
    subset={x["subset_mask"]:x for x in rep["subset_support"]}
    check(subset[lm]["accepted_rows_containing_subset"]==len(left) and subset[rm]["accepted_rows_containing_subset"]==len(right))
    left_ranges=ranges(left);right_ranges=ranges(right);union=left|right;union_ranges=ranges(union)
    # Caller declaration must equal complete support, including empty range
    # lists, and maintain exact types (bool != int by canonical bytes).
    check(canon(req["left_query"]["ranges"])==canon(left_ranges) and canon(req["right_query"]["ranges"])==canon(right_ranges))
    b=u._dependency(check_disk=True);a=b._dependency(check_disk=True);inert=a._dependency(check_disk=True)
    typed_table=dict(headers=HEADERS,rows=table);bundle=inert.encode(typed_table)
    check(canon(inert.decode(bundle["transport"],bundle["manifest"]))==canon(typed_table))
    commitment=a.commit(bundle);expected_root=req["expected_root"]
    check(type(expected_root) is str and expected_root==commitment["root_sha256"] and commitment["row_count"]==len(accepted) and commitment["columns"]==len(HEADERS))
    result=dict(schema="pocket.lattice.l20.slice_a3.v1",
        scope="Supplied byte-bound named diagnosis and exact complete caller-selected class membership in a reconstructed diagnostic table; no raw tokens/rows, authenticity, repair or inference.",
        status="verified" if accepted else "verified_empty_table",
        source_sha256=rep["source_sha256"],accepted_sha256=rep["accepted_sha256"],diagnosis_receipt_sha256=sha(utf(rep)),
        root_sha256=expected_root,reconstructed_commitment_sha256=digest(commitment),
        diagnostic_table_sha256=bundle["manifest"]["table_sha256"],diagnostic_transport_sha256=bundle["manifest"]["transport_sha256"],
        counts=dict(lines=len(physical),accepted=len(accepted),rejected=len(rejected),left=len(left),right=len(right),overlap=len(left&right),union=len(union)),
        selected_ordinal_digests={k:digest([table[i][0] for i in sorted(ids)]) for k,ids in (("left",left),("right",right),("union",union))},
        selected_ranges=dict(left=left_ranges,right=right_ranges,union=union_ranges),
        all_classes_reconciled=True,raw_payload_disclosed=False,source_authenticity_verified=False,
        parent_receipts=None,union_proof=None,union_verification_sha256=None,union_proof_sha256=None)
    if table and (not left or not right):
        # Original B forbids empty proof atop nonempty table. Do not create
        # misleading zero-membership receipt or skip a query silently.
        result["status"]="withheld_empty_support"
        check(len(canon(result))+1<=MAX_OUTPUT);return result
    tokens=[s.split(",") for s in bundle["transport"][:-1].split("\n")]
    header=tokens[0];rows=tokens[1:]
    parents={}
    for side,ids,rs in (("left",left,left_ranges),("right",right,right_ranges)):
        proof=b.prove(bundle,rs);selected=[rows[i] for i in sorted(ids)]
        v=b.verify(proof,expected_root,header,selected)
        check(v["verified"] is True and v["membership_rows"]==len(ids) and proof["ranges"]==rs)
        parents[side]=dict(proof=proof,selected_rows=selected)
    # Actual proof-only C receives only two independently verified proof/token
    # selections and pinned root/header, never full hidden-table bundle.
    merged=u.reconcile(dict(expected_root=expected_root,header_tokens=header,**parents))
    p=merged["union_proof"];v=b.verify(p,expected_root,header,[rows[i] for i in sorted(union)])
    check(p["ranges"]==union_ranges and v["verified"] is True and v["membership_rows"]==len(union))
    check(canon(v)==canon(merged["union_verification"]) and digest(p)==merged["union_proof_sha256"] and digest(v)==merged["union_verification_sha256"])
    counts=merged["counts"]
    check(counts["left_membership_rows"]==len(left) and counts["right_membership_rows"]==len(right) and counts["overlapping_membership_rows"]==len(left&right) and counts["union_membership_rows"]==len(union))
    result.update(parent_receipts=merged["parent_receipts"],union_proof=p,union_verification_sha256=digest(v),union_proof_sha256=digest(p))
    check(len(canon(result))+1<=MAX_OUTPUT)
    return result
def main():
    try:
        check(len(sys.argv)==1)
        raw=sys.stdin.buffer.read(MAX_INPUT+1);check(len(raw)<=MAX_INPUT)
        d=M["diagnosis"];q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=d.A.l01._object,parse_int=d.A.l01._integer,parse_float=d.A.l01._real,parse_constant=d.A.l01._constant)
        result=audit(q);sys.stdout.buffer.write(canon(result)+b"\n");return 0
    except (ValueError,TypeError,UnicodeError,KeyError,OverflowError,RecursionError,OSError):
        print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
