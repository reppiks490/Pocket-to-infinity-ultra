# AQ08 V2 covariance input assembly
"""Offline exact covariance construction from explicitly declared uncertainties and correlations."""
import fractions as F
import json
import re
import sys
NUM=re.compile(r'[+-]?(?:[0-9]{1,12}(?:\.[0-9]{1,12})?|\.[0-9]{1,12})\Z')
NAME=re.compile(r'[A-Za-z][A-Za-z0-9_-]{0,31}\Z')
def require(ok,code):
    if not ok:raise ValueError(code)
def unique(pairs):
    d={}
    for k,v in pairs:
        require(k not in d,'duplicate_json_key');d[k]=v
    return d
def bad(_):raise ValueError('nonfinite_json')
def number(s):
    require(isinstance(s,str) and NUM.fullmatch(s),'invalid_decimal')
    return F.Fraction(s)
def dim(v,lim):
    require(isinstance(v,list) and len(v)==7 and all(type(x)==int and abs(x)<=lim for x in v),'invalid_dimension')
    return v
def name(v,seen):
    require(isinstance(v,str) and NAME.fullmatch(v) and v not in seen,'invalid_name')
    seen.add(v);return v
def fraction(v):return f'{v.numerator}/{v.denominator}'
def decimal12(v):
    # Long division; emit a terminating exact representation only within
    # the prior CLI's integer/fraction digit constraints. Never round.
    n=abs(v.numerator);d=v.denominator
    integer,rem=divmod(n,d)
    if len(str(integer))>12:return None
    digits=[]
    for _ in range(12):
        if rem==0:break
        digit,rem=divmod(rem*10,d);digits.append(str(digit))
    if rem:return None
    return ('-' if v<0 else '')+str(integer)+('.'+''.join(digits) if digits else '')
def psd(mat):
    a=[r[:] for r in mat];rank=0
    for k in range(len(a)):
        p=a[k][k];require(p>=0,'correlation_not_psd')
        if not p:
            require(all(a[k][j]==0 for j in range(k+1,len(a))),'correlation_not_psd')
            continue
        rank+=1
        for i in range(k+1,len(a)):
            for j in range(i,len(a)):
                v=a[i][j]-a[i][k]*a[k][j]/p
                a[i][j]=a[j][i]=v
    return rank
def calculate(p):
    require(isinstance(p,dict) and set(p)=={'inputs','outputs','correlations'},'input_shape')
    inputs=p['inputs'];outputs=p['outputs'];matrix=p['correlations']
    require(isinstance(inputs,list) and 1<=len(inputs)<=16,'input_count')
    require(isinstance(outputs,list) and 1<=len(outputs)<=8,'output_count')
    names=set();stripped=[];u=[]
    for item in inputs:
        require(isinstance(item,dict) and set(item)=={'name','dimension','standard_uncertainty'},'input_component_shape')
        v=number(item['standard_uncertainty']);require(v>=0,'negative_standard_uncertainty')
        u.append(v);stripped.append({'name':name(item['name'],names),'dimension':dim(item['dimension'],16)})
    n=len(u);positive=[i for i,v in enumerate(u) if v>0];outnames=set()
    for y in outputs:
        require(isinstance(y,dict) and set(y)=={'name','dimension','sensitivities'},'output_shape')
        name(y['name'],outnames);yd=dim(y['dimension'],16);s=y['sensitivities']
        require(isinstance(s,list) and len(s)==n,'sensitivity_shape')
        for k,v in enumerate(s):
            require(isinstance(v,dict) and set(v)=={'value','dimension'},'sensitivity_shape')
            require(dim(v['dimension'],32)==[a-b for a,b in zip(yd,stripped[k]['dimension'])],'sensitivity_dimension_mismatch')
            number(v['value'])
    require(isinstance(matrix,list) and len(matrix)==n and all(isinstance(r,list) and len(r)==n for r in matrix),'correlation_shape')
    r=[]
    for i,row in enumerate(matrix):
        result=[]
        for j,x in enumerate(row):
            if not u[i] or not u[j]:
                require(x is None,'zero_uncertainty_requires_null_correlation')
                result.append(None)
            else:
                v=number(x);require(-1<=v<=1,'correlation_bounds')
                require(i!=j or v==1,'correlation_diagonal')
                result.append(v)
        r.append(result)
    require(all(r[i][j]==r[j][i] for i in range(n) for j in range(n)),'correlation_asymmetry')
    rank=psd([[r[i][j] for j in positive] for i in positive])
    c=[[u[i]*u[j]*r[i][j] if r[i][j] is not None else F.Fraction(0) for j in range(n)] for i in range(n)]
    dims=[x['dimension'] for x in stripped]
    formatted=[[decimal12(v) for v in row] for row in c]
    refusal=[{'row':i,'column':j,'reason':'outside_exact_downstream_decimal_bounds'} for i in range(n) for j in range(n) if formatted[i][j] is None]
    bridge=None if refusal else {'inputs':stripped,'outputs':outputs,'covariance':formatted}
    return {'schema':'aq08.covariance-input.v1','input_names':[x['name'] for x in stripped],
            'zero_variance_inputs':[stripped[i]['name'] for i in range(n) if not u[i]],
            'covariance_exact':[[fraction(v) for v in row] for row in c],
            'covariance_dimensions':[[[a+b for a,b in zip(di,dj)] for dj in dims] for di in dims],
            'covariance_rank':rank,'correlations_positive_variance_psd':True,'multi_request':bridge,'bridge_refusals':refusal,
            'scope':'Explicit synthetic coherent-SI standard uncertainties and correlations, no inference, calibration, unit conversion or actual measurement. Bridge refuses precision loss.'}
def main():
    try:
        raw=sys.stdin.buffer.read(65537)
        require(len(raw)<=65536,'input_limit')
        p=json.loads(raw.decode('utf-8'),object_pairs_hook=unique,parse_constant=bad)
        print(json.dumps(calculate(p),sort_keys=True,allow_nan=False));return 0
    except (ValueError,UnicodeError,RecursionError,ArithmeticError) as e:
        print(json.dumps({'error':str(e)}));return 2
if __name__=='__main__':sys.exit(main())
