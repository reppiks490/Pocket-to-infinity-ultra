"""Compare only explicitly paired rows selected by two different verified roots."""
import base64
import binascii
import collections
import hashlib
import json
import math
from pathlib import Path
import re
import sys
import types

ROOT=Path(__file__).resolve().parents[3]
PINS=(
('portable_lattice/l14/multi-range-proof/multi_range.py', 7075, '95fa929a0c64867fbe11ec35fd4ad1eeb345ffd253e1c43c950b64c4ac267181'),
('portable_lattice/l14/range-proof/range_proof.py', 9284, 'aa6fd0b080ced116b0ab4888ba92546d1581566d9eaf326be8e339f90697b114'),
('portable_lattice/l14/inert_table.py', 6389, 'fcd500019cc63038ee7e2fde271a13311c788003423bee36e03b8b823dc91c2a'),
)
ERROR=b'{"error":{"code":"INVALID_INPUT","message":"Expected bounded exact cross-root selected-row pairing."}}\n'
MAX_WIRE=1048576
MAX_OUTPUT=1048576
MAX_PAIRS=128
KINDS={type(None):'null',bool:'boolean',int:'integer',float:'real',str:'string'}
def check(v):
    if not v:raise ValueError('invalid selected row comparison')
def exact(v,ks):check(type(v) is dict and set(v)==set(ks))
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':')).encode('ascii')
def digest(v):return hashlib.sha256(canon(v)).hexdigest()
def is_digest(x):return type(x) is str and re.fullmatch('[0-9a-f]{64}',x) is not None
def load():
    held=[]
    for rel,size,pin in PINS:
        p=ROOT/rel
        with p.open('rb') as f:b=f.read(size+1)
        check(len(b)==size and hashlib.sha256(b).hexdigest()==pin);held.append((p,b))
    # Entire literal closure is preflighted before B activation; nested B/A
    # loaders independently recheck exact source bytes before compilation.
    p,b=held[0];m=types.ModuleType('_lattice_l14_e_reviewed_multi');m.__file__=str(p)
    exec(compile(b,str(p),'exec',dont_inherit=True),m.__dict__);return m
try:B=load()
except (ValueError,OSError,ImportError,SyntaxError):sys.stderr.buffer.write(ERROR);raise SystemExit(2)
def kind(token):
    # Independent canonical inert scalar decode, not spreadsheet evaluation.
    # Actual B verifies the complete original grammar before this comparison.
    check(type(token) is str and len(token)<=2048*8+32 and re.fullmatch(r'L14_[A-Za-z0-9_-]+',token) is not None)
    x=token[4:];raw=base64.b64decode(x+'='*(-len(x)%4),altchars=b'-_',validate=True)
    v=json.loads(raw.decode('utf-8','strict'));k=KINDS.get(type(v));check(k is not None)
    if type(v) is str:check(len(v.encode('utf-8','strict'))<=2048)
    if type(v) is int:check(v.bit_length()<=1024)
    if type(v) is float:check(math.isfinite(v))
    check(raw==canon(v) and token=='L14_'+base64.urlsafe_b64encode(raw).decode('ascii').rstrip('='))
    return k
def verified(side):
    exact(side,('request','receipt_sha256'));check(is_digest(side['receipt_sha256']))
    r=side['request'];exact(r,('proof','expected_root','header_tokens','selected_rows'))
    # B is authoritative for exact Merkle membership. No full bundle input.
    v=B.verify(r['proof'],r['expected_root'],r['header_tokens'],r['selected_rows'])
    check(v['verified'] is True and digest(v)==side['receipt_sha256'] and v['root_sha256']==r['expected_root'])
    # Independent ranges/selected row association after actual verification.
    ids=[]
    for z in r['proof']['ranges']:
        exact(z,('start','end'));lo,hi=z['start'],z['end']
        check(type(lo) is int and type(hi) is int and 0<=lo<hi<=r['proof']['row_count'])
        ids.extend(range(lo,hi))
    check(1<=len(ids)<=MAX_PAIRS and len(ids)==len(set(ids))==len(r['selected_rows'])==v['membership_rows'])
    check(v['ranges']==r['proof']['ranges'])
    return r,v,dict(zip(ids,r['selected_rows']))
