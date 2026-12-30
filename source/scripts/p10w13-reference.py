from pathlib import Path
from fractions import Fraction
import json,random
A='data.numeric_bounds_check';B='data.group_total_check';pos=[];neg=[]
def bounds(rows,bounds):
 errors=[]
 for c in sorted(bounds):
  s=bounds[c]
  for i,q in enumerate(rows):
   reason='MISSING' if c not in q and not s['allow_missing'] else 'NULL' if c in q and q[c] is None and not s['allow_null'] else None
   if c in q and q[c] is not None:
    x=q[c];reason='TYPE' if type(x) not in (int,float) else 'BELOW_MIN' if x<s['min'] else 'ABOVE_MAX' if x>s['max'] else None
   if reason:errors.append(dict(row=i,column=c,reason=reason,value=q.get(c)))
 keep=[i for i in range(len(rows)) if not any(e['row']==i for e in errors)]
 return dict(valid=not errors,row_count=len(rows),accepted_indices=keep,accepted_rows=[rows[i] for i in keep],violations=errors)
def eq(a,b):return a==b and (isinstance(a,bool)==isinstance(b,bool))
def total(rows,expected_rows,group_keys,value,expected_value,tolerance):
 keys=[];out=[];names=[f'group_{i+1}' for i in range(len(group_keys))]
 def key(r):return [r[c] for c in group_keys]
 def same(a,b):return all(eq(x,y) for x,y in zip(a,b))
 for q in rows+expected_rows:
  k=key(q)
  if not any(same(k,z) for z in keys):keys.append(k)
 for k in keys:
  rr=[q for q in rows if same(k,key(q))];tt=[q for q in expected_rows if same(k,key(q))]
  x=[Fraction(q[value]) for q in rr if value in q and q[value] is not None];missing=sum(value not in q for q in rr);nulls=sum(value in q and q[value] is None for q in rr)
  observed=float(sum(x)) if x else None;expected=tt[0][expected_value] if tt else None;delta=None
  if not tt:state='UNEXPECTED_GROUP'
  elif not rr:state='NO_ROWS'
  elif missing or nulls:state='INCOMPLETE'
  else:
   delta=float(sum(x)-Fraction(expected));state='BALANCED' if abs(delta)<=tolerance else 'MISMATCH'
  out.append({**dict(zip(names,k)),**dict(row_count=len(rr),observed=len(x),missing=missing,nulls=nulls,observed_sum=observed,expected=expected,delta=delta,status=state)})
 return dict(balanced=bool(out) and all(q['status']=='BALANCED' for q in out),group_columns=dict(zip(names,group_keys)),rows=out)
def add(route,args):pos.append(dict(route=route,args=args,expected=(bounds if route==A else total)(**args)))
def bad(route,args):neg.append(dict(route=route,args=args))
rule=lambda low,high,missing=False,null=False:dict(min=low,max=high,allow_missing=missing,allow_null=null)
R=random.Random(742)
for i in range(40):
 rr=[{c:R.choice([None,True,False,'1',-3,0,1,3,7.5]) for c in ('x','y') if R.random()>.25} for _ in range(R.randrange(0,14))]
 add(A,dict(rows=rr,bounds={'x':rule(0,3,i%2==0,i%3==0),'y':rule(-3,7.5,i%3==0,i%2==0)}))
 keys=[(True,'a'),(1,'a'),('1','a'),(0,'b'),('b','c')]
 rr=[{**dict(g=k,h=h),**({'v':R.choice([None,0,1,-2,7.5])} if R.random()>.2 else {})} for k,h in [R.choice(keys) for _ in range(R.randrange(0,14))]]
 ee=[dict(g=k,h=h,total=R.choice([0,1,3,7.5])) for k,h in R.sample(keys,R.randrange(0,6))]
 add(B,dict(rows=rr,expected_rows=ee,group_keys=['g','h'],value='v',expected_value='total',tolerance=R.choice([0,.5,1])))
