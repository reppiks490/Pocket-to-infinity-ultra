import json,sys,pathlib,itertools,sqlite3,operator,collections
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor
from workflow import run_workflow
e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError('network forbidden')))
G='dev.sqlite_group_report';T='dev.sqlite_top_per_group';D='dev.sqlite_table_ddl';I='dev.sqlite_insert_template'
matrix=[];negative=[];sqlite_checks=0
def call(route,a,record=True):
 r=e.run(route,a,'execute');assert r['status']=='EXECUTED',r;assert r['result']['executed'] is False
 if record:matrix.append([route,a,r['result']])
 return r['result']
def col(n,t,nullable):return dict(name=n,type=t,nullable=nullable)
schema=dict(table='pocket_ranked',columns=[col('id','INTEGER',False),col('category','TEXT',True),col('units','INTEGER',True),col('region','TEXT',False)],primary_key='id')
rows=[dict(id=i,category=g,units=v,region=r) for i,g,v,r in [(1,'A',4,'E'),(2,'A',4,'W'),(3,'A',None,'E'),(4,'B',2,'W'),(5,'B',7,'W'),(6,'B',None,'E'),(7,None,4,'E'),(8,None,None,'W'),(9,'C',None,'W'),(10,'C',None,'E')]]
db=sqlite3.connect(':memory:');ddl=call(D,{'schema':schema},False);ins=call(I,{'schema':schema,'rows':rows},False);db.execute(ddl['statements'][0]);db.executemany(ins['statement'],ins['parameters'])
def nullkey(x):return (x is not None,x)
def grouping(keys):
 groups=collections.defaultdict(list)
 for r in rows:groups[tuple(r[k] for k in keys)].append(r)
 return sorted(groups.items(),key=lambda pair:tuple(nullkey(v) for v in pair[0]))
aggs=[dict(function=f,column=c,alias=alias) for f,c,alias in [('COUNT',None,'nrows'),('COUNT','units','nvals'),('SUM','units','total'),('AVG','units','mean'),('MIN','units','minimum'),('MAX','units','maximum'),('MIN','region','first_region')]]
def calc(f,c,rr):
 vals=[r[c] for r in rr if c is not None and r[c] is not None]
 if f=='COUNT':return len(rr) if c is None else len(vals)
 if not vals:return None
 return {'SUM':lambda:sum(vals),'AVG':lambda:sum(vals)/len(vals),'MIN':lambda:min(vals),'MAX':lambda:max(vals)}[f]()
def base(keys=['category'],minimum=1,limit=20):return dict(schema=schema,group_by=keys,aggregates=aggs,minimum_count=minimum,limit=limit)
for keys,n,l in itertools.product([['category'],['region'],['category','region'],['region','category']],[1,2,3,20],[1,3,20]):
 a=base(keys,n,l);out=call(G,a);actual=db.execute(out['statement'],out['parameters']).fetchall();expected=[key+tuple(calc(x['function'],x['column'],rr) for x in aggs) for key,rr in grouping(keys) if len(rr)>=n][:l];assert actual==expected,(actual,expected,a);sqlite_checks+=1
def rank(keys=['category'],direction='DESC',n=2,l=20):return dict(schema=schema,partition_by=keys,order_by=[dict(column='units',direction=direction)],rank_alias='ranked',top_n=n,limit=l)
for keys,direction,n,l in itertools.product([['category'],['region'],['category','region']],['ASC','DESC'],[1,2,20],[1,3,20]):
 a=rank(keys,direction,n,l);out=call(T,a);actual=db.execute(out['statement'],out['parameters']).fetchall();expected=[]
 for key,rr in grouping(keys):
  ordered=sorted(sorted(rr,key=lambda r:r['id']),key=lambda r:nullkey(r['units']),reverse=direction=='DESC')
  expected.extend(tuple(r[k] for k in ['id','category','units','region'])+(j+1,) for j,r in enumerate(ordered[:n]))
 assert actual==expected[:l],(actual,expected,a);sqlite_checks+=1
negative.extend((G,a) for a in [{**base(),'group_by':[]},{**base(),'group_by':['unknown']},{**base(),'group_by':['category','category']},{**base(),'aggregates':[]},{**base(),'aggregates':[dict(function='SUM',column='region',alias='x')]},{**base(),'aggregates':[dict(function='MIN',column=None,alias='x')]},{**base(),'aggregates':[dict(function='COUNT',column=None,alias='Category')]},{**base(),'aggregates':[dict(function='ABS',column='units',alias='x')]},{**base(),'minimum_count':0},{**base(),'limit':257}])
negative.extend((T,a) for a in [{**rank(),'schema':{**schema,'primary_key':None}},{**rank(),'partition_by':[]},{**rank(),'partition_by':['unknown']},{**rank(),'order_by':[]},{**rank(),'order_by':[dict(column='units',direction='INVALID')]},{**rank(),'rank_alias':'ID'},{**rank(),'top_n':0},{**rank(),'limit':257}])
for route,a in negative:
 for mode in ('plan','execute'):assert e.run(route,a,mode)['status']=='REFUSED',(route,a)
ref=lambda s,p:{'$ref':s,'path':p}
steps=[{'id':'table','route':D,'arguments':{'schema':schema}},{'id':'group_report','route':G,'arguments':{**base(),'schema':ref('table','/schema')}},{'id':'shortlist','route':T,'arguments':{**rank(),'schema':ref('table','/schema')}}]
w=run_workflow(e,steps,'execute');assert w['status']=='WORKFLOW_EXECUTED',w;results={x['id']:x['receipt']['result'] for x in w['steps']}
report=db.execute(results['group_report']['statement'],results['group_report']['parameters']).fetchall();shortlist=db.execute(results['shortlist']['statement'],results['shortlist']['parameters']).fetchall()
assert [v[:4] for v in report]==[(None,2,1,4),('A',3,2,8),('B',3,2,9),('C',2,0,None)]
assert [v[0] for v in shortlist]==[7,8,1,2,5,4,9,10];sqlite_checks+=2;db.close()
(root/'p09w16-reference.json').write_text(json.dumps({'matrix':matrix,'negative':negative,'steps':steps,'expected':results,'sqlite_oracles':sqlite_checks,'sqlite_version':sqlite3.sqlite_version,'report_rows':report,'shortlist_rows':shortlist},separators=(',',':')))
print(len(matrix),'positive calls;',sqlite_checks,'independent in-memory SQLite checks;',len(negative),'malformed; actual 3-step reporting artifact chain verified')
