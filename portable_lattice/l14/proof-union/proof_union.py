"""L14-V3-C — reconcile two verified B proofs without hidden-row source."""
from __future__ import annotations
import hashlib
import json
import pathlib
import sys
import types

INERT_SHA="fcd500019cc63038ee7e2fde271a13311c788003423bee36e03b8b823dc91c2a"
A_SHA="aa6fd0b080ced116b0ab4888ba92546d1581566d9eaf326be8e339f90697b114"
B_SHA="95fa929a0c64867fbe11ec35fd4ad1eeb345ffd253e1c43c950b64c4ac267181"
MAX_INPUT_BYTES=5*1024*1024
MAX_OUTPUT_BYTES=1024*1024
MAX_RANGES=16
_B=None

def _checked(path,size,digest):
    try:
        if path.is_symlink():raise ValueError("Pinned source must be literal.")
        with path.open("rb") as f:raw=f.read(size+1)
    except OSError:raise ValueError("Pinned source unavailable.") from None
    if len(raw)!=size or hashlib.sha256(raw).hexdigest()!=digest:
        raise ValueError("Pinned dependency mismatch.")
    return raw

def _dependency(*,check_disk=False):
    """Preflight three exact literal sources before compiling reviewed B."""
    global _B
    if _B is not None and not check_disk:return _B
    base=pathlib.Path(__file__).resolve().parent.parent
    inert=base/"inert_table.py";a=base/"range-proof"/"range_proof.py";b=base/"multi-range-proof"/"multi_range.py"
    if a.parent.is_symlink() or b.parent.is_symlink():raise ValueError("Pinned directories must be literal.")
    _checked(inert,6389,INERT_SHA);_checked(a,9284,A_SHA);raw=_checked(b,7075,B_SHA)
    if _B is None:
        mod=types.ModuleType("_l14_exact_multi_range_b");mod.__file__=str(b)
        exec(compile(raw,str(b),"exec",dont_inherit=True),mod.__dict__)
        _B=mod
    return _B

def encode(value):
    return json.dumps(value,ensure_ascii=True,sort_keys=True,allow_nan=False,separators=(",",":")).encode("ascii")

def _sha(value):return hashlib.sha256(encode(value)).hexdigest()
def _keys(v,fields):
    if type(v) is not dict or set(v)!=set(fields):raise ValueError("Invalid envelope.")

def _put(nodes,key,value):
    if key in nodes and nodes[key]!=value:
        raise ValueError("Contradictory verified node hashes.")
    nodes[key]=value

def _coalesce(indices):
    result=[]
    for i in sorted(indices):
        if result and result[-1]["end"]==i:result[-1]["end"]=i+1
        else:result.append(dict(start=i,end=i+1))
    if len(result)>MAX_RANGES:raise ValueError("Canonical union range cap.")
    return result

