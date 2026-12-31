"""Fixed bounded L05-C complete anchored full-row custody -> L04-C rectangle."""
import base64
import collections
import datetime as dt
import hashlib
import json
import math
from pathlib import Path
import re
import sys
import types

ROOT=Path(__file__).resolve().parents[4]
PINS=(
('portable_lattice/l04/query-rectangle/query_rectangle.py',8746,'71051f17f885ab54e19f342b40c35cc4a03e4ec76462fda78fc469b2d3855d3d'),
('portable_lattice/l04/asof-surface/surface.py',9269,'1efcbdeea5b019387ef8bcda032c694b2d68bdde6e3109267483e61994864315'),
('portable_lattice/l04/bitemporal.py',5147,'aee211baa6714029fd29f1aa7c62335d99ccf89831cbafb8b08fec8e9095a3f0'),
('portable_lattice/l05/segment-custody/segment_custody.py',11278,'3b82031605db30555cb9ed8630fa074aa4a48fb2d6e0a7175c10e786378b76f1'),
('portable_lattice/l05/payload-chain/payload_chain.py',11814,'eb98640ca3d664e1fb3c44fededbf97a95d62caba27485c4fe877beecf9de710'),
('portable_lattice/l05/revision_audit.py',6903,'d5816edccc7fc71006387f957174c8565157c07d0adf86ade8ae879f996711e5'))
ERROR=b'{"error":"INVALID_INPUT"}\n'
MAX_WIRE=524288
MAX_OUTPUT=262144
MAX_SEGMENTS=8
MAX_ROWS=64
MAX_EXPECTED=32
MAX_SURFACE_ROWS=32
MAX_PAYLOAD_TOTAL=262144
MAX_ORACLE_CELLS=1024
MAX_ORACLE_CELL_CHECKS=1048576
STATES=('allowed_selected','disallowed_selected','no_selection')
WINDOW=('effective_start','effective_end','known_start','known_end')
ROW_KEYS=('entity_id','revision_id','effective_at','recorded_at','payload')
def check(v):
    if not v:raise ValueError('invalid C2 request')
def exact(v,keys):check(type(v) is dict and set(v)==set(keys))
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':')).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(v):return sha(canon(v))
def hex_digest(v):return type(v) is str and re.fullmatch('[0-9a-f]{64}',v) is not None
def ident(v):
    check(type(v) is str and bool(v.strip()) and len(v)<=256 and not any(0xD800<=ord(c)<=0xDFFF for c in v))
    return v
def _preflight():
    saved={}
    for rel,size,pin in PINS:
        path=ROOT/rel
        with path.open('rb') as f:raw=f.read(size+1)
        check(len(raw)==size and sha(raw)==pin);saved[rel]=(path,raw)
    return saved
def _load(saved,rel,name):
    path,raw=saved[rel];m=types.ModuleType(name);m.__file__=str(path)
    exec(compile(raw,str(path),'exec',dont_inherit=True),m.__dict__);return m
try:
    SAVED=_preflight()
    C=_load(SAVED,PINS[3][0],'_lattice_l20_c2_reviewed_custody')
except (ValueError,OSError,ImportError,SyntaxError):sys.stderr.buffer.write(ERROR);raise SystemExit(2)

def entry_bytes(e,row):
    raw=base64.b64decode(row['payload_base64'],validate=True)
    check(base64.b64encode(raw).decode('ascii')==row['payload_base64'])
    def frame(s):
        b=s.encode('utf-8','strict');return len(b).to_bytes(4,'big')+b
    ph=sha(raw);framed=(b'pocket.lattice.l05.payload-chain.v1\x00'+frame(e)+row['sequence'].to_bytes(8,'big')
        +frame(row['revision_id'])+len(raw).to_bytes(8,'big')+bytes.fromhex(ph)+bytes.fromhex(row['previous_entry_sha256']))
    return raw,ph,sha(framed)
