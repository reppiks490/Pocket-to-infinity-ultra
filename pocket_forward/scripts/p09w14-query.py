import json,sys,pathlib,itertools,sqlite3,operator
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor
from workflow import run_workflow
e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError('network forbidden')))
S='dev.sqlite_select_template';J='dev.sqlite_join_template';X='dev.sqlite_index_ddl';D='dev.sqlite_table_ddl';I='dev.sqlite_insert_template'
matrix=[];negative=[];sqlite_checks=0
def call(route,a,record=True):
 r=e.run(route,a,'execute');assert r['status']=='EXECUTED',r;assert r['result']['executed'] is False
 if record:matrix.append([route,a,r['result']])
 return r['result']
def col(n,t,nullable):return dict(name=n,type=t,nullable=nullable)
schema=dict(table='inventory',columns=[col('id','INTEGER',False),col('label','TEXT',False),col('rating','REAL',True),col('category','INTEGER',True)],primary_key='id')
second=dict(table='categories',columns=[col('id','INTEGER',False),col('name','TEXT',False)],primary_key='id')
rows=[dict(id=1,label='A',rating=1.5,category=1),dict(id=2,label="quoted ' text",rating=None,category=2),dict(id=3,label='C',rating=3.5,category=1),dict(id=4,label='B',rating=2.5,category=9),dict(id=5,label='B',rating=None,category=None)]
cats=[dict(id=1,name='one'),dict(id=2,name='two')]
db=sqlite3.connect(':memory:')
for sch,rr in [(schema,rows),(second,cats)]:
 ddl=call(D,{'schema':sch},False);ins=call(I,{'schema':sch,'rows':rr},False);db.execute(ddl['statements'][0]);db.executemany(ins['statement'],ins['parameters'])
def qbase(filters,order='ASC',limit=20,offset=0):return dict(schema=schema,columns=['id','label','rating'],filters=filters,order_by=[dict(column='id',direction=order)],limit=limit,offset=offset)
# Independent Python predicate semantics, including SQL NULL handling.
preds=[('id','GE',3),('id','LT',3),('id','LE',3),('id','GT',2),('id','EQ',2),('id','NE',2),('id','IN',[1,3,5]),('rating','IS_NULL',None),('rating','NOT_NULL',None),('rating','GE',2),('rating','NE',2.5),('label','EQ',"quoted ' text")]
ops={'GE':operator.ge,'LT':operator.lt,'LE':operator.le,'GT':operator.gt,'EQ':operator.eq,'NE':operator.ne}
def test(row,key,op,v):
 x=row[key]
 if op=='IS_NULL':return x is None
 if op=='NOT_NULL':return x is not None
 if x is None:return False
 if op=='IN':return x in v
 return ops[op](x,v)
for (key,op,v),order,offset in itertools.product(preds,['ASC','DESC'],[0,1]):
 a=qbase([dict(column=key,operator=op,value=v)],order,2,offset);out=call(S,a);actual=db.execute(out['statement'],out['parameters']).fetchall()
 expected=[(r['id'],r['label'],r['rating']) for r in sorted(rows,key=lambda r:r['id'],reverse=order=='DESC') if test(r,key,op,v)][offset:offset+2]
 assert actual==expected,(a,actual,expected);assert out['stable_order_by_declared_key'];sqlite_checks+=1
for p,q in itertools.combinations(preds[:6],2):
 filters=[dict(column=x[0],operator=x[1],value=x[2]) for x in (p,q)];out=call(S,qbase(filters));actual=db.execute(out['statement'],out['parameters']).fetchall();expected=[(r['id'],r['label'],r['rating']) for r in rows if test(r,*p) and test(r,*q)];assert actual==expected;sqlite_checks+=1
# Ensure bound string remains data, not executable text.
assert db.execute('SELECT COUNT(*) FROM inventory').fetchone()==(5,)
joinbase=dict(left_schema=schema,right_schema=second,join_type='LEFT',join_on=[{'left':'category','right':'id'}],projection=[dict(side='left',column='id',alias='id'),dict(side='right',column='name',alias='category_name')],order_by=[dict(column='id',direction='ASC')],limit=20)
for kind,direction,limit in itertools.product(['INNER','LEFT'],['ASC','DESC'],[1,3,20]):
 a={**joinbase,'join_type':kind,'order_by':[dict(column='id',direction=direction)],'limit':limit};out=call(J,a);actual=db.execute(out['statement'],out['parameters']).fetchall();expected=[]
 for r in rows:
  matches=[x for x in cats if r['category'] is not None and x['id']==r['category']]
  if matches:expected.extend((r['id'],x['name']) for x in matches)
  elif kind=='LEFT':expected.append((r['id'],None))
 expected.sort(reverse=direction=='DESC');assert actual==expected[:limit];sqlite_checks+=1
