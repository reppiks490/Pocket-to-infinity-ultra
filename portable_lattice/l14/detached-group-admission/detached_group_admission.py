"""Detached exact pinned partition group admission; actual B for one group only."""
import bisect,hashlib,json,sys
from pathlib import Path
from types import ModuleType
ROOT=Path(__file__).resolve().parents[3]
PINS=(
("portable_lattice/l14/multi-range-proof/multi_range.py",7075,"95fa929a0c64867fbe11ec35fd4ad1eeb345ffd253e1c43c950b64c4ac267181"),
("portable_lattice/l14/range-proof/range_proof.py",9284,"aa6fd0b080ced116b0ab4888ba92546d1581566d9eaf326be8e339f90697b114"),
("portable_lattice/l14/inert_table.py",6389,"fcd500019cc63038ee7e2fde271a13311c788003423bee36e03b8b823dc91c2a"))
MAX_INPUT=MAX_OUTPUT=1024*1024
SCOPE="One caller-pinned verified parent; disjoint selected ordinal groups and explicit residual; no hidden row access or token disclosure."
def require(ok):
    if not ok:raise ValueError("INVALID_DETACHED_GROUP_ADMISSION")
def exact(x,keys):require(type(x) is dict and set(x)==set(keys))
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def digest(x):return hashlib.sha256(canon(x)).hexdigest()
def hex64(x):require(type(x) is str and len(x)==64 and all(c in "0123456789abcdef" for c in x));return x
def number(x,lo,hi):require(type(x) is int and lo<=x<=hi);return x
def pins():
    out=[]
    for rel,n,h in PINS:
        p=ROOT/rel;require(not p.is_symlink())
        with p.open("rb") as f:b=f.read(n+1)
        require(len(b)==n and hashlib.sha256(b).hexdigest()==h);out.append((p,b))
    return out
try:
    p,b=pins()[0];B=ModuleType("_l14_detached_exact_B");B.__file__=str(p)
    exec(compile(b,str(p),"exec",dont_inherit=True),B.__dict__)
except (ValueError,ImportError,OSError,SyntaxError):
    if __name__=="__main__":print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
    raise
def indices(n,rs,empty=False):
    require(type(rs) is list and len(rs)<=16 and (empty or bool(rs)));out=[];end=-1
    for r in rs:
        exact(r,("start","end"));a,b=r["start"],r["end"]
        require(type(a) is int and type(b) is int and 0<=a<b<=n and end<a);out.extend(range(a,b));end=b
    return out