def _known_nodes(b,a,p,proof,header,selected_rows):
    """Reconstruct only nodes derivable from a separately verified B proof."""
    n=proof["row_count"];c=proof["columns"];indices=b._ranges(n,proof["ranges"])
    if len(indices)!=len(selected_rows):raise ValueError("Selected row count mismatch.")
    hd=a._header(c,a._validated_token_line(p,header,c,header=True))
    if hd!=a._digest(proof["header_sha256"]):raise ValueError("Header mismatch.")
    nodes={};tokens={}
    for i,row in zip(indices,selected_rows):
        # Canonical ASCII leaf token bytes and exact absolute row indices.
        line=a._validated_token_line(p,row,c)
        _put(nodes,(0,i),a._leaf(hd,n,i,line))
        tokens[i]=list(row)
    for s in proof["siblings"]:
        _put(nodes,(s["level"],s["index"]),a._digest(s["sha256"]))
    # Reproduce ancestor hashes along selected paths only, never synthesize
    # a missing sibling, duplicate odd leaf, or inspect a source table.
    width=n;level=0;known=set(indices)
    while width>1:
        parents={i//2 for i in known}
        for j in sorted(parents):
            i=j*2;left=nodes.get((level,i));right=nodes.get((level,i+1)) if i+1<width else None
            if left is None or (i+1<width and right is None):
                raise ValueError("Underived node.")
            _put(nodes,(level+1,j),a._parent(level+1,j,left,right))
        known=parents;width=(width+1)//2;level+=1
    tree=nodes.get((level,0)) if n else a._empty(hd)
    if tree is None or a._root(hd,n,c,tree)!=a._digest(proof["root_sha256"]):
        raise ValueError("Parent node derivation mismatch.")
    return nodes,tokens

def reconcile(request):
    _keys(request,("expected_root","header_tokens","left","right"))
    if len(encode(request))>MAX_INPUT_BYTES:raise ValueError("Envelope cap.")
    b=_dependency(check_disk=True);a=b._dependency(check_disk=True);p=a._dependency(check_disk=True)
    expected=request["expected_root"];hdr=request["header_tokens"];a._digest(expected)
    parents=[]
    for side in ("left","right"):
        child=request[side];_keys(child,("proof","selected_rows"))
        proof=child["proof"];rows=child["selected_rows"]
        # Actual independently reviewed B verification, not a self-claimed
        # proof or supplied verification receipt.
        v=b.verify(proof,expected,hdr,rows)
        if v["verified"] is not True or v["root_sha256"]!=expected:
            raise ValueError("Parent proof not verified.")
        parents.append((proof,rows,v))
    left,lrows,lv=parents[0];right,rrows,rv=parents[1]
    for k in ("root_sha256","header_sha256","row_count","columns"):
        if type(left[k]) is not type(right[k]) or left[k]!=right[k]:
            raise ValueError("Incompatible verified parents.")
    ln,lt=_known_nodes(b,a,p,left,hdr,lrows);rn,rt=_known_nodes(b,a,p,right,hdr,rrows)
    overlap=set(lt)&set(rt)
    for i in overlap:
        if lt[i]!=rt[i]:raise ValueError("Contradictory overlap token rows.")
    combined=dict(ln)
    for coord,digest in rn.items():_put(combined,coord,digest)
    tokens={**lt,**rt};indices=sorted(tokens);ranges=_coalesce(indices)
    if len(indices)!=len(lt)+len(rt)-len(overlap):raise ValueError("Union count mismatch.")
    n=left["row_count"];c=left["columns"];hd=left["header_sha256"]
    if b._ranges(n,ranges)!=indices:raise ValueError("Union coordinate mismatch.")
    frontier=[]
    for level,i in b._frontier(n,indices):
        node=combined.get((level,i))
        if node is None:raise ValueError("Required union node unavailable.")
        frontier.append(dict(level=level,index=i,sha256=node.hex()))
    proof=dict(schema="l14-multi-range-proof-v1",root_sha256=expected,header_sha256=hd,
               row_count=n,columns=c,ranges=ranges,siblings=frontier)
    verified=b.verify(proof,expected,hdr,[tokens[i] for i in indices])
    if verified["verified"] is not True or verified["membership_rows"]!=len(indices):
        raise ValueError("Union proof not verified.")
    out=dict(schema="l14-proof-union-v1",parent_receipts=dict(
                left_proof_sha256=_sha(left),left_verification_sha256=_sha(lv),
                right_proof_sha256=_sha(right),right_verification_sha256=_sha(rv)),
             counts=dict(left_membership_rows=len(lt),right_membership_rows=len(rt),
                         overlapping_membership_rows=len(overlap),union_membership_rows=len(indices),
                         left_siblings=len(left["siblings"]),right_siblings=len(right["siblings"]),union_siblings=len(frontier)),
             union_proof=proof,union_proof_sha256=_sha(proof),union_verification=verified,union_verification_sha256=_sha(verified))
    if len(encode(out))>MAX_OUTPUT_BYTES:raise ValueError("Output cap.")
    return out

def main():
    try:
        if len(sys.argv)!=1:raise ValueError("Unexpected args.")
        b=_dependency(check_disk=True);p=b._dependency(check_disk=True)._dependency(check_disk=True)
        raw=sys.stdin.buffer.read(MAX_INPUT_BYTES+1)
        if len(raw)>MAX_INPUT_BYTES:raise ValueError("Input cap.")
        req=p._parse(raw)
        sys.stdout.buffer.write(encode(reconcile(req))+b"\n");return 0
    except (ValueError,TypeError,KeyError,OverflowError,RecursionError):
        sys.stderr.write('{"error":{"code":"INVALID_INPUT"}}\n');return 2
if __name__=="__main__":raise SystemExit(main())