for i,(names,directions) in enumerate(itertools.product([['label'],['category','rating'],['rating','id']],[['ASC','DESC'],['DESC','ASC']])):
 a=dict(schema=schema,index_name='ix'+str(i),columns=[dict(column=n,direction=directions[j]) for j,n in enumerate(names)]);out=call(X,a);db.execute(out['statements'][0]);actual=[(x[2],bool(x[3])) for x in db.execute('PRAGMA index_xinfo("ix'+str(i)+'")') if x[5]]
 assert actual==[(n,directions[j]=='DESC') for j,n in enumerate(names)];assert not out['index_use_proven'];sqlite_checks+=1
bad=[{**qbase([]),'columns':['unknown']},{**qbase([]),'columns':['id','id']},{**qbase([]),'offset':1,'order_by':[]},{**qbase([]),'filters':[dict(column='id',operator='IN',value=[])]},{**qbase([]),'filters':[dict(column='id',operator='EQ',value=None)]},{**qbase([]),'filters':[dict(column='id',operator='EQ',value=True)]},{**qbase([]),'filters':[dict(column='rating',operator='IS_NULL',value=1)]},{**qbase([]),'limit':257},{**qbase([]),'order_by':[dict(column='id',direction='invalid')]}]
negative.extend((S,a) for a in bad)
negative.extend((J,a) for a in [{**joinbase,'join_type':'CROSS'},{**joinbase,'join_on':[{'left':'label','right':'id'}]},{**joinbase,'projection':[dict(side='right',column='name',alias='dup'),dict(side='left',column='id',alias='DUP')]},{**joinbase,'order_by':[dict(column='not_projected',direction='ASC')]}])
negative.extend((X,a) for a in [dict(schema=schema,index_name='sqlite_internal',columns=[dict(column='id',direction='ASC')]),dict(schema=schema,index_name='ix',columns=[]),dict(schema=schema,index_name='ix',columns=[dict(column='id',direction='ASC'),dict(column='id',direction='DESC')])])
for route,a in negative:
 for mode in ('plan','execute'):assert e.run(route,a,mode)['status']=='REFUSED',(route,a)
# Actual local artifact chain: table output schema feeds SELECT and index, then join.
ref=lambda s,p:{'$ref':s,'path':p}
steps=[{'id':'table','route':D,'arguments':{'schema':schema}},{'id':'select','route':S,'arguments':{**qbase([dict(column='id',operator='GE',value=2)],'ASC',3,0),'schema':ref('table','/schema')}},{'id':'index','route':X,'arguments':{'schema':ref('table','/schema'),'index_name':'ix_query','columns':[dict(column='category',direction='ASC'),dict(column='id',direction='ASC')]}},{'id':'join','route':J,'arguments':{**joinbase,'left_schema':ref('table','/schema')}}]
w=run_workflow(e,steps,'execute');assert w['status']=='WORKFLOW_EXECUTED',w;results={x['id']:x['receipt']['result'] for x in w['steps']}
row_select=db.execute(results['select']['statement'],results['select']['parameters']).fetchall();assert [x[0] for x in row_select]==[2,3,4]
db.execute(results['index']['statements'][0]);assert db.execute(results['select']['statement'],results['select']['parameters']).fetchall()==row_select
row_join=db.execute(results['join']['statement'],results['join']['parameters']).fetchall();assert row_join==[(1,'one'),(2,'two'),(3,'one'),(4,None),(5,None)];sqlite_checks+=2;db.close()
(root/'p09w14-reference.json').write_text(json.dumps({'matrix':matrix,'negative':negative,'steps':steps,'expected':results,'sqlite_oracles':sqlite_checks,'sqlite_version':sqlite3.sqlite_version,'actual_select_rows':row_select,'actual_join_rows':row_join},separators=(',',':')))
print(len(matrix),'positive calls;',sqlite_checks,'independent in-memory SQLite checks;',len(negative),'malformed; actual 4-step query artifact chain verified')
