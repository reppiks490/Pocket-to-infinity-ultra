from pathlib import Path
import json,random,copy
R=random.Random(2812);pos=[];neg=[]
def add(r,a,e):pos.append(dict(route=r,args=a,expected=e))
def bad(r,a):neg.append(dict(route=r,args=a))
def eq(x,y):return x==y and (isinstance(x,bool)==isinstance(y,bool))
def same(x,y):return len(x)==len(y) and all(eq(a,b) for a,b in zip(x,y))
def distinct(rr):
 groups=[]
 for r in rr:
  g=[r['g']]
  if not any(same(g,x) for x in groups):groups.append(g)
 out=[]
 for g in groups:
  ix=[i for i,r in enumerate(rr) if same([r['g']],g)]
  missing=[i for i in ix if any(k not in rr[i] for k in ('x','y'))]
  nulls=[i for i in ix if i not in missing and any(rr[i][k] is None for k in ('x','y'))]
  values=[[rr[i]['x'],rr[i]['y']] for i in ix if i not in missing+nulls]
  unique=[v for i,v in enumerate(values) if not any(same(v,w) for w in values[:i])]
  out.append(dict(group=g,observed=len(values),distinct=len(unique),duplicates=len(values)-len(unique),missing=missing,nulls=nulls))
 return dict(groups=out)
def cumulative(rr):
 out=[]
 for i,r in enumerate(rr):
  past=[x['v'] for x in rr if eq(x['g'],r['g']) and x['t']<=r['t'] and x.get('v') is not None]
  out.append(dict(row=i,status='MISSING' if 'v' not in r else 'NULL' if r['v'] is None else 'VALUE',observed_count=len(past),cumulative_sum=sum(past) if past else None))
 return dict(rows=out,boundary='inclusive_past')
def buckets(rr,b):
 bounds=[None]+b+[None]
 bins=[dict(index=i,lower=lo,upper=hi,indices=[j for j,r in enumerate(rr) if r.get('v') is not None and (lo is None or lo<=r['v']) and (hi is None or r['v']<hi)]) for i,(lo,hi) in enumerate(zip(bounds,bounds[1:]))]
 return dict(bins=bins,missing=[i for i,r in enumerate(rr) if 'v' not in r],nulls=[i for i,r in enumerate(rr) if 'v' in r and r['v'] is None],boundary='lower_inclusive_upper_exclusive')
def presence(rr,cols):
 states=[''.join('M' if c not in r else 'N' if r[c] is None else 'V' for c in cols) for r in rr]
 return dict(columns=cols,rows=[dict(row=i,missing=len([x for x in s if x=='M']),nulls=len([x for x in s if x=='N']),observed=len([x for x in s if x=='V'])) for i,s in enumerate(states)],patterns=[dict(states=s,indices=[j for j,x in enumerate(states) if x==s]) for i,s in enumerate(states) if s not in states[:i]],legend={'M':'missing','N':'null','V':'observed'})
D='data.group_distinct_count';C='data.group_cumulative_sum';B='data.bucket_rows';P='data.row_presence_profile'
def collection(n):
 out=[]
 for i in range(n):
  r={'g':R.choice([1,True,'1',0,False]),'t':i}
  for k in ('x','y'):
   if R.random()<.8:r[k]=R.choice([1,True,'1',0,False,'',None,2.5,-1])
  if R.random()<.8:r['v']=R.choice([None,-4,-1.5,0,0.5,2,10])
  out.append(r)
 R.shuffle(out);return out
for n in list(range(22)):
 rr=collection(n)
 a={'rows':rr,'group_keys':['g'],'value_columns':['x','y']};add(D,a,distinct(rr))
 a={'rows':rr,'group_keys':['g'],'order':'t','value':'v'};add(C,a,cumulative(rr))
 b=[-2,0,2,10];a={'rows':rr,'value':'v','boundaries':b};add(B,a,buckets(rr,b))
 cols=['x','y','v'];a={'rows':rr,'columns':cols};add(P,a,presence(rr,cols))
# Compact 1000-row controls respect existing 32 KiB outer request cap.
rr=[{'g':i%3,'x':i%7,'y':i%2} for i in range(1000)];add(D,{'rows':rr,'group_keys':['g'],'value_columns':['x','y']},distinct(rr))
rr=[{'g':i%3,'t':i,'v':i%2} for i in range(1000)];add(C,{'rows':rr,'group_keys':['g'],'order':'t','value':'v'},cumulative(rr))
rr=[{'v':i%7} for i in range(1000)];add(B,{'rows':rr,'value':'v','boundaries':[0,2,5]},buckets(rr,[0,2,5]))
rr=[{'x':i%3} if i%2 else {} for i in range(1000)];add(P,{'rows':rr,'columns':['x','y']},presence(rr,['x','y']))
# 64-field coverage and exact boundaries.
rr=[{f'c{i}':None if i%3==0 else 0 for i in range(64)},{}];cols=[f'c{i}' for i in range(64)]
add(P,{'rows':rr,'columns':cols},presence(rr,cols))
rr=[{'v':i} for i in range(-2,67)];b=list(range(64));add(B,{'rows':rr,'value':'v','boundaries':b},buckets(rr,b))
for r,a,mods in [
(D,{'rows':[{'g':'a','x':1,'y':2}],'group_keys':['g'],'value_columns':['x','y']},[{'value_columns':['g']},{'value_columns':['x','x']},{'rows':[{'g':None}]},{'rows':[{'x':1}]}]),
(C,{'rows':[{'g':'a','t':1,'v':1}],'group_keys':['g'],'order':'t','value':'v'},[{'rows':[{'g':'a','t':1},{'g':'a','t':1}]},{'rows':[{'g':'a','t':True}]},{'rows':[{'g':'a','t':1,'v':True}]},{'rows':[{'g':'a','t':1,'v':'2'}]},{'value':'t'}]),
(B,{'rows':[{'v':0}],'value':'v','boundaries':[0]},[{'boundaries':[]},{'boundaries':[1,1]},{'boundaries':[2,1]},{'boundaries':[False]},{'boundaries':list(range(65))},{'rows':[{'v':True}]},{'rows':[{'v':'0'}]}]),
(P,{'rows':[{'x':0}],'columns':['x']},[{'columns':[]},{'columns':['x','x']},{'columns':['constructor']},{'rows':[{'x':[]}]},{'rows':[{}]*1001},{'rows':[{f'c{i}':0 for i in range(65)}]}])
]:
 for m in mods:bad(r,{**a,**m})
 bad(r,{**a,'extra':True})
Path('execution-bridge/p10w8-cases.json').write_text(json.dumps(dict(positive=pos,negative=neg),separators=(',',':'))+'\n')
print(len(pos),len(neg))
