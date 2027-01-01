"""One verified parent proof → explicit disjoint selected membership partition."""
import bisect,hashlib,json,sys
from pathlib import Path
from types import ModuleType
ROOT=Path(__file__).resolve().parents[3]
PINS=(
("portable_lattice/l14/multi-range-proof/multi_range.py",7075,"95fa929a0c64867fbe11ec35fd4ad1eeb345ffd253e1c43c950b64c4ac267181"),
("portable_lattice/l14/range-proof/range_proof.py",9284,"aa6fd0b080ced116b0ab4888ba92546d1581566d9eaf326be8e339f90697b114"),
("portable_lattice/l14/inert_table.py",6389,"fcd500019cc63038ee7e2fde271a13311c788003423bee36e03b8b823dc91c2a"))
MAX_INPUT=MAX_OUTPUT=1024*1024
MAX_GROUPS=8
MAX_RANGES=16
MAX_NODES=320
DOMAIN=b"L14-RANGE-v1\0"
def require(x):
    if not x:raise ValueError("INVALID_PROOF_PARTITION")
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def digest(x):return hashlib.sha256(canon(x)).hexdigest()
def pins():
    out=[]
    for rel,n,h in PINS:
        p=ROOT/rel;require(not p.is_symlink())
        with p.open("rb") as f:b=f.read(n+1)
        require(len(b)==n and hashlib.sha256(b).hexdigest()==h);out.append((p,b))
    return out
try:
    p,b=pins()[0];B=ModuleType("_l14_exact_B");B.__file__=str(p)
    exec(compile(b,str(p),"exec",dont_inherit=True),B.__dict__)
except (ValueError,ImportError,OSError,SyntaxError):
    if __name__=="__main__":print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
    raise
def exact(x,keys):require(type(x) is dict and set(x)==set(keys))
def hex64(x):
    require(type(x) is str and len(x)==64 and all(c in "0123456789abcdef" for c in x));return bytes.fromhex(x)
