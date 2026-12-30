"""First-party bounded typed table transformations. Pure data, no I/O."""
import math
from collections import deque
from functools import cmp_to_key

LIMIT=10**12
MAX_ROWS=1000
MAX_COLS=40
def need(test):
    if not test: raise ValueError("invalid bounded table operation")
def fields(a, required, optional=()):
    need(type(a) is dict and set(required)<=a.keys() and a.keys()<=set(required)|set(optional))
def num(v):
    return type(v) in (int,float) and math.isfinite(v) and abs(v)<=LIMIT
def scalar(v):
    return v is None or type(v) is bool or num(v) or type(v) is str and len(v)<=400
def name(v):
    return type(v) is str and 0<len(v)<=400 and v.strip()==v and v not in ('__proto__','constructor','prototype')
def table(t):
    fields(t,('headers','rows'))
    h,r=t['headers'],t['rows']
    need(type(h) is list and 1<=len(h)<=MAX_COLS and all(name(x) for x in h) and len(set(h))==len(h))
    need(type(r) is list and len(r)<=MAX_ROWS and all(type(x) is list and len(x)==len(h) and all(scalar(v) for v in x) for x in r))
    return h,r
def indices(h,names,empty=False):
    need(type(names) is list and (empty or len(names)>0) and len(names)<=len(h) and all(name(x) and x in h for x in names) and len(set(names))==len(names))
    return [h.index(x) for x in names]
def tagged(v):
    if v is None:return ('null',None)
    if type(v) is bool:return ('bool',v)
    if num(v):return ('number',v)
    return ('text',v)
def same(a,b):return tagged(a)==tagged(b)
def result(h,r,indices=None):
    t={'headers':h,'rows':r};table(t)
    out={'table':t,'row_count':len(r)}
    if indices is not None:out['source_indices']=indices
    return out
def field(h,v):
    return indices(h,[v])[0]
def newcol(h,v):
    need(name(v) and v not in h and len(h)<MAX_COLS)
    return h+[v]
def select(a):
    fields(a,('table','conditions','combine'))
    h,r=table(a['table']);c=a['conditions'];need(type(c) is list and 1<=len(c)<=20 and a['combine'] in ('all','any'))
    tests=[]
    for f in c:
        fields(f,('field','op'),('value',))
        i=field(h,f['field']);op=f['op'];v=f.get('value')
        need(op in ('eq','ne','lt','le','gt','ge','in','is_null','not_null'))
        if op in ('is_null','not_null'):need('value' not in f)
        else:need('value' in f)
        if op=='in':need(type(v) is list and 1<=len(v)<=100 and all(scalar(x) for x in v))
        elif op not in ('is_null','not_null'):
            need(scalar(v))
            if op in ('lt','le','gt','ge'):need(num(v) or type(v) is str)
        tests.append((i,op,v))
    def matches(x,op,v):
        if op=='is_null':return x is None
        if op=='not_null':return x is not None
        if op=='eq':return same(x,v)
        if op=='ne':return not same(x,v)
        if op=='in':return any(same(x,z) for z in v)
        if tagged(x)[0]!=tagged(v)[0]:return False
        return {'lt':lambda:x<v,'le':lambda:x<=v,'gt':lambda:x>v,'ge':lambda:x>=v}[op]()
    use=all if a['combine']=='all' else any
    keep=[(i,row) for i,row in enumerate(r) if use(matches(row[j],op,v) for j,op,v in tests)]
    return result(h,[row for _,row in keep],[i for i,_ in keep])
def sort(a):
    fields(a,('table','keys'))
    h,r=table(a['table']);keys=a['keys'];need(type(keys) is list and 1<=len(keys)<=8)
    ks=[]
    for k in keys:
        fields(k,('field','type','direction','nulls'))
        i=field(h,k['field']);kind=k['type'];need(kind in ('number','text','bool') and k['direction'] in ('asc','desc') and k['nulls'] in ('first','last'))
        need(all(row[i] is None or tagged(row[i])[0]==kind for row in r))
        ks.append((i,k['direction'],k['nulls']))
    need(len({i for i,_,_ in ks})==len(ks))
    def compare(a,b):
        for i,d,n in ks:
            x,y=a[1][i],b[1][i]
            if x is None or y is None:
                if x is y:continue
                return (-1 if x is None else 1)*(1 if n=='first' else -1)
            if x!=y:return (1 if x>y else -1)*(1 if d=='asc' else -1)
        return 0
    ordered=sorted(enumerate(r),key=cmp_to_key(compare))
    return result(h,[row for _,row in ordered],[i for i,_ in ordered])
