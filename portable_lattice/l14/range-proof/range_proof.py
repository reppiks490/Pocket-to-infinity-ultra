"""L14-V3-A: exact inert-token contiguous row membership, fixed offline."""
from __future__ import annotations
import hashlib
import json
import pathlib
import re
import sys
import types

PINNED_SHA="fcd500019cc63038ee7e2fde271a13311c788003423bee36e03b8b823dc91c2a"
PINNED_BYTES=6389
MAX_INPUT_BYTES=5*1024*1024
MAX_SIBLINGS=64
DOMAIN=b"L14-RANGE-v1\0"
HEX=re.compile(r"[a-f0-9]{64}\Z")
PROOF_FIELDS={"schema","root_sha256","header_sha256","row_count","columns","start","end","siblings"}
_PINNED=None

def _dependency(*,check_disk=False):
    """Literal bounded reviewed bytes, pin before activation, never pyc/import lookup."""
    global _PINNED
    if _PINNED is not None and not check_disk:return _PINNED
    path=pathlib.Path(__file__).resolve().parent.parent/"inert_table.py"
    try:
        if path.is_symlink():raise ValueError("Pinned dependency must be literal.")
        with path.open("rb") as f:raw=f.read(PINNED_BYTES+1)
    except OSError:raise ValueError("Pinned dependency unavailable.") from None
    if len(raw)!=PINNED_BYTES or hashlib.sha256(raw).hexdigest()!=PINNED_SHA:
        raise ValueError("Pinned dependency mismatch.")
    if _PINNED is None:
        module=types.ModuleType("_pocket_l14_exact_pinned")
        module.__file__=str(path)
        exec(compile(raw,str(path),"exec"),module.__dict__)
        _PINNED=module
    return _PINNED

def encode(value):
    return json.dumps(value,ensure_ascii=True,allow_nan=False,sort_keys=True,separators=(",",":")).encode("ascii")

def _integer(x,lo,hi):
    if type(x) is not int or not lo<=x<=hi:raise ValueError("Invalid integer.")
    return x

def _digest(x):
    if type(x) is not str or not HEX.fullmatch(x):raise ValueError("Invalid digest.")
    return bytes.fromhex(x)

def _u(n):
    return n.to_bytes(8,"big")

def _frame(b):
    return _u(len(b))+b

def _h(tag,*parts):
    return hashlib.sha256(DOMAIN+tag+b"\0"+b"".join(parts)).digest()

def _header(columns,header_line):
    return _h(b"header",_u(columns),_frame(header_line))

def _leaf(hd,n,i,row_line):
    return _h(b"leaf",hd,_u(n),_u(i),_frame(row_line))

def _parent(level,index,left,right=None):
    if right is None:return _h(b"odd",_u(level),_u(index),left)
    return _h(b"pair",_u(level),_u(index),left,right)

def _root(hd,n,c,tree):
    return _h(b"root",hd,_u(n),_u(c),tree)

def _empty(hd):
    return _h(b"empty",hd,_u(0))

