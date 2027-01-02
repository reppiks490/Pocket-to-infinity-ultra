"""Synthetic same-root observed schema under independent custody coverage."""
import base64,hashlib,json,re,sys
from pathlib import Path
from types import ModuleType
ROOT=Path(__file__).resolve().parents[3]
PINS=(('portable_lattice/l16/multi-window-seam-custody/window_custody.py', 11582, '8bb64f411ddeb70ecebf8188fe5827a88eb7c5451fdeeb173775a116e1378721'), ('portable_lattice/l16/partition-seam-audit/partition_seam.py', 9624, '35e39a1fc3d0d73d214aaf78e352de6003844ba5d6bb529c0e47555d7b6e6962'), ('portable_lattice/l16/cross-root-byte-concordance/cross_root_concordance.py', 10467, '5be1ae23823365696301a9e1067f2de6ef8f5671abee629421ce987ccfc44c92'), ('portable_lattice/l16/byte-range-cover/byte_range_cover.py', 11509, '5f0790d37daf89369a9bd1aefe2c0532711ba4a4cdac26d6983e9115e3c3d8b7'), ('portable_lattice/l16/physical-line-proof/physical_proof.py', 11216, '1817d508bbb95de10e315d2b0095fd7b85f63ff15a657f85fe31098e5d1c8f84'), ('portable_lattice/l16/checkpoint-consensus/checkpoint_consensus.py', 11117, '1e8cada1780367cd7fd471ceaeb02090ad3e5a3484aaea2c3601ce4691ab49a7'), ('portable_lattice/l16/stream-resume/stream_resume.py', 9453, '88e3b9738787dd3783e1f3c6ef8b241e8bf662b90a8def5d500ccca0ed2c15a0'), ('portable_lattice/l16/chunk-stream/stream_quarantine.py', 6403, '9ff18bcfa6cbbc21635a06cb04b23c9db17de11fc3363837a3194747ebbc7c0d'), ('portable_lattice/l16/quarantine.py', 4694, '7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0'), ('portable_lattice/l01/schema_drift.py', 6188, 'ca63076b3b09a6a0e0fe85d10c600b98fdab8ab2a2e96d3d9003de3be02bd4a9'))
MAX_INPUT=4*1024*1024
MAX_SOURCE=256*1024
MAX_LINES=256
MAX_ROWS=128
STATES=('absent','null','boolean','integer','real','string')
class PinError(ValueError):pass
def require(v):
    if not v:raise ValueError("INVALID_COVERED_SCHEMA")
def exact(v,keys):require(type(v) is dict and set(v)==set(keys))
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(v):return hashlib.sha256(v).hexdigest()
def digest(v):return sha(canon(v))
def valid_hash(v):return type(v) is str and re.fullmatch('[0-9a-f]{64}',v) is not None
def pairs(p):
    q={}
    for k,v in p:require(k not in q);q[k]=v
    return q
def number(s):
    require(len(s)<=12 and s!='-0');return int(s)
def bad(_):raise ValueError("INVALID_COVERED_SCHEMA")
def load():
    buf=[]
    for path,n,h in PINS:
        p=ROOT/path
        if p.is_symlink():raise PinError()
        try:
            with p.open('rb') as src:b=src.read(n+1)
        except OSError:raise PinError() from None
        if len(b)!=n or sha(b)!=h:raise PinError()
        buf.append((p,b))
    def module(i,name):
        p,b=buf[i];m=ModuleType(name);m.__file__=str(p);exec(compile(b,str(p),'exec',dont_inherit=True),m.__dict__);return m
    return module(0,'_exact_j'),module(8,'_exact_quarantine'),module(9,'_exact_l01')