def derive(a):
    fields(a,('table','left','right','op','output','zero_division'))
    h,r=table(a['table']);i,j=field(h,a['left']),field(h,a['right']);out=newcol(h,a['output'])
    op=a['op'];need(op in ('add','subtract','multiply','divide') and a['zero_division'] in ('refuse','null'))
    rows=[];missing=zero=0
    for row in r:
        x,y=row[i],row[j];need((x is None or num(x)) and (y is None or num(y)))
        if x is None or y is None:v=None;missing+=1
        elif op=='divide' and y==0:need(a['zero_division']=='null');v=None;zero+=1
        else:
            v={'add':lambda:x+y,'subtract':lambda:x-y,'multiply':lambda:x*y,'divide':lambda:x/y}[op]()
            need(num(v))
        rows.append(row+[v])
    ans=result(out,rows);ans.update(missing_inputs=missing,zero_denominators=zero);return ans
def grouped_window(a,rolling):
    fields(a,('table','group_by','measure','output','missing')+ (('window','min_periods','statistic') if rolling else ()))
    h,r=table(a['table']);g=indices(h,a['group_by'],True);m=field(h,a['measure']);hh=newcol(h,a['output'])
    need(a['missing'] in ('skip','propagate'))
    if rolling:
        w,p=a['window'],a['min_periods'];need(type(w) is int and type(p) is int and 1<=p<=w<=1000 and a['statistic'] in ('sum','mean','min','max'))
    else:w,p=1000,1
    groups={};rows=[]
    for row in r:
        key=tuple(tagged(row[i]) for i in g);v=row[m];need(v is None or num(v))
        if key not in groups:need(len(groups)<200);groups[key]=deque(maxlen=w)
        q=groups[key];q.append(v)
        values=[x for x in q if x is not None]
        if len(values)<p or (a['missing']=='propagate' and len(values)!=len(q)):out=None
        elif not rolling or a['statistic']=='sum':out=math.fsum(values)
        elif a['statistic']=='mean':out=math.fsum(values)/len(values)
        elif a['statistic']=='min':out=min(values)
        else:out=max(values)
        need(out is None or num(out));rows.append(row+[out])
    ans=result(hh,rows);ans['group_count']=len(groups);return ans
def running(a):return grouped_window(a,False)
def rolling(a):return grouped_window(a,True)
def quality(a):
    fields(a,('table','key_columns','required_columns'))
    h,r=table(a['table']);k=indices(h,a['key_columns']);req=indices(h,a['required_columns'],True)
    missing_key=[];missing_required=[];counts=[0]*len(req);keys={}
    for i,row in enumerate(r):
        absent=[h[j] for n,j in enumerate(req) if row[j] is None]
        for n,j in enumerate(req):
            if row[j] is None:counts[n]+=1
        if absent:missing_required.append({'index':i,'columns':absent})
        if any(row[j] is None for j in k):missing_key.append(i);continue
        key=tuple(tagged(row[j]) for j in k)
        keys.setdefault(key,[]).append(i)
    duplicates=[{'key':[r[ixs[0]][j] for j in k],'indices':ixs} for ixs in keys.values() if len(ixs)>1]
    return {'rows':len(r),'distinct_complete_keys':len(keys),'missing_key_indices':missing_key,'duplicate_groups':duplicates,'missing_required':missing_required,'missing_counts':dict(zip(a['required_columns'],counts)),'valid':not(missing_key or duplicates or missing_required)}
OPERATIONS={'table.filter_conditions':select,'table.sort_stable':sort,'table.derive_numeric':derive,'table.group_running_sum':running,'table.group_rolling_summary':rolling,'table.key_quality':quality}