def audit(q):
    exact(q,('left','right','pairs'))
    # Independently verified, explicitly different root commitments.
    left,lv,lmap=verified(q['left']);right,rv,rmap=verified(q['right'])
    check(left['expected_root']!=right['expected_root'])
    check(left['header_tokens']==right['header_tokens'] and left['proof']['header_sha256']==right['proof']['header_sha256'])
    columns=left['proof']['columns'];check(columns==right['proof']['columns']==len(left['header_tokens']))
    raw=q['pairs'];check(type(raw) is list and 1<=len(raw)<=MAX_PAIRS and len(raw)==len(lmap)==len(rmap))
    pairs=[];ls=set();rs=set()
    for z in raw:
        exact(z,('left_index','right_index'));a,b=z['left_index'],z['right_index']
        check(type(a) is int and type(b) is int and a in lmap and b in rmap and a not in ls and b not in rs)
        ls.add(a);rs.add(b);pairs.append((a,b))
    check(ls==set(lmap) and rs==set(rmap))
    whole=collections.Counter();transitions=collections.Counter();witnesses=[];unchanged_rows=0
    for a,b in pairs:
        x,y=lmap[a],rmap[b];check(len(x)==len(y)==columns)
        counts=dict(unchanged=0,same_type_changed=0,type_changed=0)
        for v,w in zip(x,y):
            k,j=kind(v),kind(w)
            if v==w:
                check(k==j);counts['unchanged']+=1
            else:
                counts['same_type_changed' if k==j else 'type_changed']+=1
                transitions[k,j]+=1
        equal=x==y;check(equal==(counts['unchanged']==columns));unchanged_rows+=equal
        check(sum(counts.values())==columns)
        whole.update(counts)
        # Content hashes intentionally independent of root/position, unlike
        # Merkle leaves. Pair indices and roots separately bind context.
        witnesses.append(dict(left_index=a,right_index=b,left_content_sha256=digest(x),right_content_sha256=digest(y),unchanged=equal,cell_counts=counts))
    check(sum(whole.values())==len(pairs)*columns and sum(transitions.values())==whole['same_type_changed']+whole['type_changed'])
    result=dict(schema='pocket.lattice.l14.cross_root_comparison.v1',
        scope='Only explicit caller-paired selected token rows verified under different pinned roots. Exact content comparison, not inferred record identity, complete table comparison, confidentiality or authenticity.',
        input_sha256=digest(q),pairs_sha256=digest(raw),left_root_sha256=left['expected_root'],right_root_sha256=right['expected_root'],
        left_receipt_sha256=digest(lv),right_receipt_sha256=digest(rv),header_sha256=left['proof']['header_sha256'],columns=columns,
        left_original_row_count=left['proof']['row_count'],right_original_row_count=right['proof']['row_count'],
        counts=dict(paired_rows=len(pairs),unchanged_rows=unchanged_rows,changed_rows=len(pairs)-unchanged_rows,compared_cells=len(pairs)*columns,
            unchanged_cells=whole['unchanged'],same_type_changed_cells=whole['same_type_changed'],type_changed_cells=whole['type_changed']),
        changed_cell_type_counts=[dict(left_kind=k,right_kind=j,changed_count=n) for (k,j),n in sorted(transitions.items())],
        row_witnesses=witnesses,record_identity_inferred=False,full_table_comparison_performed=False,raw_tokens_disclosed=False)
    check(len(canon(result))+1<=MAX_OUTPUT);return result
def main():
    try:
        if len(sys.argv)!=1:raise ValueError('unexpected args')
        raw=sys.stdin.buffer.read(MAX_WIRE+1);check(len(raw)<=MAX_WIRE)
        p=B._dependency(check_disk=True)._dependency(check_disk=True)
        q=p._parse(raw);r=audit(q)
    except (ValueError,TypeError,KeyError,UnicodeError,RecursionError,OverflowError,binascii.Error):sys.stderr.buffer.write(ERROR);return 2
    sys.stdout.buffer.write(canon(r)+b'\n');return 0
if __name__=='__main__':raise SystemExit(main())