def side(w,J,Q,names):
    exact(w,('request','receipt_sha256'));q=w['request'];expected=w['receipt_sha256'];require(valid_hash(expected))
    # Bound the outer literal whole-span request and each disclosed header
    # before invoking the original bounded J. J still validates every shape.
    ex=q['expected_range'];require(type(ex['start_offset']) is int and ex['start_offset']==0)
    total=ex['end_offset_exclusive'];require(type(total) is int and 0<total<=MAX_SOURCE)
    require(type(q['windows']) is list and 2<=len(q['windows'])<=4)
    for win in q['windows']:
        parts=win['seam_request']['partitions'];require(type(parts) is list and 1<=len(parts)<=4)
        for part in parts:
            d=part['disclosure']
            if d is None:continue
            p=d['cover_request']['physical_request']['proof'];require(type(p['total_bytes']) is int and p['total_bytes']==total and type(p['counts']['lines']) is int and 0<p['counts']['lines']<=MAX_LINES)
    # Actual fixed J independently qualifies all H/F/E/D receipts.
    r=J.audit(q);require(digest(r)==expected and r['request_sha256']==digest(q))
    require(r['schema']=='pocket.lattice.l16.multi_window_seam_custody.v1')
    require(r['expected_start_offset']==0 and 0<r['expected_end_offset_exclusive']<=MAX_SOURCE)
    total=r['expected_end_offset_exclusive'];root=r['root_sha256'];header=None;lines={};clips={};known=0
    for win in q['windows']:
        for part in win['seam_request']['partitions']:
            d=part['disclosure']
            if d is None:continue
            z=part['range'];lo,hi=z['start_offset'],z['end_offset_exclusive'];p=d['cover_request']['physical_request'];proof=p['proof']
            h=(proof['source_sha256'],proof['total_bytes'],proof['counts'])
            require(h[1]==total and h[2]['lines']<=MAX_LINES and p['expected_root']==root)
            if header is None:header=h
            require(header==h)
            raw_by={x['line']:x['base64'] for x in p['selected_raw_lines']}
            for m in proof['selected_lines']:
                i=m['line'];raw=base64.b64decode(raw_by[i],validate=True);a=m['offset'];b=a+m['length']
                require(base64.b64encode(raw).decode()==raw_by[i] and len(raw)==b-a and sha(raw)==m['sha256'])
                v=(a,b,m,raw)
                if i in lines:require(lines[i]==v)
                else:lines[i]=v
                x,y=max(lo,a),min(hi,b)
                if x<y:clips.setdefault(i,[]).append((x,y));known+=y-x
    require(header is not None and known==r['covered_bytes'])
    J.global_geometry(lines,header)
    result=dict(covered_bytes=known,within_window_unverified_bytes=r['within_window_unverified_bytes'],undeclared_gap_bytes=r['undeclared_gap_bytes'],fully_covered_accepted=0,fully_covered_rejected=0,partially_covered_lines=0,disclosed_zero_covered_lines=0,undisclosed_lines=header[2]['lines']-len(lines))
    rows=[];complete=set()
    for i,(a,b,m,raw) in sorted(lines.items()):
        spans=sorted(clips.get(i,[]));cursor=a;n=0
        for x,y in spans:require(cursor<=x<y<=b);cursor=y;n+=y-x
        if n==b-a:
            complete.add(i)
            if m['status']=='accepted':
                row=Q._parse(raw);rows.append({f'f{k}':row[v] for k,v in enumerate(names) if v in row})
                result['fully_covered_accepted']+=1
            else:result['fully_covered_rejected']+=1
        elif n:result['partially_covered_lines']+=1
        else:result['disclosed_zero_covered_lines']+=1
    require(len(rows)<=MAX_ROWS)
    require(sum(result[k] for k in ('fully_covered_accepted','fully_covered_rejected','partially_covered_lines','disclosed_zero_covered_lines','undisclosed_lines'))==header[2]['lines'])
    require(known+result['within_window_unverified_bytes']+result['undeclared_gap_bytes']==total)
    return root,header,lines,result,rows,complete
def counts(rows,key):
    c=dict.fromkeys(STATES,0)
    for row in rows:
        t='absent' if key not in row else {type(None):'null',bool:'boolean',int:'integer',float:'real',str:'string'}[type(row[key])]
        c[t]+=1
    return c
