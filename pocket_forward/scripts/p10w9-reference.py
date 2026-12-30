from pathlib import Path
import json,random
R=random.Random(2912);pos=[];neg=[]
P='data.completeness_partition';G='data.group_numeric_report';C='data.cross_tab_counts'
def add(r,a,e):pos.append(dict(route=r,args=a,expected=e))
def bad(r,a):neg.append(dict(route=r,args=a))
def eq(x,y):return x==y and isinstance(x,bool)==isinstance(y,bool)
def partition(rr,cols,allow):
 statuses=[([c for c in cols if c not in r],[c for c in cols if c in r and r[c] is None]) for r in rr]
 accept=[i for i,(m,n) in enumerate(statuses) if not m and (allow or not n)]
 return dict(accepted_rows=[rr[i] for i in accept],accepted_indices=accept,excluded=[dict(row=i,missing=m,nulls=n) for i,(m,n) in enumerate(statuses) if i not in accept],row_count=len(rr))
def report(rr):
 groups=[r['g'] for i,r in enumerate(rr) if not any(eq(r['g'],p['g']) for p in rr[:i])]
 out=[]
 for g in groups:
  group=[r for r in rr if eq(r['g'],g)]
  for m in ('v','w'):
   vals=[r[m] for r in group if r.get(m) is not None]
   out.append({'group_1':g,'measure':m,'observed':len(vals),'missing':sum(m not in r for r in group),'nulls':sum(m in r and r[m] is None for r in group),'sum':sum(vals) if vals else None,'min':min(vals) if vals else None,'max':max(vals) if vals else None,'mean':sum(vals)/len(vals) if vals else None})
 return dict(group_columns={'group_1':'g'},rows=out)
def state(r,k):return ('MISSING',None) if k not in r else ('NULL',None) if r[k] is None else ('VALUE',r[k])
def cell(r):return (*state(r,'x'),*state(r,'y'))
def same(a,b):return a[0]==b[0] and eq(a[1],b[1]) and a[2]==b[2] and eq(a[3],b[3])
def cross(rr):
 vals=[cell(r) for r in rr];distinct=[v for i,v in enumerate(vals) if not any(same(v,w) for w in vals[:i])]
 return dict(row_column='x',column_column='y',rows=[dict(row_state=a,row_value=b,column_state=c,column_value=d,count=sum(same((a,b,c,d),w) for w in vals)) for a,b,c,d in distinct],row_count=len(rr))
for n in range(24):
 rr=[]
 for _ in range(n):
  r={'g':R.choice([True,1,'1',0,False])}
  for k in ('x','y'):
   if R.random()<.8:r[k]=R.choice([True,False,1,'1','',0,None])
  for k in ('v','w'):
   if R.random()<.8:r[k]=R.choice([None,-3,-1.5,0,.5,2,5])
  rr.append(r)
 for allow in (True,False):add(P,dict(rows=rr,columns=['x','y'],allow_null=allow),partition(rr,['x','y'],allow))
 add(G,dict(rows=rr,group_keys=['g'],value_columns=['v','w']),report(rr))
 add(C,dict(rows=rr,row='x',column='y'),cross(rr))
rr=[{'x':i%2,'y':None} if i%3 else {} for i in range(1000)];add(P,dict(rows=rr,columns=['x','y'],allow_null=True),partition(rr,['x','y'],True));add(C,dict(rows=rr,row='x',column='y'),cross(rr))
rr=[{'g':i%3,'v':i%9,'w':i%5} for i in range(1000)];add(G,dict(rows=rr,group_keys=['g'],value_columns=['v','w']),report(rr))
cols=[f'c{i}' for i in range(64)];rr=[{c:i for i,c in enumerate(cols)},{}];add(P,dict(rows=rr,columns=cols,allow_null=False),partition(rr,cols,False))
for route,a,mods in [
(P,dict(rows=[{'x':1}],columns=['x'],allow_null=False),[{'columns':[]},{'columns':['x','x']},{'allow_null':1},{'rows':[{'x':{}}]},{'rows':[{}]*1001}]),
(G,dict(rows=[{'g':'a','v':1}],group_keys=['g'],value_columns=['v']),[{'value_columns':['g']},{'rows':[{'v':2}]},{'rows':[{'g':None,'v':1}]},{'rows':[{'g':'a','v':True}]},{'rows':[{'g':'a','v':'1'}]},{'value_columns':[f'c{i}' for i in range(17)]},{'rows':[{'g':i} for i in range(501)],'value_columns':['v','w']}]),
(C,dict(rows=[{'x':1,'y':2}],row='x',column='y'),[{'row':'y'},{'column':'constructor'},{'rows':[{'x':[]}]}])]:
 for m in mods:bad(route,{**a,**m})
 bad(route,{**a,'extra':True})
rows=[{'dept':'retail','amount':12,'units':2},{'dept':'retail','amount':18,'units':3},{'dept':'warehouse','amount':9,'units':1},{'dept':'retail','amount':None,'units':7},{'dept':'warehouse','units':2}]
steps=[{'id':'clean','route':P,'arguments':{'rows':rows,'columns':['dept','amount','units'],'allow_null':False}},{'id':'report','route':G,'arguments':{'rows':{'$ref':'clean','path':'/accepted_rows'},'group_keys':['dept'],'value_columns':['amount','units']}},{'id':'csv','route':'data.csv_render','arguments':{'rows':{'$ref':'report','path':'/rows'},'columns':['group_1','measure','observed','missing','nulls','sum','min','max','mean']}}]
expected='group_1,measure,observed,missing,nulls,sum,min,max,mean\nretail,amount,2,0,0,30,12,18,15\nretail,units,2,0,0,5,2,3,2.5\nwarehouse,amount,1,0,0,9,9,9,9\nwarehouse,units,1,0,0,1,1,1,1\n'
Path('execution-bridge/p10w9-cases.json').write_text(json.dumps(dict(positive=pos,negative=neg,workflow={'steps':steps,'expected_csv':expected}),separators=(',',':'))+'\n')
print(len(pos),len(neg),'workflow 3 steps')
