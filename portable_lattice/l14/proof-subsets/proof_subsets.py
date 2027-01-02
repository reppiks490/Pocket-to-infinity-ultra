"""Derive intersection and left-minus-right membership proofs using verified parents only."""
import bisect
import hashlib
import json
from pathlib import Path
import re
import sys
import types
ROOT=Path(__file__).resolve().parents[3]
PINS=(
('portable_lattice/l14/proof-union/proof_union.py',7704,'7294c070bfcc9fafb4c08d25f3d4bcc3e82e7e5cb33b773dbf4becfd5d03bd74'),
('portable_lattice/l14/multi-range-proof/multi_range.py',7075,'95fa929a0c64867fbe11ec35fd4ad1eeb345ffd253e1c43c950b64c4ac267181'),
('portable_lattice/l14/range-proof/range_proof.py',9284,'aa6fd0b080ced116b0ab4888ba92546d1581566d9eaf326be8e339f90697b114'),
('portable_lattice/l14/inert_table.py',6389,'fcd500019cc63038ee7e2fde271a13311c788003423bee36e03b8b823dc91c2a'))
MAX_WIRE=1048576
MAX_OUTPUT=1048576
MAX_RANGES=16
MAX_SIBLINGS=320
MAX_ROWS=1000
DOMAIN=b'L14-RANGE-v1\0'
ERROR=b'{"error":{"code":"INVALID_INPUT","message":"Expected two verified pinned-root proofs."}}\n'
def check(v):
    if not v:raise ValueError('invalid proof subsets request')
def exact(v,keys):check(type(v) is dict and set(v)==set(keys))
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def digest(v):return hashlib.sha256(canon(v)).hexdigest()
def hex_digest(v):check(type(v) is str and re.fullmatch('[0-9a-f]{64}',v) is not None);return bytes.fromhex(v)
def _load():
    saved=[]
    for rel,size,pin in PINS:
        p=ROOT/rel
        with p.open('rb') as f:b=f.read(size+1)
        check(len(b)==size and hashlib.sha256(b).hexdigest()==pin);saved.append((p,b))
    # All literal source bytes preflighted before fixed C activation.
    # C/B/A each independently verify nested fixed source bytes before use.
    p,b=saved[0];m=types.ModuleType('_lattice_l14_subsets_reviewed_union');m.__file__=str(p)
    exec(compile(b,str(p),'exec',dont_inherit=True),m.__dict__);return m
try:C=_load()
except (ValueError,OSError,ImportError,SyntaxError):sys.stderr.buffer.write(ERROR);raise SystemExit(2)

def u(n):return n.to_bytes(8,'big')
def frame(b):return u(len(b))+b
def h(tag,*parts):return hashlib.sha256(DOMAIN+tag+b'\0'+b''.join(parts)).digest()
def line(tokens):return (','.join(tokens)+'\n').encode('ascii')
def header(c,header_tokens):return h(b'header',u(c),frame(line(header_tokens)))
def leaf(hd,n,i,row):return h(b'leaf',hd,u(n),u(i),frame(line(row)))
def parent(level,i,left,right=None):
    return h(b'odd',u(level),u(i),left) if right is None else h(b'pair',u(level),u(i),left,right)
def root(hd,n,c,tree):return h(b'root',hd,u(n),u(c),tree)
def empty(hd):return h(b'empty',hd,u(0))
def put(nodes,k,v):
    check(k not in nodes or nodes[k]==v);nodes[k]=v
def coalesce(indices):
    rs=[]
    for i in sorted(indices):
        if rs and rs[-1]['end']==i:rs[-1]['end']=i+1
        else:rs.append(dict(start=i,end=i+1))
    check(len(rs)<=MAX_RANGES);return rs
