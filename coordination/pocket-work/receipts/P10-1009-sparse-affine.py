"""Independent sparse abstract layout observation and label ledger review."""
import sys,pathlib,json,random
from fractions import Fraction as F
from decimal import Decimal,localcontext,ROUND_HALF_EVEN,ROUND_HALF_UP
from collections import Counter,defaultdict
sys.path.insert(0,str(pathlib.Path(sys.argv[1])))
from sparse_affine import evaluate
rng=random.Random(1009);fields=rows=complete=refusals=0
def fmt(x,n,mode):
 with localcontext() as ctx:
  ctx.prec=180
  d=(Decimal(x.numerator)/Decimal(x.denominator)).quantize(Decimal(1).scaleb(-n),rounding=ROUND_HALF_EVEN if mode=="half_even" else ROUND_HALF_UP)
  return format(abs(d) if not d else d,"f")
for j in range(72):
 n=[0,2,32][j%3];mode=['half_even','half_up'][(j//3)%2]
 a,b,c,d,t,u=[F(rng.randint(-8,8),rng.randint(1,11)) for _ in range(6)] if j%6 else [F(x) for x in [0,0,0,0,3,1]]
 items=[];expect=[]
 for i in range(64):
  rec={'id':f'R{i:02d}'};states={};vals={}
  for k in ('x','y'):
   s=['absent','null','blank','invalid','observed'][(i+j+(0 if k=='x' else 2))%5] if i<25 else 'observed'
   states[k]=s
   if s=='observed':
    v=F(rng.randint(-20,20),100);rec[k]=str(v);vals[k]=v
   elif s!='absent':rec[k]=None if s=='null' else ' \t' if s=='blank' else True if i%2 else '1/0'
  items.append(rec);expect.append((states,vals))
 q=dict(matrix=[[str(a),str(b),str(t)],[str(c),str(d),str(u)]],items=items,places=n,mode=mode);r=evaluate(q)
 groups=defaultdict(list);exact={};totals={k:Counter() for k in ('x','y')}
 for raw,(states,vals),out in zip(items,expect,r["records"]):
  assert out['id']==raw['id'];fields+=1;rows+=1
  for k in ('x','y'):
   s=states[k];totals[k][s]+=1;assert out[k+'_state']==s and out[k]==(str(vals[k]) if k in vals else None)
   assert out[k+'_raw_json']==(json.dumps(raw[k],ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False) if k in raw else None);fields+=3
  if len(vals)==2:
   x,y=vals['x'],vals['y'];v=(a*x+b*y+t,c*x+d*y+u);label=tuple(fmt(k,n,mode) for k in v);exact[raw['id']]=v;groups[label].append(raw['id']);complete+=1
   assert tuple(map(F,out['transformed']))==v and out['display']==list(label) and tuple(map(F,out['display_minus_exact']))==(F(label[0])-v[0],F(label[1])-v[1]);fields+=3
  else:assert out['transformed'] is out['display'] is out['display_minus_exact'] is None;fields+=3
 assert r['complete']==len(exact) and r['incomplete']==64-len(exact) and r['declared']==64
 assert r['coordinate_states']=={k:{s:totals[k][s] for s in ('absent','null','blank','invalid','observed')} for k in ('x','y')}
 assert r['display_collisions']==[dict(display=list(k),ids=v) for k,v in groups.items() if len({exact[i] for i in v})>1]
 assert r['distinct_exact_points']==len(set(exact.values())) and r['distinct_display_points']==len(groups);fields+=7
good=dict(matrix=[['1','0','0'],['0','1','0']],items=[{'id':'a','x':'0','y':'0'}],places=0,mode='half_even')
for bad in [dict(good,items=[]),dict(good,items=[{'id':'a'}]*2),dict(good,items=[{'id':'x','foo':'0'}]),dict(good,items=[{'id':'x y'}]),dict(good,mode='floor'),dict(good,places=True),dict(good,items=[{'id':str(i)} for i in range(65)])]:
 try:evaluate(bad)
 except ValueError:refusals+=1
 else:raise AssertionError('expected refusal')
print(json.dumps(dict(workloads=72,rows=rows,complete=complete,field_assertions=fields,refusals=refusals,scope='abstract sparse observations; pure evaluator only')))
