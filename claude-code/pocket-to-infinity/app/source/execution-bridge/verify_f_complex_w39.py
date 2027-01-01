import json,math,cmath,pathlib
from pocket_executor import Executor
e=Executor();assert len(e.routes)==855
cases=[]
ops={'imabs':abs,'imaginary':lambda z:z.imag,'imargument':cmath.phase,'imconjugate':lambda z:z.conjugate(),'imcos':cmath.cos,'imcosh':cmath.cosh,'imcot':lambda z:1/cmath.tan(z),'imcsc':lambda z:1/cmath.sin(z),'imcsch':lambda z:1/cmath.sinh(z),'imdiv':lambda z,w:z/w,'imexp':cmath.exp,'imln':cmath.log,'imlog10':cmath.log10,'imlog2':lambda z:cmath.log(z)/math.log(2),'impower':lambda z,n:z**n,'improduct':lambda z,w:z*w,'imreal':lambda z:z.real,'imsec':lambda z:1/cmath.cos(z),'imsech':lambda z:1/cmath.cosh(z),'imsin':cmath.sin,'imsinh':cmath.sinh,'imsqrt':cmath.sqrt,'imsub':lambda z,w:z-w,'imsum':lambda z,w:z+w,'imtan':cmath.tan}
def ck(n,args,expected=None,status='EXECUTED'):
 k='sheet.'+n;r=e.run(k,{'args':args},'execute');assert r['status']==status,(k,args,r)
 if status=='EXECUTED':
  v=r['result']['value'];got=complex(v.replace('i','j')) if isinstance(v,str) else complex(v); assert cmath.isclose(got,expected,abs_tol=1e-10,rel_tol=1e-10),(k,args,got,expected)
 cases.append({'route':k,'arguments':{'args':args},'status':status,'attempted':r['attempted'],'result':r.get('result')})
for n,op in ops.items():
 for st in ['1+2i','3-4i','-2+1i']:
  z=complex(st.replace('i','j')); args=[st]; vals=[z]
  if n in ['imdiv','improduct','imsub','imsum']:args+=['1-2i'];vals+=[1-2j]
  if n=='impower':args+=[2];vals+=[2]
  ck(n,args,op(*vals))
 ck(n,[],status='REFUSED')
 ck(n,[{}],status='REFUSED')
# invalid numerical inputs and bounded exponent checks.
ck('imabs',['not a number'],status='REFUSED');ck('impower',['1+2i',33],status='REFUSED')
ck('imdiv',['1+2i','0'],status='REFUSED');ck('imln',['0'],status='REFUSED')
pathlib.Path('F_COMPLEX_W39_PY.json').write_text(json.dumps(cases,indent=2))
print(len(cases),'cases; 75 independent cmath comparisons, 54 refusals')
