"""Inert typed CSV projection of three-way literal conflict evidence."""
import csv,io,json,sys
from threeway_review import review,parse,MAX_JSON
from sparse_threeway import compare_sparse
FIELDS=('kind','id','status','column','column_name','ancestor_state','left_state','right_state','ancestor','left','right','known_conflict','content_complete')
def records(d):
    if type(d) is not dict or set(d)!={'kind','data'}:raise ValueError('schema')
    rows=[]
    if d['kind']=='complete':
        a=review(d['data']);rows.append(dict(kind='order',status=a['common_order_state']))
        for x in a['details']:
            i,s=x['id'],x['state'];rows.append(dict(kind='row',id=i,status=s,known_conflict=s in ('addition_conflict','delete_edit_conflict','cell_conflict'),content_complete=True))
            if any(x[k] is not None for k in ('ancestor_cells','left_cells','right_cells')):
                for j,h in enumerate(a['header']):
                    kv={}
                    for k in ('ancestor','left','right'):
                        v=x[k+'_cells'];kv[k]=v[j] if v is not None else None;kv[k+'_state']='observed' if v is not None else 'not_in_roster'
                    rows.append(dict(kind='structural_cell',id=i,status=s,column=j,column_name=h,**kv))
            for c in x['cells']:
                j=c['column'];rows.append(dict(kind='cell',id=i,status=c['state'],column=j,column_name=a['header'][j],ancestor_state='observed',left_state='observed',right_state='observed',ancestor=c['ancestor'],left=c['left'],right=c['right']))
    elif d['kind']=='sparse':
        a=compare_sparse(d['data'])
        for x in a['details']:
            i=x['id'];rows.append(dict(kind='row',id=i,status=x['state'],known_conflict=x['known_conflict'],content_complete=x['all_present_cells_observed']))
            for c in x['cells']:
                j=c['column'];kv={}
                for k in ('ancestor','left','right'):kv[k]=c[k]['value'];kv[k+'_state']=c[k]['state']
                rows.append(dict(kind='cell',id=i,status=c['state'],column=j,column_name=a['header'][j],**kv))
    else:raise ValueError('kind')
    return [[r.get(k) for k in FIELDS] for r in rows]
def encode(d):
    b=io.StringIO(newline='');w=csv.writer(b,lineterminator='\r\n');w.writerow(FIELDS);w.writerows([[json.dumps(v,ensure_ascii=True,allow_nan=False,separators=(',',':')) for v in r] for r in records(d)]);return b.getvalue()
def decode(s):
    if type(s) is not str or len(s)>10000000:raise ValueError('CSV size')
    r=csv.reader(io.StringIO(s,newline=''),strict=True)
    if next(r,None)!=list(FIELDS):raise ValueError('header')
    a=[]
    for l in r:
        if len(l)!=len(FIELDS) or len(a)>=13057:raise ValueError('shape')
        x=[json.loads(v) for v in l]
        if any(type(v) not in (str,int,bool,type(None)) for v in x):raise ValueError('scalar')
        a.append(x)
    return a
if __name__=='__main__':
    try:sys.stdout.buffer.write(encode(parse(sys.stdin.read(MAX_JSON+1))).encode())
    except (ValueError,TypeError,RecursionError,csv.Error) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