def independent_custody(c,r):
    e=c['entity_id'];start=c['anchor']['sequence'];end=c['expected_end'];anchor=c['anchor']['entry_sha256']
    local={x['segment_id']:x for x in r['segments']};observed=collections.defaultdict(list);complete=[];total_payload=0
    for item in c['segments']:
        label=item['segment_id'];chain=item['chain'];lo=chain['anchor']['sequence'];p=chain['anchor']['entry_sha256'];hi=chain['expected_end']
        rows=sorted(chain['entries'],key=lambda x:x['sequence']);good=len(rows)==hi-lo and len({x['revision_id'] for x in rows})==len(rows)
        for i,row in enumerate(rows,lo+1):
            raw,ph,eh=entry_bytes(e,row);total_payload+=len(raw)
            good=good and row['sequence']==i and row['previous_entry_sha256']==p and ph==row['payload_sha256'] and eh==row['entry_sha256']
            p=row['entry_sha256']
        check(good==local[label]['locally_complete'])
        if good:
            complete.append((lo,chain['anchor']['entry_sha256']))
            for row in rows:observed[row['sequence']].append(row)
    check(total_payload<=MAX_PAYLOAD_TOTAL)
    ids=collections.defaultdict(set);contested=set()
    for seq,rows in observed.items():
        if len({canon(x) for x in rows})!=1:contested.add(seq)
        for row in rows:ids[row['revision_id']].add(seq)
    for coords in ids.values():
        if len(coords)>1:contested.update(coords)
    clean={seq:rows[0] for seq,rows in observed.items() if seq not in contested}
    prefix=0;p=anchor
    for seq in range(start+1,end+1):
        row=clean.get(seq)
        if row is None or row['previous_entry_sha256']!=p:break
        p=row['entry_sha256'];prefix+=1
    complete_all=len(complete)==len(c['segments'])
    anchors=all((anchor if lo==start else clean.get(lo,{}).get('entry_sha256'))==pin for lo,pin in complete)
    full=complete_all and prefix==end-start and not contested and anchors
    check(full==r['complete_relative_to_expected_anchor'] and complete_all==r['all_segments_complete'])
    check(sorted(contested)==r['contested_coordinates'] and len(clean)==r['counts']['qualified_unique_coordinates'])
    check(prefix==r['anchored_prefix']['count'] and p==r['anchored_prefix']['last_entry_sha256'])
    check(total_payload==r['counts']['supplied_payload_bytes'])
    return full,clean
def binding(clean,ids,surface,entity):
    rows=surface['revisions'];by=collections.defaultdict(list)
    for row in rows:
        if type(row) is dict and type(row.get('revision_id')) is str:by[row['revision_id']].append(row)
    anchored={row['revision_id']:row for row in clean.values()}
    out=[]
    for rid in sorted(ids):
        if len(by.get(rid,[]))!=1 or rid not in anchored:return None
        row=by[rid][0];entry=anchored[rid]
        if set(row)!=set(ROW_KEYS) or row['entity_id']!=entity:return None
        raw,ph,eh=entry_bytes(entity,entry)
        if raw!=canon(row) or ph!=entry['payload_sha256'] or eh!=entry['entry_sha256']:return None
        out.append(dict(revision_id_sha256=sha(rid.encode('utf-8')),sequence=entry['sequence'],full_row_sha256=ph,entry_sha256=eh))
    return out
def seconds(s):
    delta=dt.datetime.fromisoformat(s[:-1]+'+00:00')-dt.datetime(1,1,1,tzinfo=dt.timezone.utc)
    return delta.days*86400+delta.seconds
def independent_rectangle(surface,entity,ids,r):
    es,ee,ks,ke=(seconds(surface[k]) for k in WINDOW);rows=surface['revisions']
    coords=[(seconds(x['effective_at']),seconds(x['recorded_at']),x['revision_id']) for x in rows if x['entity_id']==entity]
    ec={es,ee};kc={ks,ke}
    for e,k,_ in coords:
        if es<e<ee:ec.add(e)
        if ks<k<ke:kc.add(k)
    cells=[]
    for c in r['cells']:
        e0,e1,k0,k1=(seconds(c[k]) for k in WINDOW)
        check(es<=e0<e1<=ee and ks<=k0<k1<=ke)
        check(c['area_seconds_squared']==(e1-e0)*(k1-k0))
        ec.update((e0,e1));kc.update((k0,k1));cells.append((e0,e1,k0,k1,c['revision_id'],c['status']))
    ecut,kcut=sorted(ec),sorted(kc);n=(len(ecut)-1)*(len(kcut)-1)
    check(n<=MAX_ORACLE_CELLS and n*max(1,len(cells))<=MAX_ORACLE_CELL_CHECKS)
    areas=dict.fromkeys(STATES,0);covered=[0]*len(cells)
    for e0,e1 in zip(ecut,ecut[1:]):
        for k0,k1 in zip(kcut,kcut[1:]):
            hits=[x for x in coords if x[0]<=e0 and x[1]<=k0]
            selected=max(hits,key=lambda x:x[:2])[2] if hits else None
            status='no_selection' if selected is None else 'allowed_selected' if selected in ids else 'disallowed_selected'
            matches=[i for i,(a,b,c,d,_,__) in enumerate(cells) if a<=e0<e1<=b and c<=k0<k1<=d]
            check(len(matches)==1);i=matches[0]
            check(cells[i][4:]==(selected,status))
            area=(e1-e0)*(k1-k0);areas[status]+=area;covered[i]+=area
    total=(ee-es)*(ke-ks)
    check(all(v==(b-a)*(d-c) for v,(a,b,c,d,_,__) in zip(covered,cells)))
    check(areas==r['areas'] and sum(areas.values())==total==r['area_seconds_squared'])
    status='unavailable_zero_area' if not total else 'all' if areas['allowed_selected']==total else 'none' if not areas['allowed_selected'] else 'partial'
    check(status==r['acceptance'])
    return n
