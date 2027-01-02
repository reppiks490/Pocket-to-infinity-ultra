"""L14-V3-B: canonical disjoint range union proof against exact V3-A root."""
import hashlib
import json
import pathlib
import sys
import types

INERT_SHA="fcd500019cc63038ee7e2fde271a13311c788003423bee36e03b8b823dc91c2a"
A_SHA="aa6fd0b080ced116b0ab4888ba92546d1581566d9eaf326be8e339f90697b114"
MAX_RANGES=16
MAX_SIBLINGS=320
MAX_INPUT_BYTES=5*1024*1024
MAX_OUTPUT_BYTES=1024*1024
FIELDS={"schema","root_sha256","header_sha256","row_count","columns","ranges","siblings"}
_A=None

def _checked(path,size,digest):
    try:
        if path.is_symlink():raise ValueError("Pinned dependency must be literal.")
        with path.open("rb") as f:raw=f.read(size+1)
    except OSError:raise ValueError("Pinned dependency unavailable.") from None
    if len(raw)!=size or hashlib.sha256(raw).hexdigest()!=digest:
        raise ValueError("Pinned dependency mismatch.")
    return raw

def _dependency(*,check_disk=False):
    """Preflight both literal reviewed sources; compile same exact A bytes."""
    global _A
    if _A is not None and not check_disk:return _A
    base=pathlib.Path(__file__).resolve().parent.parent
    inert=base/"inert_table.py";a=base/"range-proof"/"range_proof.py"
    if a.parent.is_symlink():raise ValueError("Pinned directory must be literal.")
    _checked(inert,6389,INERT_SHA);raw=_checked(a,9284,A_SHA)
    if _A is None:
        mod=types.ModuleType("_l14_exact_range_a");mod.__file__=str(a)
        exec(compile(raw,str(a),"exec",dont_inherit=True),mod.__dict__)
        _A=mod
    return _A

