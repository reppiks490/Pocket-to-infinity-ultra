from pathlib import Path
import json,random,itertools
A='data.normalize_text_columns';B='data.dedupe_latest';pos=[];neg=[]
def normalize(rows,text_rules):
 out=[dict(q) for q in rows];stats=[]
 ascii_space=set(' \t\r\n\v\f')
 for c,ops in sorted(text_rules.items()):
  counts=dict(column=c,observed=0,missing=0,nulls=0,changed=0)
  for i,q in enumerate(rows):
   if c not in q:counts['missing']+=1;continue
   if q[c] is None:counts['nulls']+=1;continue
   old=q[c];v=old;counts['observed']+=1
   for op in ops:
    if op=='trim_ascii':
     l=0;r=len(v)
     while l<r and v[l] in ascii_space:l+=1
     while r>l and v[r-1] in ascii_space:r-=1
     v=v[l:r]
    elif op=='collapse_ascii_whitespace':v=''.join(' ' if k else ''.join(g) for k,g in itertools.groupby(v,lambda x:x in ascii_space))
    elif op=='lower_ascii':v=''.join(chr(ord(x)+32) if 'A'<=x<='Z' else x for x in v)
    else:v=''.join(chr(ord(x)-32) if 'a'<=x<='z' else x for x in v)
   counts['changed']+=old!=v;out[i][c]=v
  stats.append(counts)
 return dict(rows=out,columns=stats)
def eq(a,b):return a==b and (isinstance(a,bool)==isinstance(b,bool))
def dedupe(rows,keys,order):
 keep=[];sup=[];issues=[]
 for i,q in enumerate(rows):
  if any(k not in q for k in keys):issues.append(dict(row=i,reason='KEY_MISSING'));continue
  if any(q[k] is None for k in keys):issues.append(dict(row=i,reason='KEY_NULL'));continue
  peers=[j for j,r in enumerate(rows) if all(k in r and r[k] is not None and eq(r[k],q[k]) for k in keys)]
  if any(order not in rows[j] or type(rows[j][order]) not in (int,float) for j in peers):issues.append(dict(row=i,reason='ORDER_UNDEFINED'));continue
  ranking=sorted(peers,key=lambda j:rows[j][order],reverse=True);newest=[j for j in ranking if rows[j][order]==rows[ranking[0]][order]]
  if len(newest)!=1:issues.append(dict(row=i,reason='AMBIGUOUS_LATEST'))
  elif newest[0]==i:keep.append(i)
  else:sup.append(i)
 return dict(rows=[rows[i] for i in keep],accepted_indices=keep,superseded_indices=sup,issues=issues,row_count=len(rows),resolved_count=len(keep))
def add(route,args):pos.append(dict(route=route,args=args,expected=(normalize if route==A else dedupe)(**args)))
def bad(route,args):neg.append(dict(route=route,args=args))
R=random.Random(814)
values=['',' A  B ','\tAb\n','éßΕ','a\r\u00a0B','\u2003TT\u2003','a\v\fC',None]
for i in range(40):
 rr=[{c:R.choice(values) for c in ('x','y') if R.random()>.25} for _ in range(R.randrange(0,16))]
 rules=R.choice([['trim_ascii','collapse_ascii_whitespace','lower_ascii'],['upper_ascii','trim_ascii'],['collapse_ascii_whitespace','trim_ascii'],['lower_ascii']])
 add(A,dict(rows=rr,text_rules={'x':rules,'y':['upper_ascii']}))
 rr=[{c:R.choice(vals) for c,vals in [('g',[True,1,'1','a',None]),('h',[0,1]),('r',[None,True,'1',0,1,2,-1,2.5])] if R.random()>.15} for _ in range(R.randrange(0,16))]
 add(B,dict(rows=rr,keys=['g','h'],order='r'))
add(A,dict(rows=[{'x':'  A\u00a0   ß\nΩ  '},{'x':None},{}],text_rules={'x':['trim_ascii','collapse_ascii_whitespace','lower_ascii']}))
add(B,dict(rows=[{'g':1,'r':2},{'g':True,'r':1},{'g':1,'r':1},{'g':'1','r':1},{'g':'1','r':1},{'g':'x'},{'g':'x','r':10},{'g':None},{}],keys=['g'],order='r'))
add(A,dict(rows=[{'x':' a '}]*1000,text_rules={'x':['trim_ascii','upper_ascii']}))
add(B,dict(rows=[{'g':1,'r':i} for i in range(1000)],keys=['g'],order='r'))
add(A,dict(rows=[{f'c{i}':' a ' for i in range(64)}],text_rules={f'c{i}':['trim_ascii'] for i in range(64)}))
for mod in [dict(text_rules={}),dict(text_rules={'x':[]}),dict(text_rules={'x':['regex']}),dict(text_rules={'x':['lower_ascii','upper_ascii']}),dict(text_rules={'x':['trim_ascii','trim_ascii']}),dict(rows=[{'x':True}]),dict(rows=[{'x':1}])]:bad(A,{**dict(rows=[{'x':'a'}],text_rules={'x':['trim_ascii']}),**mod})
for mod in [dict(keys=[]),dict(keys=['g','g']),dict(order='g'),dict(rows=[{'g':[],'r':1}]),dict(rows=[{'g':'x','r':1e13}]),dict(rows=[{f'c{i}':i for i in range(65)}])]:bad(B,{**dict(rows=[{'g':'a','r':1}],keys=['g'],order='r'),**mod})
# Real task: cleanup incoming synthetic support ticket identifiers/status, latest revision selection, report selected and quarantined and status count.
rows=[{'queue':' IT ','ticket':' a1 ','revision':1,'status':'OPEN'},{'queue':'it','ticket':'A1','revision':2,'status':' Closed '},{'queue':'IT','ticket':'B2','revision':3,'status':'OPEN'},{'queue':'it','ticket':' b2 ','revision':3,'status':'CLOSED'},{'queue':'OPS','ticket':'C3','status':'NEW'},{'queue':'ops','ticket':'c3','revision':8,'status':'NEW'},{'queue':'OPS','ticket':'D4','revision':4,'status':'NEW'},{'queue':'IT','revision':1,'status':'OPEN'}]
rules={'queue':['trim_ascii','lower_ascii'],'ticket':['trim_ascii','upper_ascii'],'status':['trim_ascii','lower_ascii']}
steps=[dict(id='normalize',route=A,arguments=dict(rows=rows,text_rules=rules)),dict(id='resolve',route=B,arguments=dict(rows={'$ref':'normalize','path':'/rows'},keys=['queue','ticket'],order='revision')),dict(id='csv',route='data.csv_render',arguments=dict(rows={'$ref':'resolve','path':'/rows'},columns=['queue','ticket','revision','status'])),dict(id='rejects',route='data.csv_render',arguments=dict(rows={'$ref':'resolve','path':'/issues'},columns=['row','reason'])),dict(id='counts',route='data.group_count',arguments=dict(rows={'$ref':'resolve','path':'/rows'},key='status'))]
workflow=dict(steps=steps,expected_csv='queue,ticket,revision,status\nit,A1,2,closed\nops,D4,4,new\n',expected_rejects='row,reason\n2,AMBIGUOUS_LATEST\n3,AMBIGUOUS_LATEST\n4,ORDER_UNDEFINED\n5,ORDER_UNDEFINED\n7,KEY_MISSING\n')
Path('execution-bridge/p10w14-cases.json').write_text(json.dumps(dict(positive=pos,negative=neg,workflow=workflow),separators=(',',':'),ensure_ascii=False)+'\n')
print(len(pos),len(neg),'5 workflow steps')