def _prepare(bundle):
    p=_dependency(check_disk=True);p._keys(bundle,{"transport","manifest"})
    # Decode fully and independently regenerate original canonical table/transport.
    # Do not publish raw decoded data, even in commitment or proof output.
    p.decode(bundle["transport"],bundle["manifest"])
    if len(encode(bundle))>MAX_INPUT_BYTES:raise ValueError("Bundle byte cap.")
    n,c=bundle["manifest"]["rows"],bundle["manifest"]["columns"]
    lines=bundle["transport"][:-1].split("\n")
    hd=_header(c,(lines[0]+"\n").encode("ascii"))
    levels=[[_leaf(hd,n,i,(row+"\n").encode("ascii")) for i,row in enumerate(lines[1:])]]
    if len(levels[0])!=n:raise ValueError("Pinned bundle shape mismatch.")
    while len(levels[-1])>1:
        v=levels[-1];level=len(levels)
        levels.append([_parent(level,i//2,v[i],v[i+1] if i+1<len(v) else None) for i in range(0,len(v),2)])
    tree=levels[-1][0] if n else _empty(hd)
    return n,c,hd,levels,_root(hd,n,c,tree)

def _range(n,start,end):
    _integer(start,0,n);_integer(end,0,n)
    if (n==0 and (start!=0 or end!=0)) or (n>0 and not start<end):
        raise ValueError("Invalid contiguous range.")

def _frontier(n,start,end):
    width=n;known=set(range(start,end));level=0;coords=[]
    while width>1:
        parents={i//2 for i in known}
        for parent in sorted(parents):
            left,right=2*parent,2*parent+1
            for child in (left,right):
                if child<width and child not in known:coords.append((level,child))
        known=parents;width=(width+1)//2;level+=1
    if len(coords)>MAX_SIBLINGS:raise ValueError("Sibling budget.")
    return sorted(coords)

def commit(bundle):
    """Return content commitment metadata, no raw tokens."""
    n,c,hd,_,root=_prepare(bundle)
    return dict(schema="l14-range-commitment-v1",root_sha256=root.hex(),header_sha256=hd.hex(),row_count=n,columns=c)

def prove(bundle,start,end):
    """Hash-only canonical minimal frontier for one contiguous range."""
    n,c,hd,levels,root=_prepare(bundle);_range(n,start,end)
    siblings=[dict(level=l,index=i,sha256=levels[l][i].hex()) for l,i in _frontier(n,start,end)]
    return dict(schema="l14-range-proof-v1",root_sha256=root.hex(),header_sha256=hd.hex(),
                row_count=n,columns=c,start=start,end=end,siblings=siblings)

def _validated_token_line(p,tokens,c,*,header=False):
    if type(tokens) is not list or len(tokens)!=c:raise ValueError("Invalid token row shape.")
    vals=[]
    for token in tokens:
        if type(token) is not str or len(token)>p.MAX_TEXT_BYTES*8+32:
            raise ValueError("Invalid token.")
        vals.append(p._untoken(token))
    if header and (any(type(v) is not str for v in vals) or len(set(vals))!=c):
        raise ValueError("Invalid header tokens.")
    return (",".join(tokens)+"\n").encode("ascii")

def verify(proof,expected_root,header_tokens,selected_rows):
    """Verify caller-supplied exact token rows against caller-pinned root."""
    p=_dependency(check_disk=True);p._keys(proof,PROOF_FIELDS)
    if proof["schema"]!="l14-range-proof-v1":raise ValueError("Invalid proof schema.")
    expected=_digest(expected_root)
    if _digest(proof["root_sha256"])!=expected:raise ValueError("Pinned root mismatch.")
    n=_integer(proof["row_count"],0,p.MAX_ROWS);c=_integer(proof["columns"],1,p.MAX_COLUMNS)
    start,end=proof["start"],proof["end"];_range(n,start,end)
    if type(selected_rows) is not list or len(selected_rows)!=end-start:
        raise ValueError("Selected row count mismatch.")
    coords=_frontier(n,start,end);siblings=proof["siblings"]
    if type(siblings) is not list or len(siblings)!=len(coords) or len(siblings)>MAX_SIBLINGS:
        raise ValueError("Invalid sibling frontier.")
    supplied={}
    for record,coord in zip(siblings,coords):
        p._keys(record,{"level","index","sha256"})
        l,i=record["level"],record["index"]
        if type(l) is not int or type(i) is not int or (l,i)!=coord:
            raise ValueError("Noncanonical sibling coordinates.")
        supplied[coord]=_digest(record["sha256"])
    hd_line=_validated_token_line(p,header_tokens,c,header=True)
    hd=_header(c,hd_line)
    if hd!=_digest(proof["header_sha256"]):raise ValueError("Header mismatch.")
    # Header and supplied rows must be canonical L14 tokens. All hidden rows
    # remain solely digests. Verifier does not decode or activate spreadsheets.
    size=len(hd_line);known={}
    for i,toks in enumerate(selected_rows,start):
        row=_validated_token_line(p,toks,c);size+=len(row)
        if size>p.MAX_TRANSPORT_BYTES:raise ValueError("Selected transport cap.")
        known[i]=_leaf(hd,n,i,row)
    # The public API budget bounds actual proof + tokens independently.
    if len(encode(dict(proof=proof,expected_root=expected_root,header_tokens=header_tokens,selected_rows=selected_rows)))>MAX_INPUT_BYTES:
        raise ValueError("Verifier input cap.")
    if n==0:tree=_empty(hd)
    else:
        width=n;level=0
        while width>1:
            parents={i//2 for i in known};next_level={}
            for j in sorted(parents):
                def child(i):
                    if i in known:return known[i]
                    return supplied[level,i]
                i=2*j;left=child(i);right=child(i+1) if i+1<width else None
                next_level[j]=_parent(level+1,j,left,right)
            known=next_level;width=(width+1)//2;level+=1
        if set(known)!={0}:raise ValueError("Root reconstruction failure.")
        tree=known[0]
    if _root(hd,n,c,tree)!=expected:raise ValueError("Range does not match pinned root.")
    return dict(schema="l14-range-verification-v1",verified=True,root_sha256=expected_root,start=start,end=end,membership_rows=end-start)

def main():
    try:
        if len(sys.argv)!=1:raise ValueError("Unexpected args.")
        p=_dependency(check_disk=True);raw=sys.stdin.buffer.read(MAX_INPUT_BYTES+1)
        if len(raw)>MAX_INPUT_BYTES:raise ValueError("Input cap.")
        req=p._parse(raw)
        if type(req) is not dict:raise ValueError("Invalid request.")
        op=req.get("operation")
        if op=="commit":
            p._keys(req,{"operation","bundle"});out=commit(req["bundle"])
        elif op=="prove":
            p._keys(req,{"operation","bundle","start","end"});out=prove(req["bundle"],req["start"],req["end"])
        elif op=="verify":
            p._keys(req,{"operation","proof","expected_root","header_tokens","selected_rows"})
            out=verify(req["proof"],req["expected_root"],req["header_tokens"],req["selected_rows"])
        else:raise ValueError("Invalid operation.")
        sys.stdout.buffer.write(encode(out)+b"\n");return 0
    except (ValueError,TypeError,KeyError,OverflowError,RecursionError):
        sys.stderr.write('{"error":{"code":"INVALID_INPUT"}}\n');return 2
if __name__=="__main__":raise SystemExit(main())