def coordinates(n,indices):
    # Independently recurse over the implicit tree's covered index regions.
    # Stop at maximal disjoint hidden siblings, never synthesize a leaf.
    if not indices:return []
    check(n>0);ordered=sorted(indices);widths=[n]
    while widths[-1]>1:widths.append((widths[-1]+1)//2)
    frontier=[]
    def walk(level,i):
        lo=i*(1<<level);hi=min(n,(i+1)*(1<<level))
        j=bisect.bisect_left(ordered,lo)
        if j==len(ordered) or ordered[j]>=hi:frontier.append((level,i));return
        if level:
            walk(level-1,i*2)
            if i*2+1<widths[level-1]:walk(level-1,i*2+1)
    walk(len(widths)-1,0)
    check(len(frontier)<=MAX_SIBLINGS)
    return sorted(frontier)
def parent_nodes(proof,tokens,hd,n,c,expected):
    # Caller proof was already checked by actual B. Independently reconstruct
    # its entire known-node set from exact selected leaf tokens and siblings.
    indices=sorted(tokens);nodes={}
    check(coordinates(n,indices)==[(s['level'],s['index']) for s in proof['siblings']])
    for i,row in tokens.items():put(nodes,(0,i),leaf(hd,n,i,row))
    for s in proof['siblings']:put(nodes,(s['level'],s['index']),hex_digest(s['sha256']))
    if not n:
        check(not nodes and root(hd,n,c,empty(hd))==expected);return nodes
    known=set(indices);width=n;level=0
    while width>1:
        next_known={i//2 for i in known}
        for i in next_known:
            l=nodes.get((level,2*i));r=nodes.get((level,2*i+1)) if 2*i+1<width else None
            check(l is not None and (2*i+1>=width or r is not None))
            put(nodes,(level+1,i),parent(level+1,i,l,r))
        known=next_known;width=(width+1)//2;level+=1
    check((level,0) in nodes and root(hd,n,c,nodes[level,0])==expected)
    return nodes
def new_proof(indices,known,n,c,hd,expected):
    rs=coalesce(indices);siblings=[]
    for l,i in coordinates(n,indices):
        v=known.get((l,i));check(v is not None)
        siblings.append(dict(level=l,index=i,sha256=v.hex()))
    return dict(schema='l14-multi-range-proof-v1',root_sha256=expected.hex(),header_sha256=hd.hex(),row_count=n,columns=c,ranges=rs,siblings=siblings)
def subset(indices,tokens,known,n,c,hd,expected,hdr,b):
    ordered=sorted(indices);rs=coalesce(ordered)
    check(all(i in tokens for i in ordered))
    if not ordered and n:
        return dict(status='empty_subset_withheld',membership_rows=0,ranges=[],proof=None,proof_sha256=None,verification=None,verification_sha256=None)
    proof=new_proof(ordered,known,n,c,hd,expected)
    vv=b.verify(proof,expected.hex(),hdr,[tokens[i] for i in ordered])
    check(vv['verified'] is True and vv['membership_rows']==len(ordered) and vv['ranges']==rs)
    # Reconstruct root independently again for the exact derived frontier.
    parent_nodes(proof,{i:tokens[i] for i in ordered},hd,n,c,expected)
    return dict(status='verified',membership_rows=len(ordered),ranges=rs,proof=proof,proof_sha256=digest(proof),verification=vv,verification_sha256=digest(vv))
def audit(q):
    exact(q,('expected_root','header_tokens','left','right','union_sha256'))
    expected=hex_digest(q['expected_root']);hex_digest(q['union_sha256']);hdr=q['header_tokens']
    b=C._dependency(check_disk=True);parents=[]
    for side in ('left','right'):
        child=q[side];exact(child,('proof','selected_rows'));p=child['proof'];rows=child['selected_rows']
        # Actual original B verification independently checks both parents.
        vv=b.verify(p,q['expected_root'],hdr,rows)
        check(vv['verified'] is True and vv['root_sha256']==q['expected_root'])
        indices=[i for r in p['ranges'] for i in range(r['start'],r['end'])]
        check(len(indices)==len(rows) and len(indices)==len(set(indices))==vv['membership_rows'])
        parents.append((p,dict(zip(indices,rows)),vv))
    l,lt,lv=parents[0];r,rt,rv=parents[1]
    for k in ('row_count','columns','header_sha256','root_sha256'):check(type(l[k]) is type(r[k]) and l[k]==r[k])
    n,c=l['row_count'],l['columns'];check(0<=n<=MAX_ROWS)
    hd=header(c,hdr);check(hd==hex_digest(l['header_sha256']))
    ln=parent_nodes(l,lt,hd,n,c,expected);rn=parent_nodes(r,rt,hd,n,c,expected)
    overlap=set(lt)&set(rt);union=set(lt)|set(rt);difference=set(lt)-set(rt)
    check(all(lt[i]==rt[i] for i in overlap))
    known=dict(ln)
    for k,v in rn.items():put(known,k,v)
    tokens={**lt,**rt}
    # Actual fixed C recomputes union from the independently verified parents.
    c_req={k:v for k,v in q.items() if k!='union_sha256'}
    actual=C.reconcile(c_req);check(digest(actual)==q['union_sha256'])
    check(len(union)==len(lt)+len(rt)-len(overlap) and len(lt)==len(overlap)+len(difference))
    check(actual['counts']['left_membership_rows']==len(lt) and actual['counts']['right_membership_rows']==len(rt) and actual['counts']['union_membership_rows']==len(union) and actual['counts']['overlapping_membership_rows']==len(overlap))
    check(actual['parent_receipts']==dict(left_proof_sha256=digest(l),left_verification_sha256=digest(lv),right_proof_sha256=digest(r),right_verification_sha256=digest(rv)))
    union_proof=new_proof(union,known,n,c,hd,expected);check(union_proof==actual['union_proof'])
    uv=b.verify(union_proof,expected.hex(),hdr,[tokens[i] for i in sorted(union)])
    check(uv==actual['union_verification'] and uv['verified'] is True and digest(uv)==actual['union_verification_sha256'] and digest(union_proof)==actual['union_proof_sha256'])
    # Exact constrained proof subsets. No hidden table data or original A/B
    # full bundle/prove operation used. Drop selected leaves to hashes only.
    intersection=subset(overlap,tokens,known,n,c,hd,expected,hdr,b)
    left_minus_right=subset(difference,tokens,known,n,c,hd,expected,hdr,b)
    result=dict(schema='l14-proof-subsets-v1',scope='Exact ordinal intersection and left-minus-right of two verified membership sets relative to their supplied root. No hidden rows, token output, authenticity or confidentiality claim.',
        input_sha256=digest(q),expected_root=expected.hex(),header_sha256=hd.hex(),row_count=n,columns=c,union_sha256=digest(actual),
        parent_receipts=actual['parent_receipts'],union_proof_sha256=digest(union_proof),union_verification_sha256=digest(uv),
        counts=dict(left=len(lt),right=len(rt),union=len(union),intersection=len(overlap),left_minus_right=len(difference)),
        intersection=intersection,left_minus_right=left_minus_right)
    check(len(canon(result))+1<=MAX_OUTPUT);return result
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_WIRE+1);check(len(raw)<=MAX_WIRE)
        b=C._dependency(check_disk=True);a=b._dependency(check_disk=True);p=a._dependency(check_disk=True)
        q=p._parse(raw);result=audit(q)
    except (ValueError,TypeError,KeyError,UnicodeError,OverflowError,RecursionError):sys.stderr.buffer.write(ERROR);return 2
    sys.stdout.buffer.write(canon(result)+b'\n');return 0
if __name__=='__main__':raise SystemExit(main())
