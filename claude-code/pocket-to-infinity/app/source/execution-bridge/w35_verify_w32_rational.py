import json,random,copy,pathlib,math
from fractions import Fraction
from pocket_executor import Executor
from jsonschema import Draft202012Validator
e=Executor();assert len(e.routes)==816
S='math.rational_sum_exact';O='math.rational_order'
for k in (S,O):Draft202012Validator.check_schema(e.routes[k].input_schema)
cases=[]
def ck(route,a,status='EXECUTED'):
 r=e.run(route,a,'execute');assert r['status']==status,(r,a)
 if status=='REFUSED':assert not r['attempted']
 else:
  v=[Fraction(*p) for p in a['values']];o=r['result'];assert o['count']==len(v)
  if route==S:
   z=o['sum'];num,den=int(z['numerator']),int(z['denominator']);assert den>0 and math.gcd(num,den)==1 and Fraction(num,den)==sum(v,Fraction(0))
  else:
   order=o['ascending_indices'];assert sorted(order)==list(range(len(v))) and all((v[i],i)<=(v[j],j) for i,j in zip(order,order[1:]));groups=o['equal_groups'];assert [i for g in groups for i in g['indices']]==order
   for g in groups:
    z=g['value'];assert all(Fraction(int(z['numerator']),int(z['denominator']))==v[i] for i in g['indices'])
 cases.append({'route':route,'arguments':copy.deepcopy(a),'status':status,'result':r.get('result')})
for a in [[[1,3],[1,6],[-2,9]],[[2,3],[1,3],[2,6],[-1,9]],[[0,10],[0,1]],[[1000000000,999999937],[-1000000000,999999929]],[[1,999999937-i*2] for i in range(30)]]:
 for k in (S,O):ck(k,{'values':a})
rng=random.Random(3205)
for _ in range(30):
 v=[[rng.randrange(-1000000000,1000000001),rng.randrange(1,1000000001)] for _ in range(rng.randrange(1,30))]
 for k in (S,O):ck(k,{'values':v})
for a in [{'values':[]},{'values':[[1,0]]},{'values':[[1,-2]]},{'values':[[True,2]]},{'values':[[1.5,2]]},{'values':[['1',2]]},{'values':[[1000000001,2]]},{'values':[[1,2,3]]},{'values':[[1,2]]*31},{'values':[[1,2]],'extra':True}]:
 for k in (S,O):ck(k,a,'REFUSED')
pathlib.Path('W35_COMPUTE_W32_PY.json').write_text(json.dumps(cases,indent=2));print(len(cases),'actual Python cases, 70 executed, 20 refused')
