"""Independent exact direct contribution and cancellation identities."""
import json,random,math
from fractions import Fraction as F
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
from linear_contrast import evaluate
from sparse_linear_contrast import sparse
from linear_contrast_display import units
def main():
 r=random.Random(2018);full=sparse_checks=wrong=offset=permutations=0
 for i in range(180):
    n=1+i%32;ids=[f'R{j}' for j in range(n)];v=[F(r.randrange(-9,10),r.randrange(1,8)) for _ in ids];w=[F(r.randrange(-4,5),r.randrange(1,5)) for _ in ids]
    data=dict(rows=[dict(id=k,value=str(x)) for k,x in zip(ids,v)],contrasts=[dict(id='C',weights=dict(zip(ids,map(str,w))))])
    x=evaluate(data)['contrasts'][0];terms=[a*b for a,b in zip(v,w)];a=sum((abs(t) for t in terms),F(0));t=sum(terms,F(0));pos=(a+t)/2;neg=(t-a)/2;ws=sum(w,F(0));cancel=2*min(pos,-neg)/a if a else None
    expected=[str(t),str(pos),str(neg),str(a),str(ws),ws==0,str(cancel) if cancel is not None else None,list(map(str,terms))]
    assert [x[k] for k in ('total','positive','negative','absolute','weight_sum','offset_invariant','cancellation_fraction','contributions')]==expected;full+=7+n
    shifted={**data,'rows':[dict(id=k,value=str(x+3)) for k,x in zip(ids,v)]};assert F(evaluate(shifted)['contrasts'][0]['total'])-t==3*ws;offset+=1
    perm={**data,'rows':data['rows'][::-1]};assert evaluate(perm)['contrasts'][0]['total']==x['total'];permutations+=1
    mask=[r.randrange(2)==0 for _ in ids];sd={**data,'rows':[dict(id=k,value=str(x)) if m else dict(id=k) for k,x,m in zip(ids,v,mask)],'places':2,'mode':'half_even'}
    y=sparse(sd)['contrasts'][0];knowns=[];states=[]
    for a,b,known in zip(v,w,mask):
        if not b:knowns.append(F(0));states.append('zero_weight')
        elif known:knowns.append(a*b);states.append('observed')
        else:knowns.append(None);states.append('undetermined')
    z=[x for x in knowns if x is not None];total=sum(z,F(0)) if z else None;complete=len(z)==n;fmt=lambda x:str(x) if x is not None else None
    assert y['contributions']==list(map(fmt,knowns)) and y['contribution_states']==states
    assert (y['known_total'],y['total'],y['complete'],y['determined_contributions'],y['observed_nonzero_weight'],y['zero_weight_count'])==(fmt(total),fmt(total) if complete else None,complete,len(z),states.count('observed'),states.count('zero_weight'))
    sparse_checks+=2*n+6
    if not complete:wrong+=1
 float_loss=0
 for i in range(60):
    a=F(999999999999-i);b=F(1,999999999999);d=dict(rows=[dict(id='A',value=str(a)),dict(id='B',value=str(b)),dict(id='C',value=str(a))],contrasts=[dict(id='C',weights={'A':'1','B':'1','C':'-1'})])
    assert evaluate(d)['contrasts'][0]['total']==str(b)
    if (float(a)+float(b))-float(a)==0:float_loss+=1
 assert float_loss==60
 dc=0
 with localcontext() as ctx:
    ctx.prec=80
    for a in range(-25,25):
        for den in (2,3,7,25):
            for p in (0,2,18):
                for mode,rounding in [('half_even',ROUND_HALF_EVEN),('half_up',ROUND_HALF_UP)]:
                    assert units(F(a,den),p,mode)==int((Decimal(a)*Decimal(10)**p/Decimal(den)).quantize(Decimal(1),rounding=rounding));dc+=1
 return dict(cases=180,full_fields=full,sparse_fields=sparse_checks,naive_zero_imputation_errors=wrong,offset_identities=offset,permutation_controls=permutations,float_cancellation_errors=float_loss,decimal_checks=dc,mismatches=0,scope='Independent exact supplied abstract contrast arithmetic; no fitted weights, people scoring, inference, prediction, financial or physical interpretation.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
