"""Inert JSON-scalar CSV projection of literal row revision evidence."""
import json,csv,io,sys
from literal_revision import compare,parse,MAX_JSON
from sparse_revision import compare_sparse
FIELDS=('kind','id','status','before_index','after_index','rank_changed','column','column_name','before_state','after_state','before','after')
def records(d):
    if type(d) is not dict or set(d)!={'kind','data'}:raise ValueError('schema')
    rows=[]
    if d['kind']=='complete':
        a=compare(d['data'])
        for r in a['details']:
            rows.append(dict(kind='row',id=r['id'],status=r['status'],before_index=r['before_index'],after_index=r['after_index'],rank_changed=r['shared_rank_changed']))
            if r['status'] in ('added','removed'):
                vals=r['after_cells'] if r['status']=='added' else r['before_cells']
                for i,v in enumerate(vals):
                    rows.append(dict(kind='cell',id=r['id'],status=r['status'],column=i,column_name=a['header'][i],before_state='not_in_roster' if r['status']=='added' else 'observed',after_state='observed' if r['status']=='added' else 'not_in_roster',before=v if r['status']=='removed' else None,after=v if r['status']=='added' else None))
            else:
                for c in r['changes']:
                    i=c['column'];rows.append(dict(kind='cell',id=r['id'],status='changed',column=i,column_name=a['header'][i],before_state='observed',after_state='observed',before=c['before'],after=c['after']))
    elif d['kind']=='sparse':
        a=compare_sparse(d['data'])
        rows.extend(dict(kind='row',id=i,status='added') for i in a['added_ids'])
        rows.extend(dict(kind='row',id=i,status='removed') for i in a['removed_ids'])
        for r in a['details']:
            i=r['column'];rows.append(dict(kind='cell',id=r['id'],status=r['state'],column=i,column_name=a['header'][i],before_state=r['before_state'],after_state=r['after_state'],before=r['before'],after=r['after']))
    else:raise ValueError('kind')
    return [[r.get(k) for k in FIELDS] for r in rows]
def encode(d):
    b=io.StringIO(newline='');w=csv.writer(b,lineterminator='\r\n');w.writerow(FIELDS)
    w.writerows([[json.dumps(v,ensure_ascii=True,allow_nan=False,separators=(',',':')) for v in r] for r in records(d)])
    return b.getvalue()
def decode(s):
    if type(s) is not str or len(s)>8000000:raise ValueError('CSV size')
    r=csv.reader(io.StringIO(s,newline=''),strict=True)
    if next(r,None)!=list(FIELDS):raise ValueError('header')
    a=[]
    for l in r:
        if len(l)!=len(FIELDS) or len(a)>=8704:raise ValueError('shape')
        vals=[json.loads(v) for v in l]
        if any(type(v) not in (str,int,bool,type(None)) for v in vals):raise ValueError('scalar')
        a.append(vals)
    return a
if __name__=='__main__':
    try:sys.stdout.buffer.write(encode(parse(sys.stdin.read(MAX_JSON+1))).encode())
    except (ValueError,TypeError,RecursionError,csv.Error) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
