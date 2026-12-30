from pathlib import Path
import json,random,math
R=random.Random(2606);positive=[];negative=[]
def add(route,args,expected):positive.append(dict(route=route,args=args,expected=expected))
def bad(route,args):negative.append(dict(route=route,args=args))
def eq(a,b):return type(a)==type(b) and a==b if isinstance(a,bool) or isinstance(b,bool) else a==b
def key(r,n):return ('MISSING',None) if n not in r else ('NULL',None) if r[n] is None else ('VALID',r[n])
def lookup(left,right):
 out=[]
 for i,r in enumerate(left):
  k,v=key(r,'l');j=None
  if k!='VALID':status=k+'_KEY'
  elif 't' not in r:status='MISSING_TIME'
  elif r['t'] is None:status='NULL_TIME'
  else:
   matches=[j for j,x in enumerate(right) if eq(x['r'],v) and x['a']<=r['t']<x['b']];assert len(matches)<=1
   j=matches[0] if matches else None;status='MATCHED' if j is not None else 'NO_INTERVAL'
  out.append(dict(left_index=i,right_index=j,status=status))
 return dict(matches=out,matched=sum(x['status']=='MATCHED' for x in out),boundary='half_open')
def partition(l,r):
 distinct=[];ir=[]
 for j,x in enumerate(r):
  k,v=key(x,'r')
  if k!='VALID':ir.append(dict(row=j,code=k))
  elif not any(eq(v,x) for x in distinct):distinct.append(v)
 present=[];absent=[];il=[]
 for i,x in enumerate(l):
  k,v=key(x,'l')
  if k!='VALID':il.append(dict(row=i,code=k))
  elif any(eq(v,x) for x in distinct):present.append(i)
  else:absent.append(i)
 return dict(present=present,absent=absent,invalid_left=il,invalid_right=ir,distinct_right_keys=len(distinct))
def groups(r):
 keys=[]
 for x in r:
  if not any(eq(x['g'],g) for g in keys):keys.append(x['g'])
 return [(g,[(i,x) for i,x in enumerate(r) if eq(x['g'],g)]) for g in keys]
def top(r,n,desc,ties):
 out=[]
 for g,seq in groups(r):
  valid=[(i,x['v']) for i,x in seq if x.get('v') is not None];selected=[]
  # Independent rank by brute comparison and stable tie input position.
  for i,v in valid:
   better=sum((w>v if desc else w<v) for _,w in valid)
   equal_earlier=sum(w==v and j<i for j,w in valid)
   if better+(0 if ties else equal_earlier)<n:selected.append(i)
  selected=sorted(selected,key=lambda i:(-r[i]['v'] if desc else r[i]['v'],i))
  out.append(dict(group=[g],selected_indices=selected,missing=[i for i,x in seq if 'v' not in x],nulls=[i for i,x in seq if 'v' in x and x['v'] is None]))
 return dict(groups=out)
def weighted(r):
 out=[]
 for g,seq in groups(r):
  valid=[x for i,x in seq if x.get('v') is not None and x.get('w') is not None and x['w']>0]
  wt=math.fsum(x['w'] for x in valid);prod=math.fsum(x['w']*x['v'] for x in valid)
  out.append(dict(group=[g],used=len(valid),zero_weight=sum(x.get('v') is not None and x.get('w')==0 for i,x in seq),missing=[i for i,x in seq if 'v' not in x or 'w' not in x],nulls=[i for i,x in seq if 'v' in x and 'w' in x and (x['v'] is None or x['w'] is None)],weight_sum=wt,weighted_sum=prod,weighted_mean=prod/wt if wt else None))
 return dict(groups=out)
G=[True,1,'1',0,False]
for n in range(20):
 right=[{'r':g,'a':j*3,'b':j*3+2} for g in G for j in range(n%5)]
 R.shuffle(right)
 left=[{'l':R.choice(G),'t':R.randrange(15)-2} for i in range(n)]
 left.extend([{'l':None,'t':0},{'t':0},{'l':1},{'l':1,'t':None}]);R.shuffle(left)
 add('data.interval_lookup',dict(left=left,right=right,left_keys=['l'],right_keys=['r'],left_time='t',start='a',end='b'),lookup(left,right))
 l=[{ 'l':R.choice(G+[None])} for i in range(n)]+[{}];r=[{'r':R.choice(G+[None])} for i in range(n%8)]+[{}]
 add('data.key_partition',dict(left=l,right=r,left_keys=['l'],right_keys=['r']),partition(l,r))
 rr=[]
 for i in range(n):
  x={'g':R.choice(G)};v=R.choice([None,'absent',-1,0,1,2]);w=R.choice([None,'absent',0,1,2,3])
  if v!='absent':x['v']=v
  if w!='absent':x['w']=w
  rr.append(x)
 k=n%5+1;desc=n%2==0;ties=n%3==0
 add('data.group_topk',dict(rows=rr,group_keys=['g'],value='v',descending=desc,k=k,include_ties=ties),top(rr,k,desc,ties))
 add('data.group_weighted_summary',dict(rows=rr,group_keys=['g'],value='v',weight='w'),weighted(rr))
