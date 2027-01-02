"""Exact typed parent-child integrity audit. No join or payload materialization."""
import collections
import json
import math
import sys

MAX_ROWS=10_000
MAX_FIELDS=64
MAX_KEY_FIELDS=16
MAX_NAME=256
MAX_VALUE=4096
MAX_SAFE_INT=(1<<53)-1
MAX_INPUT_BYTES=4*1024*1024
ENVELOPE={'parents','children','parent_keys','child_keys'}


def _string(value,bound,nonblank=False):
    if (type(value) is not str or len(value)>bound or (nonblank and not value.strip())
        or any(0xD800<=ord(c)<=0xDFFF for c in value)):
        raise ValueError('Invalid string.')
    return value


def _typed(value):
    t=type(value)
    if value is None:return ('null',)
    if t is bool:return ('bool',value)
    if t is int and abs(value)<=MAX_SAFE_INT:return ('int',value)
    if t is float and math.isfinite(value):return ('float',value.hex())
    if t is str:return ('string',_string(value,MAX_VALUE))
    raise ValueError('Expected a portable JSON scalar.')


def _keys(keys):
    if type(keys) is not list or not 1<=len(keys)<=MAX_KEY_FIELDS:
        raise ValueError('Invalid ordered key array.')
    fields=[_string(k,MAX_NAME,True) for k in keys]
    if len(set(fields))!=len(fields):raise ValueError('Repeated key field.')
    return fields


def _classify(rows,keys):
    if type(rows) is not list or len(rows)>MAX_ROWS:
        raise ValueError('Invalid row array.')
    results=[]
    for index,row in enumerate(rows):
        if type(row) is not dict or len(row)>MAX_FIELDS:
            raise ValueError('Expected a bounded flat record.')
        # Inspect non-key fields too, so malformed ignored payload is never accepted.
        for k,v in row.items():
            _string(k,MAX_NAME)
            _typed(v)
        absent=[i for i,k in enumerate(keys) if k not in row]
        null=[i for i,k in enumerate(keys) if k in row and row[k] is None]
        if absent or null:
            results.append((None,dict(index=index,status='absent' if absent else 'null',
                                      absent_positions=absent,null_positions=null)))
        else:
            results.append((tuple(_typed(row[k]) for k in keys),dict(index=index)))
    return results


def audit(parents,children,parent_keys,child_keys):
    """Return exact offender indices and counts; input rows are never joined."""
    pkeys,ckeys=_keys(parent_keys),_keys(child_keys)
    if len(pkeys)!=len(ckeys):raise ValueError('Key arity mismatch.')
    pp,cc=_classify(parents,pkeys),_classify(children,ckeys)
    by_key=collections.defaultdict(list)
    for key,out in pp:
        if key is not None:by_key[key].append(out['index'])
    dup_keys=[key for key,indices in by_key.items() if len(indices)>1]
    group_ids={key:i for i,key in enumerate(dup_keys)}
    groups=[dict(group_id=group_ids[key],parent_indices=by_key[key]) for key in dup_keys]
    for key,out in pp:
        if key is None:continue
        if key in group_ids:
            out.update(status='duplicate',group_id=group_ids[key])
        else:out.update(status='unique')
    for key,out in cc:
        if key is None:continue
        if key not in by_key:out.update(status='orphan')
        elif key in group_ids:out.update(status='ambiguous',group_id=group_ids[key])
        else:out.update(status='valid',parent_index=by_key[key][0])
    p=[out for _,out in pp];c=[out for _,out in cc]
    def partition(rows,labels):
        result={'input':len(rows),**dict.fromkeys(labels,0)}
        for row in rows:result[row['status']]+=1
        return result
    return dict(parent_keys=pkeys,child_keys=ckeys,parents=p,children=c,
                duplicate_parent_groups=groups,
                counts=dict(parents=partition(p,['unique','duplicate','absent','null']),
                            children=partition(c,['valid','ambiguous','orphan','absent','null'])))


def _object(pairs):
    result={}
    for k,v in pairs:
        if k in result:raise ValueError('Duplicate JSON key.')
        result[k]=v
    return result


def _constant(_):raise ValueError('Non JSON numeric constant.')
def _float(s):
    f=float(s)
    if not math.isfinite(f):raise ValueError('Non finite number.')
    return f
def _int(s):
    if len(s)>17:raise ValueError('Integer too large.')
    return int(s)


def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT_BYTES+1)
        if len(raw)>MAX_INPUT_BYTES:raise ValueError('Input exceeds byte limit.')
        req=json.loads(raw.decode('utf-8'),object_pairs_hook=_object,parse_int=_int,
                       parse_float=_float,parse_constant=_constant)
        if type(req) is not dict or req.keys()!=ENVELOPE:raise ValueError('Invalid envelope.')
        report=audit(**req)
    except (ValueError,RecursionError):
        print('{"error":{"code":"INVALID_INPUT","message":"Expected a valid L07 foreign-key audit request."}}',file=sys.stderr)
        return 2
    print(json.dumps(report,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False))
    return 0

if __name__=='__main__':raise SystemExit(main())
