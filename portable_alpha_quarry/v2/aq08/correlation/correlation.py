# AQ08 V2 output correlation receipt
"""Exact normalized covariance receipt, offline ordinary synthetic scope."""
import decimal as D
import fractions as F
import json
import re
import sys

KEYS={'input_names','output_names','output_dimensions','covariance_exact','covariance_dimensions',
      'input_covariance_psd','input_covariance_rank','output_covariance_psd','output_covariance_rank',
      'standard_uncertainties_decimal_34sig','scope'}
SCOPE='First-order multi-output propagation only; coherent SI numerical inputs and caller-provided sensitivity rows, no coverage, model validity or calibration claim.'
def require(ok,reason):
    if not ok:raise ValueError(reason)
def names(x,limit):
    return (isinstance(x,list) and 1<=len(x)<=limit and all(isinstance(v,str) and re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,31}',v) for v in x) and len(set(x))==len(x))
def dim(x,lim):
    return isinstance(x,list) and len(x)==7 and all(type(v)==int and abs(v)<=lim for v in x)
def ratio(v):
    require(isinstance(v,str) and re.fullmatch(r'-?(0|[1-9][0-9]{0,127})/[1-9][0-9]{0,127}',v),'invalid_rational')
    x=F.Fraction(v)
    require(v==q(x),'noncanonical_rational')
    return x
def q(x):return str(x.numerator)+'/'+str(x.denominator)
def root(x):
    with D.localcontext() as c:
        c.prec=70
        y=(D.Decimal(x.numerator)/D.Decimal(x.denominator)).sqrt()
        c.prec=34
        return +y
def square(x,n):
    return isinstance(x,list) and len(x)==n and all(isinstance(r,list) and len(r)==n for r in x)
def psd_rank(c):
    # Eliminate symmetric pivots exactly. A zero pivot may not carry nonzero cross terms.
    work=[r[:] for r in c];rank=0
    for k in range(len(c)):
        p=work[k][k]
        require(p>=0,'not_psd')
        if not p:
            require(all(work[k][j]==0 for j in range(k+1,len(c))),'not_psd')
            continue
        rank+=1
        for i in range(k+1,len(c)):
            for j in range(i,len(c)):
                work[i][j]=work[j][i]=work[i][j]-work[i][k]*work[k][j]/p
    return rank
def calculate(p):
    require(isinstance(p,dict) and set(p)==KEYS,'receipt_shape')
    require(p['scope']==SCOPE,'unknown_receipt_scope')
    xs=p['input_names'];ys=p['output_names'];dims=p['output_dimensions']
    require(names(xs,16) and names(ys,8),'names')
    n=len(ys)
    require(isinstance(dims,list) and len(dims)==n and all(dim(d,16) for d in dims),'output_dimensions')
    pair=p['covariance_dimensions']
    require(square(pair,n),'pair_dimension_shape')
    for i in range(n):
        for j in range(n):
            require(dim(pair[i][j],32) and pair[i][j]==[a+b for a,b in zip(dims[i],dims[j])],'pair_dimension_mismatch')
    r=p['covariance_exact']
    require(square(r,n),'covariance_shape')
    c=[[ratio(v) for v in row] for row in r]
    require(all(c[i][j]==c[j][i] for i in range(n) for j in range(n)),'covariance_asymmetry')
    rank=psd_rank(c)
    ir=p['input_covariance_rank'];orr=p['output_covariance_rank']
    require(p['input_covariance_psd'] is True and p['output_covariance_psd'] is True,'psd_claim')
    require(type(ir)==int and type(orr)==int and 0<=rank==orr<=ir<=len(xs),'rank_claim')
    std=p['standard_uncertainties_decimal_34sig']
    require(isinstance(std,list) and len(std)==n,'std_shape')
    for i,v in enumerate(std):
        require(isinstance(v,str) and v==str(root(c[i][i])),'std_display_mismatch')
    rows=[]
    for i in range(n):
        row=[]
        for j in range(n):
            if not c[i][i] or not c[j][j]:
                row.append({'status':'undefined_zero_variance','sign':None,'squared_exact':None,'decimal_34sig':None})
            else:
                rho2=c[i][j]**2/(c[i][i]*c[j][j])
                require(0<=rho2<=1,'impossible_correlation')
                sign=(c[i][j]>0)-(c[i][j]<0)
                display=root(rho2)
                if sign<0:display=display.copy_negate()
                row.append({'status':'defined','sign':sign,'squared_exact':q(rho2),'decimal_34sig':str(display)})
        rows.append(row)
    return {'schema':'aq08.output-correlation.v1','output_names':ys,'correlation_dimensions':[0]*7,
            'correlations':rows,'validated_output_covariance_rank':rank,
            'zero_variance_outputs':[ys[i] for i in range(n) if not c[i][i]],
            'scope':'Exact normalized supplied covariance; not proof of source authenticity, input rank, calibration, statistical inference or measured effects.'}
def unique(pairs):
    d={}
    for k,v in pairs:
        require(k not in d,'duplicate_json_key')
        d[k]=v
    return d
def bad(_):raise ValueError('nonfinite_json')
def main():
    try:
        raw=sys.stdin.buffer.read(65537)
        require(len(raw)<=65536,'input_limit')
        p=json.loads(raw.decode('utf-8'),object_pairs_hook=unique,parse_constant=bad)
        print(json.dumps(calculate(p),sort_keys=True,allow_nan=False));return 0
    except (ValueError,UnicodeError,RecursionError,ArithmeticError) as e:
        print(json.dumps({'error':str(e)}));return 2
if __name__=='__main__':sys.exit(main())
