import json,sys,hashlib,math
from fractions import Fraction as F
from pathlib import Path
from rational_dot import rational_dot
from transform_ops import derive,running
cases=[]
def pair(x):
 f=F(x);return [str(f.numerator),str(f.denominator)]
def run(id,rows,expected):
 a=dict(left=[pair(x) for x,y in rows],right=[pair(y) for x,y in rows])
 exact=rational_dot(a);ex=F(int(exact['numerator']),int(exact['denominator']))
 t=dict(headers=['quantity','scale'],rows=[[float(F(x)),float(F(y))] for x,y in rows])
 d=derive(dict(table=t,left='quantity',right='scale',op='multiply',output='product',zero_division='refuse'))
 s=running(dict(table=d['table'],group_by=[],measure='product',output='total',missing='skip'))
 approx=s['table']['rows'][-1][-1]
 want=F(expected);passed=ex==want and math.isclose(approx,float(want),rel_tol=1e-15,abs_tol=1e-15)
 cases.append(dict(id=id,args=a,expected_exact=str(want),actual_exact=str(ex),approximate=approx,approximate_error=float(F.from_float(approx)-want),pass_=passed,grade='exact result plus approximate comparison within stated tolerance'))
run('decimal-cancellation',[('0.1','0.2'),('-0.02','1')],'0')
run('high-magnitude-cancellation',[('1000000000','999'),('1/3','1/3'),('-1000000000','999')],'1/9')
run('decimal-range-total',[('0.1','3'),('0.2','3')],'9/10')
run('alternating-signed-fractions',[('1/3','3'),('-1/7','7'),('5/12','3'),('1/4','1')],'3/2')
assert cases[0]['approximate']!=0 # exact vs approximate distinction, not a general defect
naive=0.0
for x,y in [('1000000000','999'),('1/3','1/3'),('-1000000000','999')]:naive+=float(F(x))*float(F(y))
assert naive!=float(F(1,9))
# Intermediate prefix exceeds 1e12 even though final sum is within bound: intended refusal.
a=dict(left=[['1000000000','1'],['1','3'],['-1000000000','1']],right=[['1000','1'],['1','3'],['1000','1']])
exact=rational_dot(a)
t=dict(headers=['quantity','scale'],rows=[[1e9,1e3],[1/3,1/3],[-1e9,1e3]])
try:
 d=derive(dict(table=t,left='quantity',right='scale',op='multiply',output='product',zero_division='refuse'))
 running(dict(table=d['table'],group_by=[],measure='product',output='total',missing='skip'));approx='accepted'
except ValueError:approx='refused'
actual=dict(exact=exact['numerator']+'/'+exact['denominator'],approximate_prefix=approx)
expected=dict(exact='1/9',approximate_prefix='refused')
cases.append(dict(id='intermediate-cap',args=a,expected=expected,actual=actual,pass_=actual==expected))
# Exact path lacks blank policy; approximate table path explicitly marks missing product.
try:rational_dot(dict(left=[None],right=[['1','1']]));ref='accepted'
except ValueError:ref='refused'
r=derive(dict(table=dict(headers=['quantity','scale'],rows=[[None,1],[0,1]]),left='quantity',right='scale',op='multiply',output='product',zero_division='refuse'))
observed=dict(exact=ref,approximate=[x[-1] for x in r['table']['rows']],missing_inputs=r['missing_inputs'])
expected=dict(exact='refused',approximate=[None,0],missing_inputs=1)
cases.append(dict(id='blank-versus-zero',expected=expected,actual=observed,pass_=observed==expected))
print(json.dumps(dict(target_commit='daefae5d82e2f06337748607a132e0c2f0482b16',target_sha256={f:hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in ['rational_dot.py','transform_ops.py']},python=sys.version,scope='explicit fixed arithmetic only, no workbook spreadsheet formula or external references',cases=cases,passed=sum(c['pass_'] for c in cases)),indent=2));sys.exit(not all(c['pass_'] for c in cases))
