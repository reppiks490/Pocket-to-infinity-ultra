"""Deterministic bounded synthetic group-locked hash partition manifest."""
import collections
import hashlib
import json
import sys

MAX_ROWS=10_000
MAX_PARTITIONS=32
MAX_ID=256
MAX_SALT=256
MAX_WEIGHT=1_000_000
MAX_INPUT_BYTES=4*1024*1024
REQUIRED={'records','salt','partitions'}


def _string(value,bound=MAX_ID):
    if (type(value) is not str or not value.strip() or len(value)>bound
        or any(0xD800<=ord(c)<=0xDFFF for c in value)):
        raise ValueError('Invalid bounded identifier or salt.')
    return value


def _rows(rows,fields):
    if type(rows) is not list or len(rows)>MAX_ROWS:
        raise ValueError('Expected bounded row array.')
    by_id={}
    for row in rows:
        if type(row) is not dict or row.keys()!=fields:
            raise ValueError('Unexpected row fields.')
        clean={k:_string(v) for k,v in row.items()}
        rid=clean['record_id']
        if rid in by_id:raise ValueError('Duplicate record ID.')
        by_id[rid]=clean
    return by_id


def _digest(domain,value):
    data=json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode('utf-8')
    return hashlib.sha256(('pocket-lattice-l11-'+domain+'-v1\x00').encode('ascii')+data).hexdigest()


def split(records,salt,partitions,assignments=None):
    """Return deterministic manifest; optional proposed assignment diagnostics."""
    salt=_string(salt,MAX_SALT)
    rows=_rows(records,{'record_id','group_id'})
    if type(partitions) is not list or not 1<=len(partitions)<=MAX_PARTITIONS:
        raise ValueError('Expected bounded partition array.')
    weights={}
    for p in partitions:
        if type(p) is not dict or p.keys()!={'partition','weight'}:
            raise ValueError('Unexpected partition fields.')
        label=_string(p['partition'])
        weight=p['weight']
        if label in weights or type(weight) is not int or not 1<=weight<=MAX_WEIGHT:
            raise ValueError('Invalid or duplicate partition.')
        weights[label]=weight
    total=sum(weights.values())
    labels=sorted(weights)
    config=[dict(partition=k,weight=weights[k]) for k in labels]
    group_members=collections.Counter(r['group_id'] for r in rows.values())
    chosen={}
    by_partition={name:dict(partition=name,weight=weights[name],record_count=0,group_count=0) for name in labels}
    groups=[]
    for group in sorted(group_members):
        digest=_digest('group',[salt,group])
        bucket=(int(digest,16)*total)//(1<<256)
        boundary=0
        for label in labels:
            boundary+=weights[label]
            if bucket<boundary:
                chosen[group]=label
                by_partition[label]['record_count']+=group_members[group]
                by_partition[label]['group_count']+=1
                groups.append(dict(group_id=group,partition=label,record_count=group_members[group],
                                   group_sha256=digest))
                break
    out=[dict(**rows[rid],partition=chosen[rows[rid]['group_id']]) for rid in sorted(rows)]
    result=dict(algorithm='sha256-weighted-group-v1',salt=salt,total_weight=total,
                record_set_sha256=_digest('records',[rows[r] for r in sorted(rows)]),
                config_sha256=_digest('config',dict(salt=salt,partitions=config)),
                assignment_sha256=_digest('assignments',out),assignments=out,groups=groups,
                partitions=[by_partition[label] for label in labels],
                counts=dict(records=len(rows),groups=len(groups)))
    if assignments is not None:
        proposed=_rows(assignments,{'record_id','group_id','partition'})
        if any(row['partition'] not in weights for row in proposed.values()):
            raise ValueError('Unknown partition label in proposed assignments.')
        missing=sorted(set(rows)-set(proposed))
        unknown=sorted(set(proposed)-set(rows))
        wrong_group=[]; disagreement=[]
        observed=collections.defaultdict(set)
        for rid in sorted(set(rows)&set(proposed)):
            row=proposed[rid]
            authentic=rows[rid]['group_id']
            if row['group_id']!=authentic:wrong_group.append(rid)
            observed[authentic].add(row['partition'])
            if row['partition']!=chosen[authentic]:disagreement.append(rid)
        leaked=sorted(g for g,seen in observed.items() if len(seen)>1)
        result['audit']=dict(missing_record_ids=missing,unknown_record_ids=unknown,
                             wrong_group_record_ids=wrong_group,leaked_group_ids=leaked,
                             differing_partition_record_ids=disagreement,
                             passes=not any((missing,unknown,wrong_group,leaked,disagreement)))
    return result


def _object(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError('Duplicate JSON key.')
        out[k]=v
    return out


def _forbidden(_):raise ValueError('Unexpected numeric value.')
def _int(s):
    if len(s)>8:raise ValueError('Integer too large.')
    return int(s)


def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT_BYTES+1)
        if len(raw)>MAX_INPUT_BYTES:raise ValueError('Input exceeds limit.')
        req=json.loads(raw.decode('utf-8'),object_pairs_hook=_object,parse_int=_int,
                       parse_float=_forbidden,parse_constant=_forbidden)
        if type(req) is not dict or req.keys() not in (REQUIRED,REQUIRED|{'assignments'}):
            raise ValueError('Invalid envelope.')
        if 'assignments' in req and req['assignments'] is None:
            raise ValueError('Assignments must be an array.')
        result=split(**req)
    except (ValueError,RecursionError):
        print('{"error":{"code":"INVALID_INPUT","message":"Expected a valid L11 group split request."}}',file=sys.stderr)
        return 2
    print(json.dumps(result,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False))
    return 0

if __name__=='__main__':raise SystemExit(main())
