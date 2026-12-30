from pathlib import Path
from fractions import Fraction
import json,random
A='data.derive_numeric';B='data.group_share';pos=[];neg=[]
def eq(a,b):return type(a) is bool and type(b) is bool and a==b or type(a) is not bool and type(b) is not bool and a==b
def derive(rows,left_column,right_column,operation,destination):
 out=[];states=[];l=left_column;r=right_column;d=destination
 for q in rows:
  v=dict(q)
  if l not in q or r not in q:state='MISSING'
  elif q[l] is None or q[r] is None:state='NULL';v[d]=None
  elif operation=='divide' and q[r]==0:state='ZERO_DENOMINATOR';v[d]=None
  else:
   x,y=Fraction(q[l]),Fraction(q[r]);values={'add':x+y,'subtract':x-y,'multiply':x*y};v[d]=float(x/y if operation=='divide' else values[operation]);state='VALUE'
  out.append(v);states.append(state)
 return dict(rows=out,states=states)
def share(rows,group_keys,value,destination):
 out=[];states=[];groups=[];v=value;g=group_keys;d=destination
 def key(r):return [r[c] for c in g]
 def same(a,b):return all(eq(x,y) for x,y in zip(a,b))
 def members(k):return [q for q in rows if same(k,key(q))]
 for q in rows:
  k=key(q);m=members(k);x=[r[v] for r in m if v in r and r[v] is not None];total=sum(Fraction(y) for y in x)
  if not any(same(k,z['group']) for z in groups):groups.append(dict(group=k,total=float(total),observed=len(x),missing=sum(v not in r for r in m),nulls=sum(v in r and r[v] is None for r in m)))
  a=dict(q)
  if v not in q:state='MISSING'
  elif q[v] is None:state='NULL';a[d]=None
  elif not total:state='ZERO_TOTAL';a[d]=None
  else:state='VALUE';a[d]=float(Fraction(q[v])/total)
  out.append(a);states.append(state)
 return dict(rows=out,states=states,groups=groups)
def add(route,args):pos.append(dict(route=route,args=args,expected=(derive if route==A else share)(**args)))
def bad(route,args):neg.append(dict(route=route,args=args))
R=random.Random(1231)
for i in range(44):
 rows=[{k:R.choice([None,0,1,-2,3,7.5]) for k in ('x','y') if R.random()>.2} for _ in range(R.randrange(0,18))]
 add(A,dict(rows=rows,left_column='x',right_column='y',operation=['add','subtract','multiply','divide'][i%4],destination='z'))
 rows=[{'g':R.choice([True,1,'1','a','b']),'h':R.choice([0,1]),**({'v':R.choice([None,0,1,2,3,7.5])} if R.random()>.2 else {})} for _ in range(R.randrange(0,18))]
 add(B,dict(rows=rows,group_keys=['g','h'],value='v',destination='z'))
for op in ['add','subtract','multiply','divide']:
 add(A,dict(rows=[{'x':0,'y':0},{'x':None,'y':2},{'x':4},{'x':2,'y':-4}],left_column='x',right_column='y',operation=op,destination='z'))
add(A,dict(rows=[{'x':1,'y':2}]*1000,left_column='x',right_column='y',operation='multiply',destination='z'))
add(B,dict(rows=[{'g':1,'v':1}]*1000,group_keys=['g'],value='v',destination='z'))
add(A,dict(rows=[{**{f'c{i}':i for i in range(61)},'x':2,'y':3}],left_column='x',right_column='y',operation='multiply',destination='z'))
add(B,dict(rows=[{**{f'c{i}':i for i in range(61)},'g':1,'v':3}],group_keys=['g'],value='v',destination='z'))
da=dict(rows=[{'x':2,'y':3}],left_column='x',right_column='y',operation='multiply',destination='z')
for c in [dict(operation='power'),dict(destination='x'),dict(rows=[{'x':True,'y':2}]),dict(rows=[{'x':'2'}]),dict(rows=[{'z':0}]),dict(rows=[{'x':1e12,'y':2}]),dict(rows=[{f'c{i}':i for i in range(64)}])]:bad(A,{**da,**c})
sa=dict(rows=[{'g':1,'v':3}],group_keys=['g'],value='v',destination='z')
for c in [dict(group_keys=['g','g']),dict(destination='v'),dict(value='g'),dict(rows=[{'g':None,'v':3}]),dict(rows=[{'g':1,'v':-1}]),dict(rows=[{'g':1,'v':True}]),dict(rows=[{'g':1,'v':3,'z':0}]),dict(rows=[{f'c{i}':i for i in range(64)}])]:bad(B,{**sa,**c})
# order report workflow: line amount, grouped numeric share, grouped totals, two CSVs.
rows=[{'sku':'A1','dept':'A','qty':2,'price':5},{'sku':'A2','dept':'A','qty':3,'price':10},{'sku':'B1','dept':'B','qty':4,'price':2},{'sku':'B2','dept':'B','qty':0,'price':2}]
steps=[dict(id='derive',route=A,arguments=dict(rows=rows,left_column='qty',right_column='price',operation='multiply',destination='amount')),dict(id='share',route=B,arguments=dict(rows={'$ref':'derive','path':'/rows'},group_keys=['dept'],value='amount',destination='share')),dict(id='report',route='data.group_numeric_report',arguments=dict(rows={'$ref':'derive','path':'/rows'},group_keys=['dept'],value_columns=['amount'])),dict(id='csv',route='data.csv_render',arguments=dict(rows={'$ref':'share','path':'/rows'},columns=['sku','dept','amount','share'])),dict(id='summary',route='data.csv_render',arguments=dict(rows={'$ref':'report','path':'/rows'},columns=['group_1','measure','observed','sum']))]
workflow=dict(steps=steps,expected_csv='sku,dept,amount,share\nA1,A,10,0.25\nA2,A,30,0.75\nB1,B,8,1\nB2,B,0,0\n',expected_summary='group_1,measure,observed,sum\nA,amount,2,40\nB,amount,2,8\n')
Path('execution-bridge/p10w12-cases.json').write_text(json.dumps(dict(positive=pos,negative=neg,workflow=workflow),separators=(',',':'))+'\n')
print(len(pos),len(neg),'5 workflow steps')
