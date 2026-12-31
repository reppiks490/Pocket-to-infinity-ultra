"""Bounded reversible L02 multiset delta replay, no row-order claims."""
import collections
import hashlib
import json
import sys
from portable_lattice.l02 import multiset_delta as l02

MAX_INPUT_BYTES=4*1024*1024
MAX_REPORT_BYTES=4*1024*1024
COUNT_NAMES={'rows_before','rows_after','unchanged_rows','removed_rows','added_rows',
             'duplicate_key_groups','unique_changed_groups'}
REPORT_KEYS=COUNT_NAMES|{'schema','key_fields','groups'}
GROUP_COUNTS={'before_count','after_count','unchanged_count'}
GROUP_KEYS=GROUP_COUNTS|{'key','status','before_residual','after_residual','changes'}
STATUSES={'added_key','removed_key','unique_unchanged','unique_changed','duplicate_unchanged','duplicate_delta'}


def canonical(v):return l02._canonical(v).encode('utf-8')
def _sha(v):return hashlib.sha256(canonical(v)).hexdigest()
def _fail():raise ValueError('Invalid or inconsistent L02 delta.')
def _schema(v,keys):
    if type(v) is not dict or v.keys()!=keys:_fail()
def _count(v,minimum=0,limit=l02.MAX_RECORDS):
    if type(v) is not int or not minimum<=v<=limit:_fail()
    return v

def _row_counter(rows,key_fields):
    groups,_=l02._index(rows,key_fields,set(),l02.MAX_BYTES)
    out=collections.Counter()
    for c in groups.values():out.update(c)
    return out

def _rows(counter):
    n=sum(counter.values())
    if n>l02.MAX_RECORDS or any(v<0 for v in counter.values()):_fail()
    if sum(len(k.encode('utf-8'))*v for k,v in counter.items())>l02.MAX_BYTES:_fail()
    return [json.loads(token) for token in sorted(counter) for _ in range(counter[token])]


def _validate_report(report,key_fields):
    _schema(report,REPORT_KEYS)
    if report['schema']!='pocket.lattice.l02.keyed_multiset_delta.v1':_fail()
    l02._validate_keys(report['key_fields'])
    if canonical(report['key_fields'])!=canonical(key_fields):_fail()
    for k in COUNT_NAMES:
        _count(report[k],limit=2*l02.MAX_RECORDS if k=='duplicate_key_groups' else l02.MAX_RECORDS)
    groups=report['groups']
    if type(groups) is not list or len(groups)>2*l02.MAX_RECORDS:_fail()
    seen=set(); residuals=[collections.Counter(),collections.Counter()]
    fields=set(); remaining=l02.MAX_BYTES
    report_budget=MAX_REPORT_BYTES
    for g in groups:
        _schema(g,GROUP_KEYS)
        if type(g['status']) is not str or g['status'] not in STATUSES:_fail()
        for k in GROUP_COUNTS:_count(g[k])
        key=g['key']
        if type(key) is not list or len(key)!=len(key_fields):_fail()
        for v in key:
            if v is None:_fail()
            l02._validate_scalar(v)
        token=l02._canonical(key)
        if token in seen:_fail()
        seen.add(token)
        for side,counter in zip(('before_residual','after_residual'),residuals):
            items=g[side]
            if type(items) is not list or len(items)>l02.MAX_RECORDS:_fail()
            for item in items:
                _schema(item,{'row','count'})
                n=_count(item['count'],1)
                indexed,remaining=l02._index([item['row']],key_fields,fields,remaining)
                if set(indexed)!={token}:_fail()
                row_token=next(iter(indexed[token]))
                if row_token in counter:_fail()
                remaining-=len(row_token.encode('utf-8'))*(n-1)
                if remaining<0:_fail()
                counter[row_token]=n
                if sum(counter.values())>l02.MAX_RECORDS:_fail()
        changes=g['changes']
        if type(changes) is not list or len(changes)>l02.MAX_FIELDS:_fail()
        for change in changes:
            if type(change) is not dict:_fail()
            required={'field','before_present','after_present'}
            if not required.issubset(change):_fail()
            for side in ('before','after'):
                if type(change[side+'_present']) is not bool:_fail()
                if change[side+'_present']:
                    required.add(side+'_value')
                    if side+'_value' not in change:_fail()
                    l02._validate_scalar(change[side+'_value'])
            _schema(change,required)
            l02._bounded_text(change['field'],l02.MAX_KEY_BYTES,'change field')
        report_budget-=len(canonical(g))
        if report_budget<0:_fail()
    if len(canonical(report))>MAX_REPORT_BYTES:_fail()
    return residuals


def _reconstruct(start,removed,added):
    if any(start[token]<count for token,count in removed.items()):_fail()
    # Counter arithmetic deliberately drops only nonpositive entries after
    # explicit no-negative subtraction validation above.
    return _rows((start-removed)+added)


def replay(before,key_fields,report):
    """Replay provided exact report into unordered target plus inverse proof."""
    l02._validate_keys(key_fields)
    start=_row_counter(before,key_fields)
    removed,added=_validate_report(report,key_fields)
    target=_reconstruct(start,removed,added)
    forward=l02.compare(before,target,key_fields)
    if canonical(forward)!=canonical(report):_fail()
    inverse=_reconstruct(_row_counter(target,key_fields),added,removed)
    if _row_counter(inverse,key_fields)!=start:_fail()
    inverse_report=l02.compare(target,inverse,key_fields)
    # Independently compare the inverse report against the supplied original.
    if canonical(inverse_report)!=canonical(l02.compare(target,before,key_fields)):_fail()
    return dict(schema='pocket.lattice.l02.replay.v1',row_order_preserved=False,
                target=target,inverse=inverse,inverse_verified=True,
                original_row_multiset_sha256=_sha(_rows(start)),
                target_row_multiset_sha256=_sha(target),forward_report_sha256=_sha(forward),
                inverse_report_sha256=_sha(inverse_report),
                counts=dict(original=len(before),target=len(target),inverse=len(inverse)))


def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT_BYTES+1)
        if len(raw)>MAX_INPUT_BYTES:_fail()
        req=json.loads(raw.decode('utf-8'),object_pairs_hook=l02._object,parse_int=l02._integer,
                       parse_float=l02._real,parse_constant=l02._constant)
        _schema(req,{'before','key_fields','report'})
        result=replay(**req)
        result['request_sha256']=hashlib.sha256(raw).hexdigest()
        data=canonical(result)
        if len(data)>MAX_INPUT_BYTES:_fail()
    except (ValueError,RecursionError,TypeError,OverflowError):
        print('{"error":{"code":"INVALID_INPUT","message":"Expected a valid exact L02 replay request."}}',file=sys.stderr)
        return 2
    sys.stdout.buffer.write(data+b'\n')
    return 0

if __name__=='__main__':raise SystemExit(main())