add(A,dict(rows=[{'x':0},{'x':5},{'x':-1},{'x':6},{'x':None},{}],bounds={'x':rule(0,5)}))
add(B,dict(rows=[{'g':'a','v':0},{'g':'b','v':1},{'g':'b','v':None},{'g':'c','v':2},{'g':'d','v':7}],expected_rows=[{'g':'a','total':0},{'g':'b','total':1},{'g':'d','total':5},{'g':'e','total':0}],group_keys=['g'],value='v',expected_value='total',tolerance=0))
add(A,dict(rows=[{'x':1}]*1000,bounds={'x':rule(0,2)}))
add(B,dict(rows=[{'g':1,'v':1}]*1000,expected_rows=[{'g':1,'total':1000}],group_keys=['g'],value='v',expected_value='total',tolerance=0))
add(A,dict(rows=[{f'c{i}':i for i in range(64)}],bounds={f'c{i}':rule(i,i) for i in range(64)}))
add(B,dict(rows=[],expected_rows=[],group_keys=['g'],value='v',expected_value='total',tolerance=0))
for b in [{},{'x':rule(2,1)},{'x':rule(True,2)},{'x':{'min':0,'max':2}},{'x':rule(0,2,'yes')}]:bad(A,dict(rows=[{'x':1}],bounds=b))
bad(A,dict(rows=[{}]*1000,bounds={'x':rule(0,2),'y':rule(0,2)}))
base=dict(rows=[{'g':1,'v':2}],expected_rows=[{'g':1,'total':2}],group_keys=['g'],value='v',expected_value='total',tolerance=0)
for mod in [dict(tolerance=-1),dict(group_keys=['g','g']),dict(rows=[{'g':None,'v':2}]),dict(rows=[{'g':1,'v':True}]),dict(expected_rows=[{'g':1,'total':None}]),dict(expected_rows=[{'g':1,'total':1},{'g':1,'total':2}]),dict(rows=[{'g':1,'v':1e12},{'g':1,'v':1e12}]),dict(rows=[{'g':1,'v':1e12}],expected_rows=[{'g':1,'total':-1e12}])]:bad(B,{**base,**mod})
# Real workflow: bounds and accepted-line arithmetic, account/order total audit, CSV result and rejection report.
rows=[{'id':'A1','order':'A','qty':2,'price':5},{'id':'A2','order':'A','qty':3,'price':10},{'id':'B1','order':'B','qty':4,'price':2},{'id':'B2','order':'B','qty':-1,'price':2},{'id':'C1','order':'C','qty':3,'price':1}]
expected=[{'order':'A','total':40},{'order':'B','total':10},{'order':'D','total':0}]
steps=[dict(id='bounds',route=A,arguments=dict(rows=rows,bounds={'qty':rule(0,1000),'price':rule(0,1000)})),dict(id='lines',route='data.derive_numeric',arguments=dict(rows={'$ref':'bounds','path':'/accepted_rows'},left_column='qty',right_column='price',operation='multiply',destination='amount')),dict(id='audit',route=B,arguments=dict(rows={'$ref':'lines','path':'/rows'},expected_rows=expected,group_keys=['order'],value='amount',expected_value='total',tolerance=0)),dict(id='csv',route='data.csv_render',arguments=dict(rows={'$ref':'audit','path':'/rows'},columns=['group_1','observed_sum','expected','delta','status'])),dict(id='rejects',route='data.csv_render',arguments=dict(rows={'$ref':'bounds','path':'/violations'},columns=['row','column','reason','value']))]
workflow=dict(steps=steps,expected_csv='group_1,observed_sum,expected,delta,status\nA,40,40,0,BALANCED\nB,8,10,-2,MISMATCH\nC,3,,,UNEXPECTED_GROUP\nD,,0,,NO_ROWS\n',expected_rejects='row,column,reason,value\n3,qty,BELOW_MIN,-1\n')
Path('execution-bridge/p10w13-cases.json').write_text(json.dumps(dict(positive=pos,negative=neg,workflow=workflow),separators=(',',':'))+'\n')
print(len(pos),len(neg),'5 workflow steps')
