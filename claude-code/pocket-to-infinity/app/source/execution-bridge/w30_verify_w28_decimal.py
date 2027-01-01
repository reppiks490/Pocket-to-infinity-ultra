import json,pathlib,random,copy
from decimal import Decimal,ROUND_HALF_EVEN,ROUND_HALF_UP,ROUND_DOWN,localcontext
from pocket_executor import Executor
E=Executor();assert len(E.routes)==812
S='math.decimal_sum_exact';A='math.decimal_rounding_audit';cases=[]
def ck(route,a,expected=None,status='EXECUTED'):
 r=E.run(route,a,'execute');assert r['status']==status,(route,a,r)
 if status=='REFUSED':assert not r['attempted']
 else:
  for k,v in (expected or {}).items():assert r['result'][k]==v,(k,r)
 cases.append({'route':route,'arguments':copy.deepcopy(a),'status':status,'result':r.get('result')})
ck(S,{'values':['0.1','0.20','-0.03']},{'sum':'0.27','scale':2});ck(S,{'values':['-0.00','0.0']},{'sum':'0.00'});ck(S,{'values':['999999999.999999']*1000},{'sum':'999999999999.999000','scale':6})
for v in [[],['01'],['1e3'],['1.'],['+1'],['0.1234567'],['1\n'],[1],['1000000000']]:ck(S,{'values':v},status='REFUSED')
base={'values':['1.245','-1.255'],'reported':['1.24','-1.26'],'scale':2,'mode':'half_even','limit':10}
ck(A,base,{'valid':True});ck(A,{**base,'mode':'half_away'},{'valid':False,'mismatches':[{'index':0,'expected':'1.25','reported':'1.24','difference_units':'-1'}]});ck(A,{**base,'mode':'toward_zero'},{'valid':False,'mismatch_count':1});ck(A,{'values':['999999999.999999'],'reported':['1000000000'],'scale':0,'mode':'half_even','limit':1},{'valid':True});ck(A,{'values':['-0.004'],'reported':['0.00'],'scale':2,'mode':'half_even','limit':1},{'valid':True});ck(A,{'values':['1.1','2.2'],'reported':['0','0'],'scale':0,'mode':'half_even','limit':1},{'mismatch_count':2,'truncated':True})
for a in [{**base,'reported':['1.2','-1.26']},{**base,'reported':['1.24','-0.00']},{**base,'mode':'unknown'},{**base,'scale':7},{**base,'limit':0},{**base,'reported':['1.24']},{**base,'extra':True}]:ck(A,a,status='REFUSED')
rng=random.Random(2805);modes={'half_even':ROUND_HALF_EVEN,'half_away':ROUND_HALF_UP,'toward_zero':ROUND_DOWN}
with localcontext() as ctx:
 ctx.prec=40
 for _ in range(25):
  values=[]
  for _ in range(rng.randint(1,25)):
   n=rng.randint(-999999999,999999999);s=rng.randint(0,6);values.append(format(Decimal(n).scaleb(-s),f'.{s}f'))
  max_scale=max(len(v.partition('.')[2]) for v in values);total=sum(map(Decimal,values));ck(S,{'values':values},{'sum':format(total,f'.{max_scale}f'),'scale':max_scale})
  scale=rng.randint(0,6);mode=rng.choice(list(modes));q=Decimal(1).scaleb(-scale);rounded=[Decimal(v).quantize(q,rounding=modes[mode]) for v in values];reported=[format(x if x else abs(x),f'.{scale}f') for x in rounded];ck(A,{'values':values,'reported':reported,'scale':scale,'mode':mode,'limit':10},{'valid':True})
pathlib.Path('W30_COMPUTE_W28_PY.json').write_text(json.dumps(cases,indent=2));print(len(cases),'actual Python calls; independent Decimal reference checks')
