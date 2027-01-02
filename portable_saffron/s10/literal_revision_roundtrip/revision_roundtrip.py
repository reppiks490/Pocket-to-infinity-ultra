"""Verify both directions of a freshly computed literal revision receipt."""
import json,sys
from literal_revision import compare,validate,sha,parse,MAX_JSON
def _replay(source,receipt):
    # Internal in-memory fixture checker, never dispatch or apply file patches.
    validate(source)
    if sha(source)!=receipt['before_sha256'] or source['header']!=receipt['header']:raise ValueError('source mismatch')
    rows={r['id']:r['cells'][:] for r in source['rows']}
    if list(rows)!=receipt['before_order']:raise ValueError('source order')
    seen=set()
    for x in receipt['details']:
        i=x['id'];state=x['status']
        if i in seen:raise ValueError('duplicate detail')
        seen.add(i)
        if state=='added':
            if i in rows:raise ValueError('existing addition')
            rows[i]=x['after_cells'][:]
        elif state=='removed':
            if i not in rows or rows[i]!=x['before_cells']:raise ValueError('removed source mismatch')
            del rows[i]
        elif state in ('modified','unchanged'):
            if i not in rows:raise ValueError('unknown row')
            seen_columns=set()
            for c in x['changes']:
                j=c['column']
                if type(j) is not int or not 0<=j<len(rows[i]) or j in seen_columns or rows[i][j]!=c['before']:raise ValueError('cell precondition')
                seen_columns.add(j);rows[i][j]=c['after']
            if bool(seen_columns)!=(state=='modified'):raise ValueError('status mismatch')
        else:raise ValueError('status')
    order=receipt['after_order']
    if len(order)!=len(rows) or set(order)!=set(rows):raise ValueError('target order')
    target=dict(header=source['header'][:],rows=[dict(id=i,cells=rows[i]) for i in order]);validate(target)
    if sha(target)!=receipt['after_sha256']:raise ValueError('target mismatch')
    # Recompute full receipt to verify no redundant or missing metadata.
    if compare(dict(before=source,after=target))!=receipt:raise ValueError('receipt mismatch')
    return target
def roundtrip(d):
    receipt=compare(d);a,b=d['before'],d['after']
    after=_replay(a,receipt)
    reverse=compare(dict(before=after,after=a));before=_replay(after,reverse)
    if before!=a or after!=b:raise ValueError('literal roundtrip mismatch')
    return dict(before_sha256=sha(before),after_sha256=sha(after),forward_receipt_sha256=sha(receipt),reverse_receipt_sha256=sha(reverse),counts=receipt['counts'],shared_changed_cells=receipt['shared_changed_cells'],exact_forward=True,exact_reverse=True,scope='Fresh comparison of two supplied inert literal snapshots; internal reconstructed arrays verified both directions. No user-supplied arbitrary patch dispatch, file changes, or authority signature.')
if __name__=='__main__':
    try:print(json.dumps(roundtrip(parse(sys.stdin.read(MAX_JSON+1))),sort_keys=True,ensure_ascii=False,indent=2))
    except (ValueError,TypeError,UnicodeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
