from pathlib import Path
import json,random,copy
R=random.Random(2712);pos=[];neg=[]
def add(route,args,expected):pos.append(dict(route=route,args=args,expected=expected))
def bad(route,args):neg.append(dict(route=route,args=args))
def eq(a,b):return type(a)==type(b) and a==b if isinstance(a,bool) or isinstance(b,bool) else a==b
def state(r,k='v'):return {'status':'MISSING'} if k not in r else {'status':'NULL'} if r[k] is None else {'status':'VALUE','value':r[k]}
def stateeq(a,b):return a['status']==b['status'] and (a['status']!='VALUE' or eq(a['value'],b['value']))
def groups(rr):
 gs=[]
 for r in rr:
  if not any(eq(r['g'],g) for g in gs):gs.append(r['g'])
 return [(g,sorted((r['t'],i,r) for i,r in enumerate(rr) if eq(g,r['g']))) for g in gs]
def transitions(rr):
 output=[]
 for g,seq in groups(rr):
  pairs=[(state(x[2]),state(y[2])) for x,y in zip(seq,seq[1:])];unique=[]
  for a,b in pairs:
   if not any(stateeq(a,x) and stateeq(b,y) for x,y in unique):unique.append((a,b))
  output.append(dict(group=[g],observation_count=len(seq),transitions=[{'from':a,'to':b,'count':sum(stateeq(a,x) and stateeq(b,y) for x,y in pairs)} for a,b in unique]))
 return dict(groups=output)
def profile(rr,cols,lim):
 out=[]
 for c in cols:
  obs=[(i,r[c]) for i,r in enumerate(rr) if c in r and r[c] is not None];first=[]
  for i,v in obs:
   if not any(eq(v,w) for _,w in first):first.append((i,v))
  counts=[dict(value=v,count=sum(eq(v,w) for _,w in obs),first_index=i) for i,v in first];top=sorted(counts,key=lambda x:(-x['count'],x['first_index']))[:lim]
  out.append(dict(column=c,missing=sum(c not in r for r in rr),nulls=sum(c in r and r[c] is None for r in rr),distinct=len(counts),top=top,other_observed_count=len(obs)-sum(x['count'] for x in top)))
 return dict(row_count=len(rr),columns=out)
def stack(tables):
 return dict(rows=[r for table in tables for r in table],columns=sorted(set().union(*(set(r) for table in tables for r in table))),source_indices=[[i,j] for i,t in enumerate(tables) for j,_ in enumerate(t)])
def rolling(rr,w):
 out=[]
 for i,r in enumerate(rr):
  candidates=sorted((x['t'],j,x) for j,x in enumerate(rr) if eq(x['g'],r['g']) and x['t']<=r['t'] and r['t']-x['t']<=w)
  out.append(dict(row=i,earliest_index=candidates[0][1],count=len(candidates),missing=sum('v' not in x for _,_,x in candidates),nulls=sum('v' in x and x['v'] is None for _,_,x in candidates),observed=sum(x.get('v') is not None for _,_,x in candidates)))
 return dict(rows=out,boundary='inclusive_past')
G=[True,1,'1',0,False];V=[True,1,'1',0,False,None,'absent','a','b']
for n in range(20):
 rr=[]
 for i in range(n):
  x={'g':R.choice(G),'t':i*2};v=R.choice(V)
  if v!='absent':x['v']=v
  rr.append(x)
 R.shuffle(rr);w=n%7;lim=n%5+1
 add('data.group_transition_counts',dict(rows=rr,group_keys=['g'],order='t',value='v'),transitions(rr))
 add('data.rolling_missingness',dict(rows=rr,group_keys=['g'],order='t',value='v',window=w),rolling(rr,w))
 add('data.column_value_counts',dict(rows=rr,columns=['g','v','unavailable'],top_limit=lim),profile(rr,['g','v','unavailable'],lim))
 tables=[[],rr[:n//2],rr[n//2:]]
 add('data.stack_tables',dict(tables=tables,strict=False),stack(tables))
rr=[{'g':'g','t':i,**({'v':i%4} if i%5 else {})} for i in range(1000)]
add('data.group_transition_counts',dict(rows=rr,group_keys=['g'],order='t',value='v'),transitions(rr))
add('data.rolling_missingness',dict(rows=rr,group_keys=['g'],order='t',value='v',window=7),rolling(rr,7))
add('data.column_value_counts',dict(rows=rr,columns=['g','v'],top_limit=3),profile(rr,['g','v'],3))
add('data.stack_tables',dict(tables=[rr[:500],rr[500:]],strict=True),stack([rr[:500],rr[500:]]))
add('data.stack_tables',dict(tables=[[],[{'a':None},{'b':'x'}],[{'a':1,'b':2}]],strict=True),stack([[],[{'a':None},{'b':'x'}],[{'a':1,'b':2}]]))
# exact zero boundary and sparse categorical state transitions with typed numeric-vs-bool.
rr=[{'g':True,'t':2,'v':None},{'g':True,'t':0,'v':True},{'g':True,'t':1,'v':1},{'g':True,'t':3},{'g':1,'t':0,'v':True}]
add('data.group_transition_counts',dict(rows=rr,group_keys=['g'],order='t',value='v'),transitions(rr))
add('data.rolling_missingness',dict(rows=rr,group_keys=['g'],order='t',value='v',window=0),rolling(rr,0))
A=dict(rows=[],group_keys=['g'],order='t',value='v')
for x in ({'rows':[{'g':None,'t':0}]},{'rows':[{'g':'g','t':0},{'g':'g','t':0}]},{'rows':[{'g':'g','t':True}]},{'value':'g'},{'rows':[{'g':'g','t':0,'v':{}}]}):
 bad('data.group_transition_counts',{**A,**x});bad('data.rolling_missingness',{**A,'window':1,**x})
bad('data.rolling_missingness',{**A,'window':-1});bad('data.rolling_missingness',{**A,'window':True})
A=dict(rows=[],columns=['v'],top_limit=3)
for x in ({'top_limit':0},{'top_limit':21},{'top_limit':True},{'columns':['v','v']},{'rows':[{'v':[]}]}):bad('data.column_value_counts',{**A,**x})
A=dict(tables=[[]],strict=True)
for x in ({'tables':[]},{'tables':[[]]*17},{'tables':[[{}]*501,[{}]*500]},{'tables':[[{'a':1}],[{'b':2}]]},{'tables':[[{f'a{i}':i for i in range(32)}],[{f'b{i}':i for i in range(33)}]],'strict':False},{'strict':1},{'tables':[[{'constructor':1}]]}):bad('data.stack_tables',{**A,**x})
Path('execution-bridge/p10w7-cases.json').write_text(json.dumps(dict(positive=pos,negative=neg),separators=(',',':'))+'\n');print(len(pos),len(neg))
