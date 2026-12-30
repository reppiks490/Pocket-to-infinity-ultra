import json,sqlite3,random,itertools
from pathlib import Path
P=Path(__file__).resolve().parent.parent;positive=[];negative=[]
def yes(route,args,expected):positive.append(dict(route=route,args=args,expected=expected))
def bad(route,args):negative.append(dict(route=route,args=args))
def typed(v):return json.dumps(['boolean' if type(v) is bool else 'number' if type(v) in (int,float) else 'string',v],separators=(',',':'))
def key(row,fields):
 if any(k not in row for k in fields):return None,'MISSING'
 if any(row[k] is None for k in fields):return None,'NULL'
 return json.dumps([typed(row[k]) for k in fields]),None
rng=random.Random(20261228)
for n in range(12):
 left=[];right=[]
 for table,keys in [(left,['a','b']),(right,['x','y'])]:
  for i in range(n+4):
   row={keys[0]:rng.choice([1,True,'1',2]),keys[1]:rng.choice(['x','y',None])}
   if i%6==0:row.pop(keys[1])
   table.append(row)
 db=sqlite3.connect(':memory:');db.execute('CREATE TABLE l(i INT PRIMARY KEY,k TEXT)');db.execute('CREATE TABLE r(i INT PRIMARY KEY,k TEXT)');invalid=[]
 for tn,t,ks in [('l',left,['a','b']),('r',right,['x','y'])]:
  badrows=[]
  for i,row in enumerate(t):
   k,e=key(row,ks);db.execute(f'INSERT INTO {tn} VALUES(?,?)',(i,k))
   if e:badrows.append({'row':i,'code':e})
  invalid.append(badrows)
 inner=db.execute('SELECT COUNT(*) FROM l JOIN r USING(k)').fetchone()[0]
 lc=db.execute('SELECT COUNT(*) FROM l LEFT JOIN r USING(k)').fetchone()[0]
 rc=db.execute('SELECT COUNT(*) FROM r LEFT JOIN l USING(k)').fetchone()[0]
 multi=[]
 for i,c1,c2 in db.execute('SELECT MIN(l.i), COUNT(DISTINCT l.i),COUNT(DISTINCT r.i) FROM l JOIN r USING(k) GROUP BY l.k HAVING COUNT(DISTINCT l.i)>1 AND COUNT(DISTINCT r.i)>1 ORDER BY MIN(l.i)'):
  multi.append({'key':[left[i]['a'],left[i]['b']],'left_count':c1,'right_count':c2,'pairs':c1*c2})
 full=lc+rc-inner;budget=n*3
 yes('data.join_cardinality',{'left':left,'right':right,'left_keys':['a','b'],'right_keys':['x','y'],'pair_budget':budget},{'inner_pairs':inner,'left_pairs':lc,'right_pairs':rc,'full_pairs':full,'left_unmatched':lc-inner,'right_unmatched':rc-inner,'many_to_many':multi,'invalid_left':invalid[0],'invalid_right':invalid[1],'full_within_budget':full<=budget})
 table=[{'id':i,'kind':rng.choice(['a','b']),'val':rng.choice([1,False,'1',None])} for i in range(n+4)]
 out=[];changes=[]
 for i,row in enumerate(table):
  if i%4==0:changes.append({'before':row,'after':None})
  elif i%4==1:
   q=dict(row);q['revision']=n;changes.append({'before':row,'after':q});out.append(q)
  else:out.append(row)
 ins={'id':100+n,'kind':'a','val':None};changes.append({'before':None,'after':ins});out.append(ins);rng.shuffle(changes)
 yes('data.row_delta_apply',{'rows':table,'keys':['id','kind'],'changes':changes},{'rows':out,'inserted':1,'updated':sum(i%4==1 for i in range(len(table))),'deleted':sum(i%4==0 for i in range(len(table)))})
 table=[]
 for i in range(n+4):
  d={}
  for k in ['c','a','b']:
   if rng.random()<.7:d[k]=rng.choice([1,True,'1',None,''])
  table.append(d)
 out=[];sel=[];conf=[]
 for i,r in enumerate(table):
  available=[(k,r[k]) for k in ['a','b','c'] if k in r];nonempty=[(k,v) for k,v in available if v is not None];chosen=(nonempty or available)
  out.append({**r,**({'best':chosen[0][1]} if chosen else {})});sel.append(chosen[0][0] if chosen else None)
  if len({typed(v) for _,v in nonempty})>1:conf.append(i)
 yes('data.coalesce_columns',{'rows':table,'source_columns':['a','b','c'],'destination':'best'},{'rows':out,'selected_sources':sel,'conflict_rows':conf})
 m={'a':'b','b':'a','c':'d'};want=[{m[k]:v for k,v in r.items()} for r in table]
 yes('data.rename_columns',{'rows':table,'mapping':m},{'rows':want,'renamed_cells':sum(len(r) for r in table)})
 table=[]
 for j in range(n+5):
  row={'g':rng.choice([1,True,'1']),'t':j*5};status=rng.randrange(3)
  if status==1:row['v']=None
  elif status==2:row['v']=rng.choice([0,False,''])
  table.append(row)
 rng.shuffle(table)
 seen=list(dict.fromkeys(typed(row['g']) for row in table));runs=[];counts={'MISSING':0,'NULL':0}
 for group in seen:
  indexed=sorted([(i,row) for i,row in enumerate(table) if typed(row['g'])==group],key=lambda z:z[1]['t'])
  f=lambda pair:'MISSING' if 'v' not in pair[1] else 'NULL' if pair[1]['v'] is None else 'VALUE'
  for status,seq in itertools.groupby(indexed,key=f):
   if status=='VALUE':continue
   seq=list(seq);counts[status]+=len(seq);runs.append({'group':[seq[0][1]['g']],'status':status,'first_order':seq[0][1]['t'],'last_order':seq[-1][1]['t'],'row_indices':[i for i,_ in seq]})
 yes('data.missing_runs',{'rows':table,'group_keys':['g'],'order':'t','value':'v'},{'runs':runs,'missing_rows':counts['MISSING'],'null_rows':counts['NULL']})
