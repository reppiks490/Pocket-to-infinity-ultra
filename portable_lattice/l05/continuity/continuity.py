"""Two-snapshot, explicit-window L05 continuity diagnostics."""
import collections
import hashlib
import json
import sys

from portable_lattice.l05 import revision_audit

MAX_BYTES=4*1024*1024
MAX_OUTPUT=32*1024*1024
ENVELOPE={'before','after','before_windows','after_windows'}


def canonical(v):
    return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(v):return hashlib.sha256(canonical(v)).hexdigest()


def _counter(rows):
    return collections.Counter((r['entity_id'],r['sequence'],r['revision_id'],r['payload_sha256']) for r in rows)

def _row(t):
    return dict(zip(('entity_id','sequence','revision_id','payload_sha256'),t))

def _rows(ts):return [_row(t) for t in sorted(ts)]

def _bounds(windows):return {w['entity_id']:(w['start'],w['end']) for w in windows}

def _contained(windows,t):return t[0] in windows and windows[t[0]][0]<=t[1]<=windows[t[0]][1]

def _index(ts,key):
    out=collections.defaultdict(set)
    for t in ts:out[key(t)].add(t)
    return out

def _receipt(inp,out):return dict(input_sha256=sha(inp),output_sha256=sha(out))


def audit(before,after,before_windows,after_windows):
    """Both snapshots require independent explicit inclusive windows."""
    if type(before_windows) is not list or type(after_windows) is not list:
        raise ValueError('Explicit snapshot windows required.')
    baseline=revision_audit.audit(before,before_windows)
    later=revision_audit.audit(after,after_windows)
    bc,ac=_counter(before),_counter(after)
    b,a=set(bc),set(ac)
    bw,aw=_bounds(before_windows),_bounds(after_windows)
    coords=lambda t:t[:2]
    ids=lambda t:t[2]
    cb,ca=_index(b,coords),_index(a,coords)
    ib,ia=_index(b,ids),_index(a,ids)
    retained=b&a
    missing=set();unavailable=set()
    for t in b-a:
        if _contained(aw,t):missing.add(t)
        else:unavailable.add(t)
    additions=collections.defaultdict(set)
    for t in a-b:
        if t[0] not in bw:kind='newly_declared_entity'
        elif t[1]<bw[t[0]][0]:kind='earlier_extension'
        elif t[1]>bw[t[0]][1]:kind='newer_extension'
        elif coords(t) not in cb:kind='prior_gap_newly_observed'
        else:kind='new_variant_at_prior_coordinate'
        additions[kind].add(t)
    coord_conflicts=[]
    for key in sorted(set(cb)&set(ca)):
        if len(cb[key]|ca[key])>1:
            coord_conflicts.append(dict(entity_id=key[0],sequence=key[1],before=_rows(cb[key]),after=_rows(ca[key])))
    id_conflicts=[]
    for rid in sorted(set(ib)&set(ia)):
        if len(ib[rid]|ia[rid])>1:
            id_conflicts.append(dict(revision_id=rid,before=_rows(ib[rid]),after=_rows(ia[rid])))
    extra=[]
    for t in sorted(b|a):
        old=max(0,bc[t]-1);new=max(0,ac[t]-1)
        if old!=new:
            extra.append(dict(event=_row(t),before_receipt_count=bc[t],after_receipt_count=ac[t],
                              before_extra_copies=old,after_extra_copies=new))
    categories=dict(retained=_rows(retained),missing_in_overlap=_rows(missing),
                    outside_later_window=_rows(unavailable),
                    **{k:_rows(additions[k]) for k in ('prior_gap_newly_observed','newer_extension',
                                                       'earlier_extension','newly_declared_entity',
                                                       'new_variant_at_prior_coordinate')})
    counts={k:len(v) for k,v in categories.items()}
    counts.update(before_receipts=len(before),after_receipts=len(after),
                  before_distinct=len(b),after_distinct=len(a),
                  coordinate_conflicts=len(coord_conflicts),revision_identity_conflicts=len(id_conflicts),
                  duplicate_copy_changes=len(extra))
    bcon=len(b)==len(retained)+len(missing)+len(unavailable)
    acon=len(a)==len(retained)+sum(len(v) for v in additions.values())
    if not bcon or not acon:raise ValueError('Distinct observation partition mismatch.')
    def request(rows,windows):
        return dict(events=sorted(rows,key=canonical),windows=sorted(windows,key=canonical))
    return dict(schema='pocket.lattice.l05.continuity.v1',
                scope='Supplied observations and declared windows only; missing is not deletion.',
                immutable_truth_verified=False,source_completeness_verified=False,
                before_audit=baseline,after_audit=later,categories=categories,counts=counts,
                coordinate_conflicts=coord_conflicts,revision_identity_conflicts=id_conflicts,
                duplicate_copy_changes=extra,conservation=dict(before_distinct_partition=bcon,after_distinct_partition=acon),
                stage_hashes=dict(before=_receipt(request(before,before_windows),baseline),
                                  after=_receipt(request(after,after_windows),later),
                                  categories_sha256=sha(categories)))


def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:raise ValueError('Oversize request.')
        req=json.loads(raw.decode('utf-8'),object_pairs_hook=revision_audit._object,
                       parse_int=revision_audit._int,parse_float=revision_audit._forbidden,
                       parse_constant=revision_audit._forbidden)
        if type(req) is not dict or req.keys()!=ENVELOPE:raise ValueError('Invalid request.')
        result=audit(**req);result['request_sha256']=hashlib.sha256(raw).hexdigest()
        data=canonical(result)
        if len(data)>MAX_OUTPUT:raise ValueError('Oversize result.')
    except (ValueError,RecursionError,TypeError,OverflowError):
        print('{"error":{"code":"INVALID_INPUT","message":"Expected a valid L05 continuity request."}}',file=sys.stderr)
        return 2
    sys.stdout.buffer.write(data+b'\n')
    return 0

if __name__=='__main__':raise SystemExit(main())
