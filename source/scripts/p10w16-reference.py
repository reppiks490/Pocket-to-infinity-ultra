import itertools,random,json
from pathlib import Path
A='data.conditional_required';B='data.field_compare';pos=[];neg=[]
def type_eq(a,b):return a==b and (type(a)==type(b) or type(a) in [int,float] and type(b) in [int,float])
def conditional(rows,selector,match,columns):
 ids=set(range(len(rows)));missing={i for i in ids if selector not in rows[i]}
 selected={i for i in ids-missing if type_eq(rows[i][selector],match)};skipped=ids-missing-selected
 unavailable={(i,c):('MISSING' if c not in rows[i] else 'NULL') for i,c in itertools.product(selected,columns) if rows[i].get(c) is None}
 bad=missing|{i for i,c in unavailable};accepted=sorted(ids-bad);issues=[]
 for i in sorted(bad):
  if i in missing:issues.append(dict(row=i,column=selector,reason='SELECTOR_MISSING'))
  else:issues.extend(dict(row=i,column=c,reason=unavailable[i,c]) for c in columns if (i,c) in unavailable)
 return dict(valid=not bad,row_count=len(rows),matched_indices=sorted(selected),skipped_indices=sorted(skipped),accepted_rows=[rows[i] for i in accepted],accepted_indices=accepted,issues=issues)
def compare(rows,left_column,right_column,comparison,tolerance):
 accepted=[];issues=[]
 for i,r in enumerate(rows):
  e=[dict(row=i,column=c,reason='MISSING' if c not in r else 'NULL' if r[c] is None else 'TYPE') for c in [left_column,right_column] if type(r.get(c)) not in [int,float]]
  if e:issues.extend(e);continue
  x,y=r[left_column],r[right_column]
  ok={'equal':y-tolerance<=x<=y+tolerance,'less_equal':x<=y+tolerance,'greater_equal':y<=x+tolerance}[comparison]
  if ok:accepted.append(i)
  else:issues.append(dict(row=i,column=left_column,reason='COMPARISON_FAILED'))
 return dict(valid=not issues,row_count=len(rows),accepted_indices=accepted,accepted_rows=[rows[i] for i in accepted],issues=issues)
def add(route,args):pos.append(dict(route=route,args=args,expected=(conditional if route==A else compare)(**args)))
def bad(route,args):neg.append(dict(route=route,args=args))
rng=random.Random(1016);vals=[None,False,True,0,1,2,-3,4.5,'1','paid','pending','']
for _ in range(45):
 rows=[{k:rng.choice(vals) for k in ('state','a','b') if rng.random()>.2} for _ in range(rng.randrange(0,20))]
 add(A,dict(rows=rows,selector='state',match=rng.choice(vals),columns=['a','b']))
 add(B,dict(rows=rows,left_column='a',right_column='b',comparison=rng.choice(['equal','less_equal','greater_equal']),tolerance=rng.choice([0,1,3,4.5])))
add(A,dict(rows=[{'state':True,'a':0},{'state':1},{'state':None},{'state':'1'},{}],selector='state',match=True,columns=['a']))
add(A,dict(rows=[{'state':None,'a':False},{'state':None,'a':None},{'state':0},{}],selector='state',match=None,columns=['a']))
add(A,dict(rows=[{'state':'paid','a':i} for i in range(1000)],selector='state',match='paid',columns=['a']))
add(B,dict(rows=[{'a':i,'b':i+1} for i in range(1000)],left_column='a',right_column='b',comparison='equal',tolerance=1))
add(B,dict(rows=[{'a':-1e12,'b':1e12},{'a':1e12,'b':-1e12}],left_column='a',right_column='b',comparison='less_equal',tolerance=1e12))
add(A,dict(rows=[{'state':'paid',**{f'c{i}':i for i in range(63)}}],selector='state',match='paid',columns=[f'c{i}' for i in range(63)]))
for m in [dict(selector='a'),dict(columns=[]),dict(columns=['a','a']),dict(match=[]),dict(rows=[{'state':'paid','a':{}}]),dict(rows=[{'state':'paid'}]*1000,columns=['a','b','c']),dict(rows=[{'state':'x'}]*1001)]:bad(A,{**dict(rows=[{'state':'paid','a':1}],selector='state',match='paid',columns=['a']),**m})
for m in [dict(right_column='a'),dict(comparison='lt'),dict(tolerance=-1),dict(tolerance=True),dict(rows=[{'a':1e13,'b':1}]),dict(rows=[{f'c{i}':i for i in range(65)}])]:bad(B,{**dict(rows=[{'a':1,'b':1}],left_column='a',right_column='b',comparison='equal',tolerance=0),**m})
r=[{'invoice':'I1','status':'paid','receipt':'R1','billed':100,'authorized':100},{'invoice':'I2','status':'paid','billed':70,'authorized':90},{'invoice':'I3','status':'pending','billed':98,'authorized':100},{'invoice':'I4','status':'paid','receipt':'R4','billed':120,'authorized':100},{'invoice':'I5','status':'pending','billed':None,'authorized':100},{'invoice':'I6','billed':10,'authorized':10}]
steps=[dict(id='receipt',route=A,arguments=dict(rows=r,selector='status',match='paid',columns=['receipt'])),dict(id='amount',route=B,arguments=dict(rows={'$ref':'receipt','path':'/accepted_rows'},left_column='billed',right_column='authorized',comparison='less_equal',tolerance=0)),dict(id='csv',route='data.csv_render',arguments=dict(rows={'$ref':'amount','path':'/accepted_rows'},columns=['invoice','status','billed','authorized'])),dict(id='receipt_errors',route='data.csv_render',arguments=dict(rows={'$ref':'receipt','path':'/issues'},columns=['row','column','reason'])),dict(id='amount_errors',route='data.csv_render',arguments=dict(rows={'$ref':'amount','path':'/issues'},columns=['row','column','reason']))]
workflow=dict(steps=steps,expected_csv='invoice,status,billed,authorized\nI1,paid,100,100\nI3,pending,98,100\n',expected_receipt='row,column,reason\n1,receipt,MISSING\n5,status,SELECTOR_MISSING\n',expected_amount='row,column,reason\n2,billed,COMPARISON_FAILED\n3,billed,NULL\n')
Path('execution-bridge/p10w16-cases.json').write_text(json.dumps(dict(positive=pos,negative=neg,workflow=workflow),separators=(',',':'),ensure_ascii=False)+'\n')
print(len(pos),len(neg),'5 workflow steps')
