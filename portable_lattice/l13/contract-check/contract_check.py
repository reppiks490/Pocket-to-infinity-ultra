"""Fixed offline evidence-backed scalar schema contract validation."""
from collections import Counter
import base64
import binascii
import hashlib
import html
import json
from pathlib import Path
import re
import sys
import types
import unicodedata

ROOT=Path(__file__).resolve().parents[3]
MODULES=(
('_lattice_l13_l01_reviewed','portable_lattice/l01/schema_drift.py','ca63076b3b09a6a0e0fe85d10c600b98fdab8ab2a2e96d3d9003de3be02bd4a9'),
('_lattice_l13_l06_reviewed','portable_lattice/l06/missingness.py','ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7'),
('_lattice_l13_l16_reviewed','portable_lattice/l16/quarantine.py','7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0'))
ERROR=b'{"error":{"code":"INVALID_INPUT","message":"Expected exact supplied JSONL and bounded scalar contract."}}\n'
MAX_WIRE=4*1024*1024
MAX_OUTPUT=4*1024*1024
WITNESS_CAP=64
KINDS=('boolean','integer','real','string')
REASONS=('missing_required','null_disallowed','type_disallowed','unknown_field')

def bad():raise ValueError('invalid contract request')
def rawsha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode('utf-8','strict')
def sha(v):return rawsha(canon(v))
def is_digest(v):return type(v) is str and re.fullmatch(r'[0-9a-f]{64}',v) is not None

# Exactly three literal reviewed standalone modules; preflight every source
# before executing any, then compile the same bytes, no search/cache/reread.
def _load():
    checked=[]
    for name,relative,pin in MODULES:
        if name in sys.modules:bad()
        path=ROOT/relative
        data=path.read_bytes()
        if rawsha(data)!=pin:bad()
        checked.append((name,path,data))
    compiled=[(n,p,compile(b,str(p),'exec',dont_inherit=True)) for n,p,b in checked]
    result=[]
    for n,p,code in compiled:
        m=types.ModuleType(n);m.__file__=str(p);sys.modules[n]=m
        exec(code,m.__dict__);result.append(m)
    return tuple(result)
try:l01,l06,l16=_load()
except (OSError,ValueError,SyntaxError):
    sys.stderr.buffer.write(ERROR);raise SystemExit(2)

def _schema(v,keys):
    if type(v) is not dict or set(v)!=set(keys):bad()
def _contracts(c):
    _schema(c,('fields','unknown_fields'))
    fs=c['fields'];u=c['unknown_fields']
    if type(fs) is not list or not 1<=len(fs)<=l06.MAX_COLUMNS or type(u) is not str or u not in ('allow','reject'):bad()
    declared={}
    for f in fs:
        _schema(f,('name','types','required','nullable'))
        name=f['name'];kinds=f['types']
        if type(name) is not str or not name.strip() or len(name.encode('utf-8','strict'))>l01.MAX_KEY_BYTES or name in declared:bad()
        if any(unicodedata.category(ch) in ('Cc','Cf','Cs','Zl','Zp') for ch in name):bad()
        if type(kinds) is not list or not 1<=len(kinds)<=len(KINDS) or any(type(k) is not str or k not in KINDS for k in kinds) or len(set(kinds))!=len(kinds):bad()
        if type(f['required']) is not bool or type(f['nullable']) is not bool:bad()
        declared[name]=f
    return declared,u