yes('data.join_cardinality',{'left':[{'x':'a'}]*1000,'right':[{'y':'a'}]*1000,'left_keys':['x'],'right_keys':['y'],'pair_budget':999999},{'inner_pairs':1000000,'left_pairs':1000000,'right_pairs':1000000,'full_pairs':1000000,'left_unmatched':0,'right_unmatched':0,'many_to_many':[{'key':['a'],'left_count':1000,'right_count':1000,'pairs':1000000}],'invalid_left':[],'invalid_right':[],'full_within_budget':False})
yes('data.join_cardinality',{'left':[],'right':[{}],'left_keys':['x'],'right_keys':['y'],'pair_budget':1},{'inner_pairs':0,'left_pairs':0,'right_pairs':1,'full_pairs':1,'left_unmatched':0,'right_unmatched':1,'many_to_many':[],'invalid_left':[],'invalid_right':[{'row':0,'code':'MISSING'}],'full_within_budget':True})
yes('data.row_delta_apply',{'rows':[{'id':True,'v':1},{'id':1,'v':2}],'keys':['id'],'changes':[{'before':{'id':True,'v':1},'after':{'id':True,'v':None}}]},{'rows':[{'id':True,'v':None},{'id':1,'v':2}],'inserted':0,'updated':1,'deleted':0})
yes('data.coalesce_columns',{'rows':[{'a':None},{}],'source_columns':['a','b'],'destination':'c'},{'rows':[{'a':None,'c':None},{}],'selected_sources':['a',None],'conflict_rows':[]})
yes('data.missing_runs',{'rows':[],'group_keys':['g'],'order':'t','value':'v'},{'runs':[],'missing_rows':0,'null_rows':0})
yes('data.rename_columns',{'rows':[{'a':1}], 'mapping':{'missing':'new'}},{'rows':[{'a':1}],'renamed_cells':0})
bad('data.join_cardinality',{'left':[],'right':[],'left_keys':['x'],'right_keys':['y','z'],'pair_budget':5})
bad('data.join_cardinality',{'left':[],'right':[],'left_keys':['x'],'right_keys':['y'],'pair_budget':True})
bad('data.join_cardinality',{'left':[{'x':1}]*1001,'right':[],'left_keys':['x'],'right_keys':['y'],'pair_budget':5})
row={'id':1,'v':None}
for changes in [[{'before':{'id':1},'after':{'id':1,'v':2}}],[{'before':row,'after':{'id':2,'v':1}}],[{'before':row,'after':row}],[{'before':None,'after':row}],[{'before':None,'after':None}],[{'before':row,'after':None},{'before':row,'after':{'id':1,'v':2}}],[{'before':row,'after':{'id':1,'v':2}},{'before':{'id':99},'after':None}],[{'before':None,'after':{'id':None}}]]:
 bad('data.row_delta_apply',{'rows':[row],'keys':['id'],'changes':changes})
bad('data.row_delta_apply',{'rows':[row,row],'keys':['id'],'changes':[]})
bad('data.coalesce_columns',{'rows':[{'a':1,'best':3}],'source_columns':['a'],'destination':'best'})
bad('data.coalesce_columns',{'rows':[{f'k{i}':i for i in range(64)}],'source_columns':['k0'],'destination':'best'})
bad('data.coalesce_columns',{'rows':[{'a':1}],'source_columns':['a','a'],'destination':'best'})
bad('data.missing_runs',{'rows':[{'g':'x','t':1},{'g':'x','t':1,'v':None}],'group_keys':['g'],'order':'t','value':'v'})
bad('data.missing_runs',{'rows':[{'g':None,'t':1}],'group_keys':['g'],'order':'t','value':'v'})
bad('data.rename_columns',{'rows':[{'a':1,'b':2}],'mapping':{'a':'b'}})
bad('data.rename_columns',{'rows':[],'mapping':{'a':'x','b':'x'}})
bad('data.rename_columns',{'rows':[{'a':1}],'mapping':{'a':'__proto__'}})
bad('data.rename_columns',{'rows':[{'a':1}],'mapping':{'a':None}})
(P/'execution-bridge/p10w4-cases.json').write_text(json.dumps({'positive':positive,'negative':negative},indent=2)+'\n');print(len(positive),len(negative))
