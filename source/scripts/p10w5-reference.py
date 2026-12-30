import json,random,itertools,copy
from pathlib import Path
R=random.Random(9184);pos=[];neg=[]
def add(route,args,expected):pos.append(dict(route=route,args=args,expected=expected))
def bad(route,args):neg.append(dict(route=route,args=args))
def eq(x,y):
 if type(x)==bool or type(y)==bool:return type(x)==type(y) and x==y
 return x==y
def same(x,y):return x.keys()==y.keys() and all(eq(v,y[k]) for k,v in x.items())
def delta(a,b):
 used=set();pairs=[];lo=[]
 for i,x in enumerate(a):
  j=next((j for j,y in enumerate(b) if j not in used and same(x,y)),None)
  if j is None:lo.append(i)
  else:used.add(j);pairs.append([i,j])
 return dict(pairs=pairs,left_only=lo,right_only=[i for i in range(len(b)) if i not in used])
def rank(r,desc):
 out=[]
 for i,x in enumerate(r):
  if 'v' not in x or x['v'] is None:out.append(dict(row=i,status='MISSING' if 'v' not in x else 'NULL',rank=None,dense_rank=None));continue
  ahead=[y['v'] for y in r if eq(x['g'],y['g']) and y.get('v') is not None and (y['v']>x['v'] if desc else y['v']<x['v'])]
  out.append(dict(row=i,status='RANKED',rank=1+len(ahead),dense_rank=1+len(set(ahead))))
 return dict(rows=out)
def fill(r,age,null):
 out=copy.deepcopy(r);proof=[]
 for i,x in enumerate(r):
  if x.get('v') is not None or ('v' in x and not null):continue
  prev=sorted([(y['t'],j,y) for j,y in enumerate(r) if eq(y['g'],x['g']) and y['t']<x['t']],reverse=True)
  for t,j,y in prev:
   if x['t']-t>age:break
   if y.get('v') is not None:
    out[i]['v']=y['v'];proof.append(dict(row=i,source_index=j,age=x['t']-t,original_status='NULL' if 'v' in x else 'MISSING'));break
   if 'v' in y and not null:break
 return dict(rows=out,fills=proof)
def sessions(r,gap):
 groups=[]
 for x in r:
  if not any(eq(x['g'],g) for g in groups):groups.append(x['g'])
 ass=[None]*len(r);s=[]
 for g in groups:
  seq=sorted((x['t'],i) for i,x in enumerate(r) if eq(g,x['g']))
  cuts=[0]+[i for i in range(1,len(seq)) if seq[i][0]-seq[i-1][0]>gap]+[len(seq)]
  for l,h in zip(cuts,cuts[1:]):
   ids=[i for _,i in seq[l:h]];n=len(s)
   s.append(dict(id=n,group=[g],start=seq[l][0],end=seq[h-1][0],row_indices=ids))
   for i in ids:ass[i]=n
 return dict(assignments=ass,sessions=s)
pool=[{}, {'a':None},{'a':True},{'a':1},{'a':'1'},{'a':1,'b':0},{'b':0,'a':1},{'a':False},{'a':0}]
for _ in range(22):
 l=[R.choice(pool) for x in range(R.randrange(13))];r=[R.choice(pool) for x in range(R.randrange(13))]
 add('data.multiset_delta',dict(left=l,right=r),delta(l,r))
gpool=[True,1,'1',False,0]
for n in range(20):
 rr=[]
 for i in range(n):
  x={'g':R.choice(gpool),'t':i*2}
  val=R.choice(['absent',None,0,1,2,-1])
  if val!='absent':x['v']=val
  rr.append(x)
 R.shuffle(rr);desc=n%2==0;gap=n%5;age=n%7;null=n%3==0
 add('data.group_rank',dict(rows=rr,group_keys=['g'],value='v',descending=desc),rank(rr,desc))
 add('data.forward_fill',dict(rows=rr,group_keys=['g'],order='t',value='v',max_age=age,fill_null=null),fill(rr,age,null))
 add('data.sessionize',dict(rows=rr,group_keys=['g'],order='t',max_gap=gap),sessions(rr,gap))
# stress 1000 rows: real matching index oracle, no quadratic production implementation.
l=[{'a':i%11} for i in range(1000)];r=[{'a':i%13} for i in range(1000)]
add('data.multiset_delta',dict(left=l,right=r),delta(l,r))
rr=[{'g':'g','t':i,'v':i%4} for i in range(1000)]
add('data.group_rank',dict(rows=rr,group_keys=['g'],value='v',descending=True),rank(rr,True))
add('data.sessionize',dict(rows=rr,group_keys=['g'],order='t',max_gap=1),sessions(rr,1))
rr=[{'g':'g','t':i,**({'v':i} if i%5==0 else {})} for i in range(1000)]
add('data.forward_fill',dict(rows=rr,group_keys=['g'],order='t',value='v',max_age=2,fill_null=False),fill(rr,2,False))
# Width, nested, group-null, numeric invalid and duplicate temporal timestamps.
bad('data.multiset_delta',dict(left=[{'a':{}}],right=[]));bad('data.multiset_delta',dict(left=[{}]*1001,right=[]));bad('data.multiset_delta',dict(left=[{'__proto__':0}],right=[]));bad('data.multiset_delta',dict(left=[{f'c{i}':i for i in range(65)}],right=[]))
for x in ([{'g':None,'t':0,'v':1}],[{'g':'x','t':0,'v':'bad'}],[{'g':'x','v':True}]):
 bad('data.group_rank',dict(rows=x,group_keys=['g'],value='v',descending=True))
bad('data.group_rank',dict(rows=[],group_keys=['g'],value='g',descending=True));bad('data.group_rank',dict(rows=[],group_keys=['g'],value='v',descending=1))
for x in ([{'g':None,'t':0}],[{'g':'x','t':0},{'g':'x','t':0}],[{'g':'x','t':'1'}]):
 bad('data.forward_fill',dict(rows=x,group_keys=['g'],order='t',value='v',max_age=2,fill_null=False))
 bad('data.sessionize',dict(rows=x,group_keys=['g'],order='t',max_gap=2))
bad('data.forward_fill',dict(rows=[],group_keys=['g'],order='t',value='v',max_age=-1,fill_null=False))
bad('data.forward_fill',dict(rows=[],group_keys=['g'],order='t',value='v',max_age=1,fill_null=1))
bad('data.forward_fill',dict(rows=[{'g':'x','t':0,'v':1},{'g':'x','t':1,**{f'c{i}':i for i in range(62)}}],group_keys=['g'],order='t',value='v',max_age=2,fill_null=False))
bad('data.sessionize',dict(rows=[],group_keys=['g'],order='t',max_gap=-1));bad('data.sessionize',dict(rows=[],group_keys=['g'],order='g',max_gap=0));bad('data.sessionize',dict(rows=[],group_keys=['g'],order='t',max_gap=True))
Path('execution-bridge/p10w5-cases.json').write_text(json.dumps(dict(positive=pos,negative=neg),separators=(',',':'))+'\n')
print(len(pos),len(neg))