def checked_snapshot(c,n):
    return dict(absent=c['absent'],present=n-c['absent'],null=c['null'],required_observed=(not c['absent']) if n else None,types={k:c[k] for k in STATES[2:] if c[k]})
def audit(v):
    exact(v,('left','right','fields'));require(len(canon(v))<=MAX_INPUT)
    names=v['fields'];require(type(names) is list and 1<=len(names)<=8)
    for s in names:require(type(s) is str and len(s.encode('utf-8','strict'))<=128)
    require(len(set(names))==len(names))
    J,Q,L=load()
    l,h,ls,lr,lb,lc=side(v['left'],J,Q,names);r,j,rs,rr,rb,rc=side(v['right'],J,Q,names)
    require(l==r and h==j)
    union=dict(ls)
    for i,item in rs.items():
        if i in union:require(union[i]==item)
        union[i]=item
    J.global_geometry(union,h)
    # Actual original L01 uses typed selected fields renamed to neutral ordinals.
    observed=L.compare(lb,rb);n,m=len(lb),len(rb)
    require(observed['rows_before']==n and observed['rows_after']==m and observed['comparison_available']==bool(n and m))
    lookup={f['field']:f for f in observed['fields']};out=[];expected=set()
    for k in range(len(names)):
        key=f'f{k}';a,b=counts(lb,key),counts(rb,key)
        x,y=checked_snapshot(a,n),checked_snapshot(b,m)
        row=lookup.get(key)
        if x['present'] or y['present']:
            expected.add(key);require(row is not None and row['before']==x and row['after']==y)
            delta={i:row[i] for i in ('presence_change','types_added','types_removed','absent_rate_change','null_rate_change')}
            def rate_change(k):
                if not n or not m:return 'uncomparable_empty_snapshot'
                d=b[k]*n-a[k]*m
                return 'increased' if d>0 else 'decreased' if d<0 else 'unchanged'
            def activity(z):return {t for t in STATES[2:] if z[t]}
            independent=dict(presence_change=('uncomparable_empty_snapshot' if not n or not m else 'introduced' if not x['present'] else 'removed' if not y['present'] else 'observed_on_both_sides'),
                types_added=sorted(activity(b)-activity(a)) if n and m else [],types_removed=sorted(activity(a)-activity(b)) if n and m else [],
                absent_rate_change=rate_change('absent'),null_rate_change=rate_change('null'))
            require(delta==independent)
        else:
            require(row is None);delta=None
        out.append(dict(field_ordinal=k+1,left=a,right=b,observed_changes=delta))
    require(set(lookup)==expected)
    return dict(schema='pocket.lattice.l16.window_covered_schema.v1',scope='Synthetic same committed root, independently verified own clips only. Observed coverage-conditioned schema, not source drift, authenticity or recovery.',
      request_sha256=digest(v),root_sha256=l,left_receipt_sha256=v['left']['receipt_sha256'],right_receipt_sha256=v['right']['receipt_sha256'],
      observed_schema_receipt_sha256=digest(observed),committed_line_count=h[2]['lines'],committed_accepted_count=h[2]['accepted'],committed_rejected_count=h[2]['rejected'],
      left=lr,right=rr,fully_covered_lines_shared=len(lc&rc),fully_covered_lines_left_only=len(lc-rc),fully_covered_lines_right_only=len(rc-lc),comparison_available=bool(n and m),fields=out,
      source_truth_verified=False,hidden_bytes_recovered=False,source_schema_drift_established=False,raw_payload_emitted=False)
def main():
    try:
        require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        v=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=pairs,parse_int=number,parse_float=bad,parse_constant=bad)
        b=canon(audit(v))+b'\n';require(len(b)<=65536);sys.stdout.buffer.write(b);return 0
    except PinError:
        print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,OverflowError,RecursionError,OSError):
        print('{"error":"INVALID_COVERED_SCHEMA"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
