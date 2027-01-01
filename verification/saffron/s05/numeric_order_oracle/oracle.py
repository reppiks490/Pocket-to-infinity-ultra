"""Independent merge inversion counts and frequency/reversal identities."""
import itertools,json,collections,random
from fractions import Fraction as F
from order_audit import evaluate
from sparse_order_audit import sparse
def merge(a):
    if len(a)<2:return a,0
    h=len(a)//2;l,x=merge(a[:h]);r,y=merge(a[h:]);i=j=0;out=[];k=x+y
    while i<len(l) and j<len(r):
        if l[i][0]<=r[j][0]:out.append(l[i]);i+=1
        else:out.append(r[j]);j+=1;k+=len(l)-i
    return out+l[i:]+r[j:],k
def ref(a):
    v=[(F(x),i) for i,x in enumerate(a) if x is not None];n=len(v);p=n*(n-1)//2
    s,g=merge(v);c=collections.Counter(x for x,i in v);e=sum(k*(k-1)//2 for k in c.values());l=p-e-g
    return p,l,e,g,str(F(g,p)) if p else None,[i for x,i in s]
def main():
    full=sp=fields=wrong=collapse=0
    for n in range(1,7):
      for a in itertools.product(('0','1','2/3'),repeat=n):
        p,l,e,g,f,s=ref(a);x=evaluate({'values':list(a)})
        assert (x['pairs'],x['less'],x['equal'],x['greater'],x['inversion_fraction'],x['stable_sorted_indices'])==(p,l,e,g,f,s)
        rev=evaluate({'values':list(reversed(a))});assert rev['greater']==l and rev['equal']==e
        full+=1;fields+=8
    for n in range(1,8):
      for a in itertools.product(('0','1',None),repeat=n):
        p,l,e,g,f,s=ref(a);x=sparse({'positions':[{} if v is None else {'value':v} for v in a]});declared=n*(n-1)//2
        assert (x['observed_pairs'],x['observed_less'],x['observed_equal'],x['observed_greater'],x['observed_inversion_fraction'],x['observed_sorted_indices'])==(p,l,e,g,f,s)
        assert x['pair_coverage']==(str(F(p,declared)) if declared else None)
        assert x['full_greater']==(g if None not in a else None)
        if p and p!=declared and g:assert str(F(g,declared))!=f;wrong+=1
        sp+=1;fields+=8
    for i in range(60):
        a=999999999999-i;v=[str(a),f'{a-1}.999999999999']
        assert evaluate({'values':v})['greater']==1 and ref(v)[3]==1
        if float(v[0])==float(v[1]):collapse+=1
    assert collapse==60
    r=random.Random(2118);offset=0
    for i in range(120):
        a=[F(r.randrange(-9,10),r.randrange(1,9)) for _ in range(1+i%128)]
        x=evaluate({'values':list(map(str,a))});y=evaluate({'values':[str(v+7) for v in a]})
        assert [x[k] for k in ('less','equal','greater','stable_sorted_indices')]==[y[k] for k in ('less','equal','greater','stable_sorted_indices')];offset+=1
    assert evaluate({'values':list(map(str,range(128,0,-1)))})['greater']==8128
    return dict(full_sequences=full,sparse_sequences=sp,exact_fields=fields,wrong_denominator_cases=wrong,float_collapses=collapse,offset_cases=offset,max_pairs=8128,mismatches=0,scope='Exact abstract numeric order and stable merge oracle; no ranking people, inference, time, physical or financial use.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
