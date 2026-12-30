"""Independent reference: manual literal separator scanning and group-by index enumeration."""
from pathlib import Path
import random,json
A='data.explode_delimited';B='data.group_concat_distinct';pos=[];neg=[]
def tokenize(t,s):
 parts=[];start=0
 while True:
  i=t.find(s,start)
  if i<0:parts.append(t[start:]);return parts
  parts.append(t[start:i]);start=i+len(s)
def explode(rows,value,destination,delimiter):
 expanded=[];states=[]
 for i,r in enumerate(rows):
  if value not in r:vals=[('MISSING',None)]
  elif r[value] is None:vals=[('NULL',None)]
  else:vals=[('VALUE',x) for x in tokenize(r[value],delimiter)]
  for j,(state,t) in enumerate(vals):
   expanded.append({**r,**({destination:t} if state!='MISSING' else {})});states.append(dict(row=i,token=j if state=='VALUE' else None,state=state))
 return dict(rows=expanded,lineage=states,input_rows=len(rows),output_rows=len(expanded),missing_rows=sum(value not in r for r in rows),null_rows=sum(value in r and r[value] is None for r in rows),empty_tokens=sum(s['state']=='VALUE' and r[destination]=='' for s,r in zip(states,expanded)))
def eq(a,b):return a==b and (type(a)==type(b) or type(a)in (int,float) and type(b)in (int,float))
def concat(rows,group_keys,value,delimiter):
 out=[];names=['group_'+str(i+1) for i in range(len(group_keys))];seen=[]
 for i,r in enumerate(rows):
  group=[r[k] for k in group_keys]
  if any(all(eq(a,b) for a,b in zip(group,old)) for old in seen):continue
  seen.append(group)
  peers=[q for q in rows if all(eq(q[k],r[k]) for k in group_keys)]
  vals=[q[value] for q in peers if q.get(value) is not None];unique=[]
  for x in vals:
   if x not in unique:unique.append(x)
  out.append({**dict(zip(names,group)),'text':delimiter.join(unique) if unique else None,'distinct':len(unique),'observed':len(vals),'duplicates':len(vals)-len(unique),'missing':sum(value not in q for q in peers),'nulls':sum(value in q and q[value] is None for q in peers)})
 return {'group_columns':dict(zip(names,group_keys)),'rows':out}
def add(route,args):pos.append(dict(route=route,args=args,expected=(explode if route==A else concat)(**args)))
def bad(route,args):neg.append(dict(route=route,args=args))
rng=random.Random(1017)
for _ in range(40):
 sep=rng.choice(['|','::','😀']);rows=[]
 for i in range(rng.randrange(0,15)):
  r={'g':rng.choice([True,1,'1','a','b']),'id':i}
  if rng.random()>.2:r['tags']=rng.choice([None,'','a','a'+sep+'','A'+sep+'A','a'+sep+'b'+sep+'c','é'])
  rows.append(r)
 add(A,dict(rows=rows,value='tags',destination='tag',delimiter=sep))
 flat=explode(rows,'tags','tag',sep)['rows']
 add(B,dict(rows=flat,group_keys=['g'],value='tag',delimiter=sep))
add(A,dict(rows=[{'tags':'a||b|'},{'tags':None},{}],value='tags',destination='tag',delimiter='|'))
add(A,dict(rows=[{'tags':'a'}]*1000,value='tags',destination='tag',delimiter='|'))
add(B,dict(rows=[{'g':'A','tag':'x'}]*1000,group_keys=['g'],value='tag',delimiter='|'))
add(B,dict(rows=[{'g':True,'tag':'a'},{'g':1,'tag':'b'},{'g':'1'},{'g':True,'tag':None},{'g':'A','tag':''},{'g':'A','tag':''}],group_keys=['g'],value='tag',delimiter='|'))
for m in [dict(delimiter=''),dict(delimiter='x'*9),dict(delimiter=1),dict(destination='tags'),dict(rows=[{'tag':'existing','tags':'a'}]),dict(rows=[{'tags':False}]),dict(rows=[{'tags':'|'*1000}]),dict(rows=[{'tags':'a',**{f'c{i}':i for i in range(63)}}])]:bad(A,{**dict(rows=[{'tags':'a'}],value='tags',destination='tag',delimiter='|'),**m})
for m in [dict(delimiter=''),dict(delimiter='a'*9),dict(group_keys=['g','g']),dict(value='g'),dict(rows=[{'tag':'a'}]),dict(rows=[{'g':None,'tag':'a'}]),dict(rows=[{'g':'x','tag':False}]),dict(rows=[{'g':'x','tag':'a|b'}]),dict(rows=[{'g':'x','tag':'a'*3000},{'g':'x','tag':'b'*2000}])]:bad(B,{**dict(rows=[{'g':'x','tag':'a'}],group_keys=['g'],value='tag',delimiter='|'),**m})
# Product inventory category tags: expand rows and export a de-duplicated per-category string report.
rows=[{'category':'tools','item':'A','tags':'red|steel'},{'category':'tools','item':'B','tags':'red|blue'},{'category':'tools','item':'C','tags':None},{'category':'tools','item':'D'},{'category':'parts','item':'E','tags':'small|steel'},{'category':'parts','item':'F','tags':'small'}]
steps=[dict(id='explode',route=A,arguments=dict(rows=rows,value='tags',destination='tag',delimiter='|')),dict(id='summary',route=B,arguments=dict(rows={'$ref':'explode','path':'/rows'},group_keys=['category'],value='tag',delimiter='|')),dict(id='csv',route='data.csv_render',arguments=dict(rows={'$ref':'summary','path':'/rows'},columns=['group_1','text','distinct','observed','duplicates','missing','nulls'])),dict(id='trace',route='data.csv_render',arguments=dict(rows={'$ref':'explode','path':'/lineage'},columns=['row','token','state']))]
workflow=dict(steps=steps,expected_csv='group_1,text,distinct,observed,duplicates,missing,nulls\ntools,red|steel|blue,3,4,1,1,1\nparts,small|steel,2,3,1,0,0\n',expected_trace='row,token,state\n0,0,VALUE\n0,1,VALUE\n1,0,VALUE\n1,1,VALUE\n2,,NULL\n3,,MISSING\n4,0,VALUE\n4,1,VALUE\n5,0,VALUE\n')
Path('execution-bridge/p10w17-cases.json').write_text(json.dumps(dict(positive=pos,negative=neg,workflow=workflow),separators=(',',':'),ensure_ascii=False)+'\n')
print(len(pos),len(neg),'4 workflow steps')
