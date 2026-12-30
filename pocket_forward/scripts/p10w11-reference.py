from pathlib import Path
import random,json,csv,io
A='data.recode_values';B='data.domain_check';pos=[];neg=[]
def eq(a,b):return a==b and (isinstance(a,bool)==isinstance(b,bool))
def recode(rows,rules):
 out=[dict(r) for r in rows];counts=[]
 for j,r in enumerate(rules):
  matched=[i for i,q in enumerate(rows) if r['column'] in q and eq(q[r['column']],r['from'])]
  counts.append({'rule':j,'matched':len(matched),'changed':sum(not eq(rows[i][r['column']],r['to']) for i in matched)})
  for i in matched:out[i][r['column']]=r['to']
 return {'rows':out,'rules':counts}
def audit(rows,domains,allow_missing):
 violations=[];columns=[]
 for c in sorted(domains):
  missing=[i for i,r in enumerate(rows) if c not in r]
  nulls=[i for i,r in enumerate(rows) if c in r and r[c] is None]
  outside=[i for i,r in enumerate(rows) if c in r and not any(eq(r[c],v) for v in domains[c])]
  columns.append(dict(column=c,missing=len(missing),nulls=len(nulls),outside=len(outside)))
  for i in sorted(set(outside)| (set(missing) if not allow_missing else set())):
   violations.append(dict(row=i,column=c,reason='MISSING' if i in missing else 'OUTSIDE_DOMAIN',value=rows[i].get(c)))
 valid=[i for i in range(len(rows)) if not any(z['row']==i for z in violations)]
 return dict(valid=not violations,row_count=len(rows),columns=columns,violations=violations,accepted_indices=valid,accepted_rows=[rows[i] for i in valid])
def add(route,args):pos.append(dict(route=route,args=args,expected=(recode if route==A else audit)(**args)))
def bad(route,args):neg.append(dict(route=route,args=args))
R=random.Random(961)
values=[None,False,True,0,1,'1','A','B','',7.5]
for i in range(40):
 rows=[{k:R.choice(values) for k in ('a','b') if R.random()>.2} for _ in range(R.randrange(0,17))]
 rules=[{'column':c,'from':v,'to':R.choice(values)} for c in ('a','b') for v in R.sample(values,4)]
 domains={c:R.sample(values,4) for c in ('a','b')}
 add(A,dict(rows=rows,rules=rules));add(B,dict(rows=rows,domains=domains,allow_missing=bool(i%2)))
add(A,dict(rows=[{'a':True},{'a':1},{'a':'1'},{'a':None},{}, {'a':'A'},{'a':'B'}],rules=[{'column':'a','from':True,'to':'yes'},{'column':'a','from':1,'to':'numeric'},{'column':'a','from':None,'to':'null'},{'column':'a','from':'A','to':'B'},{'column':'a','from':'B','to':'C'}]))
add(B,dict(rows=[{'a':True},{'a':1},{'a':'1'},{'a':None},{}],domains={'a':[True,None]},allow_missing=False))
add(A,dict(rows=[{'a':1} for _ in range(1000)],rules=[{'column':'a','from':1,'to':2}]))
add(B,dict(rows=[{'a':1} for _ in range(1000)],domains={'a':[1]},allow_missing=False))
add(A,dict(rows=[{f'c{i}':i for i in range(64)}],rules=[{'column':f'c{i}','from':i,'to':-i} for i in range(64)]))
add(B,dict(rows=[{f'c{i}':i for i in range(64)}],domains={f'c{i}':[i] for i in range(64)},allow_missing=False))
rules=[{'column':'a','from':1,'to':2}]
for r in [[],[{'column':'a','from':1}],rules+rules,[{'column':'a','from':{},'to':0}],[{'column':'constructor','from':1,'to':2}],[{'column':'a','from':1,'to':[]}]]:
 bad(A,dict(rows=[{'a':1}],rules=r))
for d in [{},{'a':[]},{'a':[1,1.0]},{'a':{}},{'a':[[]]},{'__proto__':[0]}]:
 bad(B,dict(rows=[{'a':1}],domains=d,allow_missing=False))
bad(B,dict(rows=[{'a':1}],domains={'a':[1]},allow_missing=1))
bad(B,dict(rows=[{} for _ in range(1000)],domains={'a':[1],'b':[1]},allow_missing=False))
# actual inventory category cleanup and quality-check report.
rows=[{'sku':'A1','state':'OPEN','qty':5},{'sku':'B2','state':'o','qty':7},{'sku':'C3','state':'closed','qty':0},{'sku':'D4','state':'unknown','qty':9},{'sku':'E5','state':None,'qty':2},{'sku':'F6','qty':8}]
rules=[{'column':'state','from':'OPEN','to':'open'},{'column':'state','from':'o','to':'open'}]
domains={'state':['open','closed']}
steps=[dict(id='clean',route=A,arguments=dict(rows=rows,rules=rules)),dict(id='audit',route=B,arguments=dict(rows={'$ref':'clean','path':'/rows'},domains=domains,allow_missing=False)),dict(id='report',route='data.group_numeric_report',arguments=dict(rows={'$ref':'audit','path':'/accepted_rows'},group_keys=['state'],value_columns=['qty'])),dict(id='csv',route='data.csv_render',arguments=dict(rows={'$ref':'report','path':'/rows'},columns=['group_1','measure','observed','sum'])),dict(id='rejects',route='data.csv_render',arguments=dict(rows={'$ref':'audit','path':'/violations'},columns=['row','column','reason','value']))]
workflow=dict(steps=steps,expected_csv='group_1,measure,observed,sum\nopen,qty,2,12\nclosed,qty,1,0\n',expected_rejects='row,column,reason,value\n3,state,OUTSIDE_DOMAIN,unknown\n4,state,OUTSIDE_DOMAIN,\n5,state,MISSING,\n')
Path('execution-bridge/p10w11-cases.json').write_text(json.dumps(dict(positive=pos,negative=neg,workflow=workflow),separators=(',',':'))+'\n')
print(len(pos),len(neg),'5 workflow steps')