def encode(value):
    return json.dumps(value,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode("ascii")

def _keys(v,fields):
    if type(v) is not dict or set(v)!=set(fields):raise ValueError("Invalid envelope.")

def _ranges(n,rs):
    if type(rs) is not list or len(rs)>MAX_RANGES:raise ValueError("Invalid range list.")
    if n==0:
        if rs:raise ValueError("Empty table requires empty range list.")
        return []
    if not rs:raise ValueError("No membership range.")
    out=[];prior=-1
    for r in rs:
        _keys(r,("start","end"));lo,hi=r["start"],r["end"]
        if type(lo) is not int or type(hi) is not int or not 0<=lo<hi<=n or lo<=prior:
            raise ValueError("Overlapping, adjacent, reordered or invalid range.")
        out.extend(range(lo,hi));prior=hi
    return out

def _frontier(n,indices):
    known=set(indices);width=n;level=0;coords=[]
    while width>1:
        parents={i//2 for i in known}
        for parent in sorted(parents):
            for i in (2*parent,2*parent+1):
                if i<width and i not in known:coords.append((level,i))
        known=parents;width=(width+1)//2;level+=1
    if len(coords)>MAX_SIBLINGS:raise ValueError("Frontier cap.")
    return sorted(coords)

def prove(bundle,ranges):
    a=_dependency(check_disk=True)
    # Exact A fully validates original inert bundle and constructs identical
    # full root. Union only changes boundary frontier, not any hash grammar.
    n,c,hd,levels,root=a._prepare(bundle)
    indices=_ranges(n,ranges)
    siblings=[dict(level=l,index=i,sha256=levels[l][i].hex()) for l,i in _frontier(n,indices)]
    result=dict(schema="l14-multi-range-proof-v1",root_sha256=root.hex(),header_sha256=hd.hex(),
                row_count=n,columns=c,ranges=[dict(r) for r in ranges],siblings=siblings)
    if len(encode(result))>MAX_OUTPUT_BYTES:raise ValueError("Output cap.")
    return result

def verify(proof,expected_root,header_tokens,selected_rows):
    a=_dependency(check_disk=True);p=a._dependency(check_disk=True)
    _keys(proof,FIELDS)
    if proof["schema"]!="l14-multi-range-proof-v1":raise ValueError("Invalid proof schema.")
    expected=a._digest(expected_root)
    if a._digest(proof["root_sha256"])!=expected:raise ValueError("Pinned root mismatch.")
    n=a._integer(proof["row_count"],0,p.MAX_ROWS);c=a._integer(proof["columns"],1,p.MAX_COLUMNS)
    indices=_ranges(n,proof["ranges"])
    if type(selected_rows) is not list or len(selected_rows)!=len(indices):
        raise ValueError("Wrong selected token row count.")
    coords=_frontier(n,indices);siblings=proof["siblings"]
    if type(siblings) is not list or len(siblings)!=len(coords):raise ValueError("Frontier mismatch.")
    supplied={}
    for item,coord in zip(siblings,coords):
        _keys(item,("level","index","sha256"));l,i=item["level"],item["index"]
        if type(l) is not int or type(i) is not int or (l,i)!=coord:
            raise ValueError("Noncanonical frontier coordinate.")
        supplied[coord]=a._digest(item["sha256"])
    header=a._validated_token_line(p,header_tokens,c,header=True);hd=a._header(c,header)
    if hd!=a._digest(proof["header_sha256"]):raise ValueError("Header mismatch.")
    known={};size=len(header)
    for i,row in zip(indices,selected_rows):
        line=a._validated_token_line(p,row,c);size+=len(line)
        if size>p.MAX_TRANSPORT_BYTES:raise ValueError("Selected transport cap.")
        known[i]=a._leaf(hd,n,i,line)
    if len(encode(dict(proof=proof,expected_root=expected_root,header_tokens=header_tokens,selected_rows=selected_rows)))>MAX_INPUT_BYTES:
        raise ValueError("Verification input cap.")
    if n==0:tree=a._empty(hd)
    else:
        width=n;level=0
        while width>1:
            nxt={}
            for j in sorted({i//2 for i in known}):
                def child(i):
                    return known[i] if i in known else supplied[level,i]
                i=2*j;left=child(i);right=child(i+1) if i+1<width else None
                nxt[j]=a._parent(level+1,j,left,right)
            known=nxt;width=(width+1)//2;level+=1
        if set(known)!={0}:raise ValueError("Root reconstruction failure.")
        tree=known[0]
    if a._root(hd,n,c,tree)!=expected:raise ValueError("Union not bound to pinned root.")
    return dict(schema="l14-multi-range-verification-v1",verified=True,root_sha256=expected_root,
                ranges=[dict(r) for r in proof["ranges"]],membership_rows=len(indices))

def main():
    try:
        if len(sys.argv)!=1:raise ValueError("Unexpected args.")
        a=_dependency(check_disk=True);p=a._dependency(check_disk=True)
        raw=sys.stdin.buffer.read(MAX_INPUT_BYTES+1)
        if len(raw)>MAX_INPUT_BYTES:raise ValueError("Input cap.")
        req=p._parse(raw)
        if type(req) is not dict:raise ValueError("Invalid request.")
        if req.get("operation")=="prove":
            _keys(req,("operation","bundle","ranges"));out=prove(req["bundle"],req["ranges"])
        elif req.get("operation")=="verify":
            _keys(req,("operation","proof","expected_root","header_tokens","selected_rows"))
            out=verify(req["proof"],req["expected_root"],req["header_tokens"],req["selected_rows"])
        else:raise ValueError("Invalid operation.")
        sys.stdout.buffer.write(encode(out)+b"\n");return 0
    except (ValueError,TypeError,KeyError,OverflowError,RecursionError):
        sys.stderr.write('{"error":{"code":"INVALID_INPUT"}}\n');return 2
if __name__=="__main__":raise SystemExit(main())