def audit(q):
    exact(q,('custody','custody_sha256','surface','surface_sha256','entity_id','candidate_revision_ids'))
    check(hex_digest(q['custody_sha256']) and hex_digest(q['surface_sha256']))
    e=ident(q['entity_id']);ids=q['candidate_revision_ids'];check(type(ids) is list and 1<=len(ids)<=MAX_EXPECTED)
    for rid in ids:ident(rid)
    check(len(set(ids))==len(ids))
    c=q['custody'];exact(c,('entity_id','anchor','expected_end','segments'));check(c['entity_id']==e)
    exact(c['anchor'],('sequence','entry_sha256'))
    lo=c['anchor']['sequence'];hi=c['expected_end'];check(type(lo) is int and type(hi) is int and 0<=hi-lo<=MAX_EXPECTED)
    check(type(c['segments']) is list and len(c['segments'])<=MAX_SEGMENTS)
    rows=0
    for item in c['segments']:
        exact(item,('segment_id','chain','receipt_sha256'));chain=item['chain'];exact(chain,('entity_id','anchor','expected_end','entries'))
        check(type(chain['entries']) is list);rows+=len(chain['entries']);check(rows<=MAX_ROWS)
    surf=q['surface'];exact(surf,('revisions',*WINDOW));check(type(surf['revisions']) is list and len(surf['revisions'])<=MAX_SURFACE_ROWS)
    r=C.audit(c);check(digest(r)==q['custody_sha256'])
    full,clean=independent_custody(c,r)
    result=dict(schema='pocket.lattice.l20.slice_c2.v1',scope='Full canonical supplied revision row and complete custody relative to supplied anchor; no chronology, source truth, immutability or external execution.',
        input_sha256=digest(q),entity_id_sha256=sha(e.encode('utf-8')),custody_sha256=digest(r),declared_surface_sha256=q['surface_sha256'],
        candidate_set_sha256=digest(sorted(ids)),candidate_count=len(ids),qualified_candidate_count=0,families_called=['L05-C'],surface_verified=False,
        custody=dict(complete_relative_to_expected_anchor=full,locally_complete_count=sum(x['locally_complete'] for x in r['segments']),segment_count=len(r['segments']),
                    anchored_coordinate_count=r['anchored_prefix']['count'],contested_coordinate_count=len(r['contested_coordinates']),first_break=r['first_break']),
        status='held_custody',bindings=[],rectangle=None)
    if full:
        bindings=binding(clean,ids,surf,e)
        result['status']='held_binding'
        if bindings is not None:
            # Only now activate and invoke actual L04-C. Outer preflight was
            # performed for all six bytes before the first source activation.
            Q=_load(SAVED,PINS[0][0],'_lattice_l20_c2_reviewed_rectangle')
            req=dict(surface=surf,surface_sha256=q['surface_sha256'],entity_id=e,allowed_revision_ids=sorted(ids))
            actual=Q.audit(req);n=independent_rectangle(surf,e,set(ids),actual)
            result.update(status='qualified',qualified_candidate_count=len(ids),families_called=['L05-C','L04-C'],surface_verified=True,surface_sha256=actual['surface_sha256'],bindings=bindings,
                rectangle=dict(receipt_sha256=digest(actual),request_sha256=digest(req),area_seconds_squared=actual['area_seconds_squared'],areas=actual['areas'],acceptance=actual['acceptance'],refined_cells=actual['refined_cells'],independent_atomic_cells=n))
    check(len(canon(result))+1<=MAX_OUTPUT)
    return result
def pairs(items):
    d={}
    for k,v in items:check(k not in d);d[k]=v
    return d
def integer(token):check(len(token)<=17 and token!='-0');return int(token)
def real(token):
    v=float(token);check(math.isfinite(v));return v
def forbidden(_):raise ValueError('invalid C2 request')
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_WIRE+1);check(len(raw)<=MAX_WIRE)
        q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=pairs,parse_int=integer,parse_float=real,parse_constant=forbidden)
        output=canon(audit(q))+b'\n'
    except (ValueError,TypeError,KeyError,UnicodeError,ImportError,OSError,RecursionError,OverflowError):sys.stderr.buffer.write(ERROR);return 2
    sys.stdout.buffer.write(output);return 0
if __name__=='__main__':raise SystemExit(main())
