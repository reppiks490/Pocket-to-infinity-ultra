from pathlib import Path
import json,random
R=random.Random(3012);pos=[];neg=[]
P='data.row_delta_plan';C='data.key_cell_changes'
def add(r,a,e):pos.append(dict(route=r,args=a,expected=e))
def bad(r,a):neg.append(dict(route=r,args=a))
def eq(x,y):return x==y and isinstance(x,bool)==isinstance(y,bool)
def samekey(a,b):return eq(a['id'],b['id']) and eq(a['site'],b['site'])
def roweq(a,b):return set(a)==set(b) and all(eq(v,b[k]) for k,v in a.items())
def find(r,rr):return next(((i,q) for i,q in enumerate(rr) if samekey(r,q)),(None,None))
def delta(l,r):
 deletions=[];updates=[];changes=[]
 for x in l:
  _,y=find(x,r)
  if y is None:deletions.append(x);changes.append({'before':x,'after':None})
  elif not roweq(x,y):updates.append(x);changes.append({'before':x,'after':y})
 insertions=[y for y in r if find(y,l)[1] is None]
 return dict(changes=changes+[{'before':None,'after':y} for y in insertions],inserted=len(insertions),updated=len(updates),deleted=len(deletions))
def state(x,k):return ('MISSING',None) if k not in x else ('NULL',None) if x[k] is None else ('VALUE',x[k])
def diff(l,r,cs):
 out=[]
 for ix,x in enumerate(l):
  ri,y=find(x,r);keys={'key_1':x['id'],'key_2':x['site'],'left_index':ix,'right_index':ri}
  if y is None:out.append({**keys,'field':None,'left_state':'PRESENT_ROW','right_state':'ABSENT_ROW','left_value':None,'right_value':None})
  else:
   for c in cs:
    ls,lv=state(x,c);rs,rv=state(y,c)
    if ls!=rs or not eq(lv,rv):out.append({**keys,'field':c,'left_state':ls,'right_state':rs,'left_value':lv,'right_value':rv})
 for iy,y in enumerate(r):
  if find(y,l)[1] is None:out.append({'key_1':y['id'],'key_2':y['site'],'left_index':None,'right_index':iy,'field':None,'left_state':'ABSENT_ROW','right_state':'PRESENT_ROW','left_value':None,'right_value':None})
 return {'key_columns':{'key_1':'id','key_2':'site'},'rows':out}
keys=[(i,s) for i in (True,False,0,1,'1',2,3,4,5,6) for s in ('A','B')]
def gen(n):
 rr=[]
 for i,s in R.sample(keys,n):
  row={'id':i,'site':s}
  for c in ('v','w'):
   if R.random()<.8:row[c]=R.choice([None,False,True,0,1,'1',2.5,''])
  rr.append(row)
 return rr
def pair(l,r):
 a={'left':l,'right':r,'keys':['id','site']};add(P,a,delta(l,r));add(C,{**a,'columns':['v','w']},diff(l,r,['v','w']))
for i in range(40):pair(gen(i%21),gen((i*3)%21))
l=[{'id':i,'site':'A'} for i in range(500)];pair(l,list(reversed(l)))
l=[{'id':i,'site':'A','v':0} for i in range(256)];r=[{**x,'v':1} for x in l];pair(l,r)
for route,a in [(P,{'left':[{'id':1,'site':'A'}],'right':[],'keys':['id','site']}),(C,{'left':[{'id':1,'site':'A'}],'right':[],'keys':['id','site'],'columns':['v']})]:
 for m in [{'left':[{'id':1}]},{'left':[{'id':1,'site':None}]},{'right':[{'id':1,'site':'A'},{'id':1,'site':'A'}]},{'keys':['id','id']},{'extra':True}]:bad(route,{**a,**m})
bad(P,{'left':[{'id':i,'site':'A'} for i in range(257)],'right':[],'keys':['id','site']})
bad(C,{'left':[{'id':i,'site':'A'} for i in range(501)],'right':[{'id':i+501,'site':'A'} for i in range(501)],'keys':['id','site'],'columns':['v']})
bad(C,{'left':[],'right':[],'keys':['id','site'],'columns':['id']})
# actual local workflow: inventory change proposal, application, reconciliation, report and CSV.
old=[{'id':1,'site':'A','v':3},{'id':2,'site':'A','v':None},{'id':3,'site':'B','w':True}]
new=[{'id':1,'site':'A','v':4},{'id':3,'site':'B','v':None,'w':True},{'id':4,'site':'B','v':7}]
shared={'left':old,'right':new,'keys':['id','site']}
steps=[{'id':'plan','route':P,'arguments':shared},{'id':'apply','route':'data.row_delta_apply','arguments':{'rows':old,'keys':['id','site'],'changes':{'$ref':'plan','path':'/changes'}}},{'id':'verify','route':C,'arguments':{'left':{'$ref':'apply','path':'/rows'},'right':new,'keys':['id','site'],'columns':['v','w']}},{'id':'report','route':C,'arguments':{**shared,'columns':['v','w']}},{'id':'csv','route':'data.csv_render','arguments':{'rows':{'$ref':'report','path':'/rows'},'columns':['key_1','key_2','field','left_state','right_state','left_value','right_value']}}]
expected='key_1,key_2,field,left_state,right_state,left_value,right_value\n1,A,v,VALUE,VALUE,3,4\n2,A,,PRESENT_ROW,ABSENT_ROW,,\n3,B,v,MISSING,NULL,,\n4,B,,ABSENT_ROW,PRESENT_ROW,,\n'
Path('execution-bridge/p10w10-cases.json').write_text(json.dumps(dict(positive=pos,negative=neg,workflow={'steps':steps,'expected_csv':expected,'new':new}),separators=(',',':'))+'\n')
print(len(pos),len(neg),'workflow 5 steps')