# Same-scale and boundary stress, exact cancellation and no matching expansion.
left=[{'l':1,'t':i} for i in range(500)];right=[{'r':1,'a':i,'b':i+1} for i in range(500)]
add('data.interval_lookup',dict(left=left,right=right,left_keys=['l'],right_keys=['r'],left_time='t',start='a',end='b'),lookup(left,right))
l=[{'l':i%5} for i in range(1000)];r=[{'r':i%3} for i in range(1000)]
add('data.key_partition',dict(left=l,right=r,left_keys=['l'],right_keys=['r']),partition(l,r))
rr=[{'g':'all','v':i%5,'w':1} for i in range(1000)]
add('data.group_topk',dict(rows=rr,group_keys=['g'],value='v',descending=True,k=5,include_ties=True),top(rr,5,True,True))
add('data.group_weighted_summary',dict(rows=rr,group_keys=['g'],value='v',weight='w'),weighted(rr))
rr=[{'g':'g','v':1e12,'w':1e12},{'g':'g','v':1,'w':1},{'g':'g','v':-1e12,'w':1e12}]
add('data.group_weighted_summary',dict(rows=rr,group_keys=['g'],value='v',weight='w'),weighted(rr))
# malformed cases, arity, overlap, invalid present values even when paired data missing.
A=dict(left=[],right=[],left_keys=['l'],right_keys=['r'],left_time='t',start='a',end='b')
for x in ({'right':[{'r':1,'a':0,'b':2},{'r':1,'a':1,'b':3}]},{'right':[{'r':1,'a':2,'b':2}]},{'right':[{'r':None,'a':0,'b':2}]},{'left':[{'l':1,'t':True}]},{'left_keys':['l','x']},{'right':[{'r':1,'a':0}]}):bad('data.interval_lookup',{**A,**x})
A=dict(left=[],right=[],left_keys=['l'],right_keys=['r'])
for x in ({'left_keys':['l','x']},{'left':[{'l':{}}]},{'left':[{}]*1001},{'right':[{'constructor':'bad'}]}):bad('data.key_partition',{**A,**x})
A=dict(rows=[],group_keys=['g'],value='v',descending=True,k=1,include_ties=False)
for x in ({'k':0},{'k':101},{'include_ties':1},{'rows':[{'g':None,'v':1}]},{'rows':[{'g':'g','v':True}]},{'value':'g'}):bad('data.group_topk',{**A,**x})
A=dict(rows=[],group_keys=['g'],value='v',weight='w')
for x in ({'rows':[{'g':'g','w':-1}]},{'rows':[{'g':'g','v':'no'}]},{'rows':[{'g':'g','w':True,'v':1}]},{'rows':[{'g':None,'v':1,'w':1}]},{'weight':'v'},{'rows':[{'g':'g','v':1,'w':1,**{f'x{i}':i for i in range(62)}}]}):bad('data.group_weighted_summary',{**A,**x})
# Composite typed keys and explicit exact boundaries, independent literal answers.
add('data.interval_lookup',dict(left=[{'a':True,'b':'x','t':1},{'a':1,'b':'x','t':1},{'a':True,'b':'x','t':2},{'a':True,'b':'x','t':3}],right=[{'x':True,'y':'x','s':0,'e':2},{'x':1,'y':'x','s':0,'e':2},{'x':True,'y':'x','s':3,'e':4}],left_keys=['a','b'],right_keys=['x','y'],left_time='t',start='s',end='e'),dict(matches=[dict(left_index=0,right_index=0,status='MATCHED'),dict(left_index=1,right_index=1,status='MATCHED'),dict(left_index=2,right_index=None,status='NO_INTERVAL'),dict(left_index=3,right_index=2,status='MATCHED')],matched=3,boundary='half_open'))
add('data.key_partition',dict(left=[{'a':True,'b':'x'},{'a':1,'b':'x'},{'a':True},{'a':'1','b':'x'}],right=[{'x':True,'y':'x'},{'x':True,'y':'x'},{'x':None,'y':'x'}],left_keys=['a','b'],right_keys=['x','y']),dict(present=[0],absent=[1,3],invalid_left=[dict(row=2,code='MISSING')],invalid_right=[dict(row=2,code='NULL')],distinct_right_keys=1))
bad('data.interval_lookup',dict(left=[{'l':1,'t':i} for i in range(1000)],right=[{'r':1,'a':i,'b':i+1} for i in range(1000)],left_keys=['l'],right_keys=['r'],left_time='t',start='a',end='b'))
# Last width case is 65 columns => refused.
Path('execution-bridge/p10w6-cases.json').write_text(json.dumps(dict(positive=positive,negative=negative),separators=(',',':'))+'\n');print(len(positive),len(negative))