def u(x):return x.to_bytes(8,"big")
def framed(b):return u(len(b))+b
def H(tag,*parts):return hashlib.sha256(DOMAIN+tag+b"\0"+b"".join(parts)).digest()
def line(ts):return (",".join(ts)+"\n").encode("ascii")
def header(c,ts):return H(b"header",u(c),framed(line(ts)))
def leaf(h,n,i,ts):return H(b"leaf",h,u(n),u(i),framed(line(ts)))
def node(level,i,left,right):return H(b"odd",u(level),u(i),left) if right is None else H(b"pair",u(level),u(i),left,right)
def wrapper(h,n,c,tree):return H(b"root",h,u(n),u(c),tree)
def widths(n):
    out=[n]
    while out[-1]>1:out.append((out[-1]+1)//2)
    return out
def frontier(n,selected):
    # Independent top-down maximal disjoint subtree oracle, not B's
    # bottom-up frontier finder. Every selected index was explicit.
    require(n>0 and bool(selected));ws=widths(n);xs=sorted(selected);out=[]
    def visit(level,i):
        a=i*(1<<level);b=min(n,(i+1)*(1<<level))
        j=bisect.bisect_left(xs,a)
        if j==len(xs) or xs[j]>=b:out.append((level,i));return
        if level:
            visit(level-1,i*2)
            if i*2+1<ws[level-1]:visit(level-1,i*2+1)
    visit(len(ws)-1,0);require(len(out)<=MAX_NODES);return sorted(out)
def idx(n,raw,allow_empty=False):
    require(type(raw) is list and len(raw)<=MAX_RANGES and (allow_empty or bool(raw)))
    out=[];previous=-1
    for r in raw:
        exact(r,("start","end"));a,b=r["start"],r["end"]
        require(type(a) is int and type(b) is int and 0<=a<b<=n and previous<a)
        out.extend(range(a,b));previous=b
    return out
def ranges(xs):
    out=[]
    for i in sorted(xs):
        if out and out[-1]["end"]==i:out[-1]["end"]=i+1
        else:out.append(dict(start=i,end=i+1))
    require(len(out)<=MAX_RANGES);return out
def reconstruct(proof,tokens,h,n,c,expected):
    require(frontier(n,tokens)==[(s["level"],s["index"]) for s in proof["siblings"]])
    known={(0,i):leaf(h,n,i,row) for i,row in tokens.items()}
    for s in proof["siblings"]:
        k=s["level"],s["index"];require(k not in known);known[k]=hex64(s["sha256"])
    ws=widths(n)
    def visit(level,i):
        key=level,i
        if key in known:return known[key]
        require(level>0)
        left=visit(level-1,2*i);right=visit(level-1,2*i+1) if 2*i+1<ws[level-1] else None
        result=node(level,i,left,right);known[key]=result;return result
    require(wrapper(h,n,c,visit(len(ws)-1,0))==expected)
    return known
def derived(xs,tokens,known,h,n,c,expected,hdr):
    selected=sorted(xs);require(bool(selected))
    rs=ranges(selected);siblings=[]
    for l,i in frontier(n,selected):
        require((l,i) in known);siblings.append(dict(level=l,index=i,sha256=known[l,i].hex()))
    proof=dict(schema="l14-multi-range-proof-v1",root_sha256=expected.hex(),header_sha256=h.hex(),row_count=n,columns=c,ranges=rs,siblings=siblings)
    vv=B.verify(proof,expected.hex(),hdr,[tokens[i] for i in selected])
    require(vv["verified"] is True and vv["membership_rows"]==len(selected) and vv["ranges"]==rs)
    reconstruct(proof,{i:tokens[i] for i in selected},h,n,c,expected)
    return dict(proof=proof,proof_sha256=digest(proof),verification=vv,verification_sha256=digest(vv),membership_rows=len(selected))
def audit(req):
    pins();exact(req,("parent_request","parent_receipt_sha256","groups","residual_ranges"));require(len(canon(req))<=MAX_INPUT)
    p=req["parent_request"];exact(p,("proof","expected_root","header_tokens","selected_rows"))
    v=B.verify(p["proof"],p["expected_root"],p["header_tokens"],p["selected_rows"]);require(digest(v)==req["parent_receipt_sha256"])
    proof=p["proof"];n,c=proof["row_count"],proof["columns"];require(n>0)
    parent=idx(n,proof["ranges"]);require(len(parent)==len(p["selected_rows"])==v["membership_rows"])
    tokens=dict(zip(parent,p["selected_rows"]));expected=hex64(p["expected_root"]);hdr=p["header_tokens"]
    h=header(c,hdr);require(h==hex64(proof["header_sha256"]))
    known=reconstruct(proof,tokens,h,n,c,expected)
    group=req["groups"];require(type(group) is list and 1<=len(group)<=MAX_GROUPS)
    used=set();ids=set();result=[]
    for i,g in enumerate(group):
        exact(g,("group_id","ranges"));label=g["group_id"]
        require(type(label) is str and len(label.encode("utf8","strict"))<=128 and bool(label.strip()) and label not in ids and not any(ord(v)<32 or ord(v)==127 for v in label));ids.add(label)
        xs=set(idx(n,g["ranges"]));require(xs<=set(parent) and not(xs&used));used.update(xs)
        result.append(dict(group_ordinal=i,group_id_sha256=digest(label),**derived(xs,tokens,known,h,n,c,expected,hdr)))
    residual=set(idx(n,req["residual_ranges"],allow_empty=True));require(not(residual&used) and residual|used==set(parent))
    require(sum(g["membership_rows"] for g in result)==len(used) and len(used)+len(residual)==len(parent))
    union=derived(used,tokens,known,h,n,c,expected,hdr)
    if not residual:require(union["proof"]==proof and union["verification"]==v)
    out=dict(schema="pocket.lattice.l14.proof_partition.v1",scope="One caller-pinned verified parent; disjoint selected ordinal groups and explicit residual; no hidden row access or token disclosure.",
             input_sha256=digest(req),expected_root=p["expected_root"],parent_proof_sha256=digest(proof),parent_receipt_sha256=digest(v),
             original_row_count=n,parent_membership_rows=len(parent),original_hidden_row_count=n-len(parent),covered_membership_rows=len(used),
             residual_membership_rows=len(residual),residual_ranges=req["residual_ranges"],complete_parent_partition=not residual,
             groups=result,covered_union=union,raw_token_disclosed=False,source_authenticity_verified=False,hidden_rows_recovered=False)
    require(len(canon(out))+1<=MAX_OUTPUT);return out
def main():
    try:
        require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        p=B._dependency(check_disk=True)._dependency(check_disk=True)
        q=p._parse(raw);sys.stdout.buffer.write(canon(audit(q))+b"\n");return 0
    except (ValueError,TypeError,KeyError,ImportError,OSError,OverflowError,RecursionError):
        print('{"error":"INVALID_PROOF_PARTITION"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