def frontier(n,xs):
    # Structural coordinate oracle only for unselected groups; no claim
    # their sibling digests/root are reverified without supplied tokens.
    xs=sorted(xs);width=[n]
    while width[-1]>1:width.append((width[-1]+1)//2)
    out=[]
    def visit(l,i):
        a=i*(1<<l);b=min(n,(i+1)*(1<<l));j=bisect.bisect_left(xs,a)
        if j==len(xs) or xs[j]>=b:out.append((l,i));return
        if l:
            visit(l-1,i*2)
            if i*2+1<width[l-1]:visit(l-1,i*2+1)
    visit(len(width)-1,0);require(len(out)<=320);return sorted(out)
def metadata(w,n,c,h,root,nodes,group=False):
    keys=("membership_rows","proof","proof_sha256","verification","verification_sha256")
    exact(w,keys+("group_ordinal","group_id_sha256") if group else keys)
    p=w["proof"];exact(p,("schema","root_sha256","header_sha256","row_count","columns","ranges","siblings"))
    require(p["schema"]=="l14-multi-range-proof-v1" and p["root_sha256"]==root and p["header_sha256"]==h)
    require(number(p["row_count"],1,1000)==n and number(p["columns"],1,64)==c)
    x=indices(n,p["ranges"]);require(number(w["membership_rows"],1,n)==len(x))
    wanted=frontier(n,x);ss=p["siblings"];require(type(ss) is list and len(ss)==len(wanted))
    for s,(l,i) in zip(ss,wanted):
        exact(s,("level","index","sha256"));require(type(s["level"]) is int and type(s["index"]) is int and (s["level"],s["index"])==(l,i))
        d=hex64(s["sha256"]);require((l,i) not in nodes or nodes[l,i]==d);nodes[l,i]=d
    require(hex64(w["proof_sha256"])==digest(p))
    v=dict(schema="l14-multi-range-verification-v1",verified=True,root_sha256=root,ranges=p["ranges"],membership_rows=len(x))
    require(canon(w["verification"])==canon(v) and hex64(w["verification_sha256"])==digest(v))
    return set(x)
def selected_root(proof,header,rows):
    # Independent literal original A framing for the ONE verified group.
    # Other group sibling coordinates are only structural records above.
    u=lambda x:x.to_bytes(8,"big")
    H=lambda tag,*parts:hashlib.sha256(b"L14-RANGE-v1\0"+tag+b"\0"+b"".join(parts)).digest()
    frame=lambda b:u(len(b))+b
    line=lambda ts:(",".join(ts)+"\n").encode("ascii")
    n,c=proof["row_count"],proof["columns"]
    hd=H(b"header",u(c),frame(line(header)));require(hd.hex()==proof["header_sha256"])
    selected=indices(n,proof["ranges"]);require(len(selected)==len(rows))
    nodes={(0,i):H(b"leaf",hd,u(n),u(i),frame(line(row))) for i,row in zip(selected,rows)}
    for s in proof["siblings"]:
        key=s["level"],s["index"];require(key not in nodes);nodes[key]=bytes.fromhex(s["sha256"])
    widths=[n]
    while widths[-1]>1:widths.append((widths[-1]+1)//2)
    def visit(l,i):
        if (l,i) in nodes:return nodes[l,i]
        require(l>0)
        left=visit(l-1,2*i)
        result=H(b"pair",u(l),u(i),left,visit(l-1,2*i+1)) if 2*i+1<widths[l-1] else H(b"odd",u(l),u(i),left)
        nodes[l,i]=result;return result
    return H(b"root",hd,u(n),u(c),visit(len(widths)-1,0)).hex()
def audit(req):
    pins();exact(req,("partition_report","partition_receipt_sha256","expected_root","expected_parent_proof_sha256","expected_parent_receipt_sha256",
                      "expected_parent_ranges","expected_residual_ranges","expected_group_ordinal","expected_group_ranges","header_tokens","selected_rows"))
    require(len(canon(req))<=MAX_INPUT)
    r=req["partition_report"];require(hex64(req["partition_receipt_sha256"])==digest(r))
    exact(r,("schema","scope","expected_root","input_sha256","parent_proof_sha256","parent_receipt_sha256","original_row_count","parent_membership_rows","original_hidden_row_count","covered_membership_rows","residual_membership_rows",
             "residual_ranges","complete_parent_partition","groups","covered_union","raw_token_disclosed","source_authenticity_verified","hidden_rows_recovered"))
    require(r["schema"]=="pocket.lattice.l14.proof_partition.v1" and r["scope"]==SCOPE)
    hex64(r["input_sha256"]);root=hex64(req["expected_root"]);require(r["expected_root"]==root)
    require(hex64(req["expected_parent_proof_sha256"])==r["parent_proof_sha256"] and hex64(req["expected_parent_receipt_sha256"])==r["parent_receipt_sha256"])
    require(r["raw_token_disclosed"] is False and r["source_authenticity_verified"] is False and r["hidden_rows_recovered"] is False)
    n=number(r["original_row_count"],1,1000);parent=set(indices(n,req["expected_parent_ranges"]))
    require(number(r["parent_membership_rows"],1,n)==len(parent) and number(r["original_hidden_row_count"],0,n)==n-len(parent))
    residual=set(indices(n,req["expected_residual_ranges"],empty=True))
    require(canon(req["expected_residual_ranges"])==canon(r["residual_ranges"]) and number(r["residual_membership_rows"],0,n)==len(residual))
    require(r["complete_parent_partition"] is (not residual) and residual<=parent)
    union=r["covered_union"];p=union["proof"];c=number(p["columns"],1,64);h=hex64(p["header_sha256"])
    nodes={};union_set=metadata(union,n,c,h,root,nodes)
    group=r["groups"];require(type(group) is list and 1<=len(group)<=8)
    ordinal=number(req["expected_group_ordinal"],0,len(group)-1)
    expected_selected=set(indices(n,req["expected_group_ranges"]))
    seen=set();labels=set();chosen=None
    for i,w in enumerate(group):
        require(number(w["group_ordinal"],0,len(group)-1)==i)
        lab=hex64(w["group_id_sha256"]);require(lab not in labels);labels.add(lab)
        xs=metadata(w,n,c,h,root,nodes,group=True)
        require(xs<=parent and not(xs&seen));seen.update(xs)
        if i==ordinal:
            require(xs==expected_selected and canon(w["proof"]["ranges"])==canon(req["expected_group_ranges"]));chosen=w
    require(chosen is not None and seen==union_set and number(r["covered_membership_rows"],1,n)==len(seen))
    require(not(seen&residual) and seen|residual==parent)
    if not residual:
        require(union["proof_sha256"]==r["parent_proof_sha256"] and union["verification_sha256"]==r["parent_receipt_sha256"])
    # Only nominated selected tokens supplied. Actual B independently
    # verifies this exact group under the explicit caller root.
    v=B.verify(chosen["proof"],root,req["header_tokens"],req["selected_rows"])
    require(canon(v)==canon(chosen["verification"]) and digest(v)==chosen["verification_sha256"])
    require(v["verified"] is True and v["membership_rows"]==len(expected_selected))
    require(selected_root(chosen["proof"],req["header_tokens"],req["selected_rows"])==root)
    result=dict(schema="pocket.lattice.l14.detached_group_admission.v1",
                scope="Caller-pinned partition report structure and one actual nominated B group membership only; no parent/other-group proof or source authenticity claim.",
                original_declared_row_count=n,parent_declared_selected_count=len(parent),nominated_group_verified_count=len(expected_selected),
                parent_other_groups_unverified_count=len(seen-expected_selected),parent_residual_unverified_count=len(residual),
                original_hidden_row_count=n-len(parent),original_all_other_rows_not_verified_count=n-len(expected_selected),
                nominated_all_declared_parent_rows=len(expected_selected)==len(parent),declared_complete_parent_partition=not residual,
                partition_report_digest_matched=True,partition_structure_consistent=True,nominated_group_membership_verified=True,nominated_group_root_independently_recomputed=True,
                partition_execution_recomputed=False,parent_membership_reverified=False,entire_parent_membership_reverified=False,
                covered_union_membership_reverified=False,other_group_memberships_reverified=False,
                raw_token_disclosed=False,source_authenticity_verified=False,hidden_rows_recovered=False)
    require(sum((result["nominated_group_verified_count"],result["parent_other_groups_unverified_count"],len(residual),result["original_hidden_row_count"]))==n)
    require(len(canon(result))+1<=MAX_OUTPUT);return result
def main():
    try:
        require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        p=B._dependency(check_disk=True)._dependency(check_disk=True)
        sys.stdout.buffer.write(canon(audit(p._parse(raw)))+b"\n");return 0
    except (ValueError,TypeError,KeyError,ImportError,OSError,OverflowError,RecursionError):
        print('{"error":"INVALID_DETACHED_GROUP_ADMISSION"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