def _b64(value):
    if type(value) is not str or len(value)>4*((l16.MAX_INPUT_BYTES+2)//3):bad()
    try:raw=base64.b64decode(value,validate=True)
    except (ValueError,binascii.Error):bad()
    if len(raw)>l16.MAX_INPUT_BYTES or base64.b64encode(raw).decode('ascii')!=value:bad()
    return raw
def _kind(v):return {type(None):'null',bool:'boolean',int:'integer',float:'real',str:'string'}[type(v)]
def _state(r,n):return 'MISSING' if n not in r else ('NULL' if r[n] is None else 'OBSERVED')

def _verify_profiles(rows,declared,observed):
    # These are actual separate pinned producers; the checker recomputes
    # independent row/type counts instead of trusting a supplied margin table.
    a=l01.compare([],rows)
    b=l06.report(rows,list(declared))
    n=len(rows);fieldmap={f['field']:f['after'] for f in a['fields']}
    if a['rows_before']!=0 or a['rows_after']!=n or set(fieldmap)!=set(observed) or b['row_count']!=n:bad()
    names=list(declared)+sorted(set(observed)-set(declared))
    profiles={}
    for name in names:
        types_count=observed.get(name,Counter())
        present=sum(types_count.values());null=types_count.get('null',0)
        expected={'present':present,'absent':n-present,'null':null,'types':{k:types_count[k] for k in sorted(types_count) if k!='null'},'required_observed':present==n if n else None}
        if name in fieldmap and fieldmap[name]!=expected:bad()
        profiles[name]=expected
    for m,name in zip(b['column_counts'],declared):
        p=profiles[name]
        if m!=dict(column=name,denominator=n,absent=p['absent'],null=p['null'],observed=p['present']-p['null'],unobserved=p['absent']+p['null']):bad()
    if len(b['column_counts'])!=len(declared):bad()
    patterns=Counter(tuple(_state(r,col) for col in declared) for r in rows)
    expected_patterns=[dict(states=list(s),count=count) for s,count in sorted(patterns.items())]
    if expected_patterns!=b['patterns']:bad()
    return profiles,dict(l01_sha256=sha(a),l06_sha256=sha(b))

def _html_table(rows):
    # JSON-quoted ASCII field labels preserve exact spelling/escapes, with
    # HTML escaping applied on top. Never embed row values or raw lines.
    def cell(s):return html.escape(str(s),quote=True)
    heads=('Field','Declared','Present','Absent','Null','Missing required','Null disallowed','Type disallowed','Unknown field','Total violations')
    r=['<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Contract violations</title></head><body><main><h1>Contract violations</h1><p>Supplied accepted JSONL rows only; quarantine is separately reported. No future validity claim.</p><table><caption>Exact field contributions</caption><thead><tr>']
    r.extend('<th scope="col">'+cell(x)+'</th>' for x in heads);r.append('</tr></thead><tbody>')
    for x in rows:
        label=json.dumps(x['field'],ensure_ascii=True)
        vals=[x['declared'],x['present'],x['absent'],x['null'],*(x['violations'][k] for k in REASONS),sum(x['violations'].values())]
        r.append('<tr><th scope="row">'+cell(label)+'</th>'+''.join('<td>'+cell(v)+'</td>' for v in vals)+'</tr>')
    r.append('</tbody></table></main></body></html>\n')
    return ''.join(r)

def audit(req):
    _schema(req,('source_base64','source_sha256','accepted_sha256','contract'))
    declared,unknown=_contracts(req['contract'])
    raw=_b64(req['source_base64'])
    if not is_digest(req['source_sha256']) or rawsha(raw)!=req['source_sha256'] or not is_digest(req['accepted_sha256']):bad()
    q=l16.quarantine(raw)
    accepted=q['accepted'];rejected=q['rejected']
    if q['input_sha256']!=req['source_sha256'] or sha(accepted)!=req['accepted_sha256']:bad()
    total=q['counts']['lines']
    if total!=len(accepted)+len(rejected) or q['counts']['accepted']!=len(accepted) or q['counts']['rejected']!=len(rejected):bad()
    if sorted(x['line'] for x in accepted+rejected)!=list(range(1,total+1)):bad()
    rows=[a['record'] for a in accepted];observed={}
    for r in rows:
        for n,v in r.items():observed.setdefault(n,Counter())[_kind(v)]+=1
    profiles,receipts=_verify_profiles(rows,declared,observed)
    violations=Counter();witnesses=[];badrows=0;total_violations=0
    for a,r in zip(accepted,rows):
        bads=[]
        for name,f in declared.items():
            if name not in r:
                if f['required']:bads.append((name,'missing_required','absent'))
            elif r[name] is None:
                if not f['nullable']:bads.append((name,'null_disallowed','null'))
            elif _kind(r[name]) not in f['types']:bads.append((name,'type_disallowed',_kind(r[name])))
        if unknown=='reject':
            for name in sorted(set(r)-set(declared)):bads.append((name,'unknown_field',_kind(r[name])))
        bads.sort()
        badrows+=bool(bads)
        for name,why,kind in bads:
            violations[name,why]+=1;total_violations+=1
            if len(witnesses)<WITNESS_CAP:witnesses.append(dict(line=a['line'],line_sha256=a['sha256'],field=name,reason=why,observed_kind=kind))
    table=[]
    for name,p in profiles.items():
        isdeclared=name in declared
        reason_counts={k:violations[name,k] for k in REASONS}
        opportunities=len(rows) if isdeclared else p['present']
        violated=sum(reason_counts.values())
        if violated>opportunities:bad()
        table.append(dict(field=name,declared=isdeclared,present=p['present'],absent=p['absent'],null=p['null'],types=p['types'],opportunities=opportunities,conforming_opportunities=opportunities-violated,violations=reason_counts))
    if sum(sum(x['violations'].values()) for x in table)!=total_violations or badrows>len(rows):bad()
    report=dict(schema='pocket.lattice.l13.evidence_contract.v1',scope='Exact supplied JSONL and accepted scalar rows only; no inference, repair, migration, authenticity or future validity.',source_sha256=q['input_sha256'],accepted_sha256=sha(accepted),contract_sha256=sha(req['contract']),producer_count_agreement=True,producer_receipts=receipts,
        counts=dict(lines=total,accepted_rows=len(rows),rejected_lines=len(rejected),valid_accepted_rows=len(rows)-badrows,invalid_accepted_rows=badrows,violations=total_violations),
        accepted_rows_conform=(not badrows if rows else None),supplied_source_conforms=(False if rejected or badrows else (True if rows else None)),
        quarantine_reasons=dict(sorted(Counter(x['reason'] for x in rejected).items())),quarantine_witnesses=rejected[:WITNESS_CAP],quarantine_witnesses_omitted=max(0,len(rejected)-WITNESS_CAP),
        violation_table=table,violation_witnesses=witnesses,violation_witnesses_omitted=total_violations-len(witnesses))
    page=_html_table(table);report['violation_table_html']=page;report['violation_table_html_sha256']=rawsha(page.encode('utf-8'))
    if len(canon(report))>MAX_OUTPUT:bad()
    return report

def main():
    try:
        raw=sys.stdin.buffer.read(MAX_WIRE+1)
        if len(raw)>MAX_WIRE:bad()
        req=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=l01._object,parse_int=l01._integer,parse_float=l01._real,parse_constant=l01._constant)
        output=canon(audit(req))
    except (ValueError,UnicodeError,TypeError,KeyError,OverflowError,RecursionError):
        sys.stderr.buffer.write(ERROR);return 2
    sys.stdout.buffer.write(output+b'\n');return 0
if __name__=='__main__':raise SystemExit(main())
