import json,sys,pathlib,itertools,sqlite3,copy
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor
from workflow import run_workflow
e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError('network forbidden')))
D='dev.sqlite_table_ddl';M='dev.sqlite_additive_migration';I='dev.sqlite_insert_template'
matrix=[];negative=[];sqlite_checks=0
def call(route,a):
 r=e.run(route,a,'execute');assert r['status']=='EXECUTED',r;assert r['result']['executed'] is False;matrix.append([route,a,r['result']]);return r['result']
def col(n,t,nullable):return dict(name=n,type=t,nullable=nullable)
before=dict(table='inventory',columns=[col('id','INTEGER',False),col('value','TEXT',False)],primary_key='id')
for typ,nullable,table,pk in itertools.product(['INTEGER','REAL','TEXT'],[True,False],['inventory','select'],['id',None]):
 schema=dict(table=table,columns=[col('id','INTEGER',False),col('value',typ,nullable)],primary_key=pk)
 ddl=call(D,{'schema':schema});db=sqlite3.connect(':memory:');db.execute(ddl['statements'][0]);actual=db.execute('PRAGMA table_info("'+table+'")').fetchall();assert [(x[1],x[2],bool(x[3]),bool(x[5])) for x in actual]==[(c['name'],c['type'],not c['nullable'],c['name']==pk) for c in schema['columns']];sqlite_checks+=1
 v={'INTEGER':7,'REAL':2.75,'TEXT':"quoted ' text ; select"}[typ];rows=[dict(id=1,value=v),dict(id=2,value=None if nullable else v)]
 ins=call(I,dict(schema=schema,rows=rows));assert ins['parameters']==[[r['id'],r['value']] for r in rows];db.executemany(ins['statement'],ins['parameters']);assert db.execute('SELECT "id","value" FROM "'+table+'" ORDER BY "id"').fetchall()==[tuple(r) for r in ins['parameters']];sqlite_checks+=1;db.close()
for n in range(1,21):
 after={**before,'columns':before['columns']+[col('extra'+str(k),['INTEGER','REAL','TEXT'][k%3],True) for k in range(n)]}
 ddl=call(D,{'schema':before});migration=call(M,{'before':before,'after':after});assert migration['additive_only'] and len(migration['statements'])==n
 db=sqlite3.connect(':memory:');db.execute(ddl['statements'][0]);db.execute('INSERT INTO inventory(id,value) VALUES(?,?)',(9,'existing'))
 for s in migration['statements']:db.execute(s)
 assert [x[1] for x in db.execute('PRAGMA table_info(inventory)')]==[x['name'] for x in after['columns']];assert db.execute('SELECT * FROM inventory').fetchone()==(9,'existing')+(None,)*n;sqlite_checks+=1;db.close()
for modified,codes in [
 ({**before,'table':'other'},['TABLE_CHANGED']),
 ({**before,'primary_key':None},['PRIMARY_KEY_CHANGED']),
 ({**before,'columns':[before['columns'][0]]},['COLUMN_REMOVED_OR_REORDERED']),
 ({**before,'columns':list(reversed(before['columns']))},['COLUMN_REMOVED_OR_REORDERED','COLUMN_CONTRACT_CHANGED']),
 ({**before,'columns':[before['columns'][0],col('value','REAL',False)]},['COLUMN_CONTRACT_CHANGED']),
 ({**before,'columns':before['columns']+[col('new','INTEGER',False)]},['NON_NULL_COLUMN_ADDED']),
]:
 r=call(M,dict(before=before,after=modified));assert r['blocking_reasons']==codes and not r['statements'] and not r['additive_only']
r=call(M,dict(before=before,after=before));assert r['additive_only'] and not r['statements']
for schema in [{**before,'table':'sqlite_internal'},{**before,'columns':before['columns']+[col('ID','TEXT',True)]},{**before,'columns':[col('id','TEXT',True)]},{**before,'columns':[col('id','BLOB',False)]},{**before,'columns':[]},{**before,'table':'not permitted'}]:negative.append([D,{'schema':schema}])
for rr in [[],[{'id':1}],[{'id':1,'value':'x','extra':1}],[{'id':True,'value':'x'}],[{'id':1,'value':'x'},{'id':1,'value':'y'}],[{'id':1,'value':'x'*513}]]:negative.append([I,{'schema':before,'rows':rr}])
negative.append([M,{'before':before,'after':{**before,'columns':[]}}])
for route,a in negative:
 for mode in ('plan','execute'):assert e.run(route,a,mode)['status']=='REFUSED',(route,a)
# Actual local artifact workflow: old DDL → additive review using returned old schema → insert template.
after={**before,'columns':before['columns']+[col('note','TEXT',True)]}
ref=lambda s,p:{'$ref':s,'path':p}
steps=[{'id':'table','route':D,'arguments':{'schema':before}},{'id':'migration','route':M,'arguments':{'before':ref('table','/schema'),'after':after}},{'id':'rows','route':I,'arguments':{'schema':after,'rows':[dict(id=1,value='first',note="quoted ' sample"),dict(id=2,value='second')]}}]
w=run_workflow(e,steps,'execute');assert w['status']=='WORKFLOW_EXECUTED',w;results={x['id']:x['receipt']['result'] for x in w['steps']}
db=sqlite3.connect(':memory:');db.execute(results['table']['statements'][0]);db.execute("INSERT INTO inventory(id,value) VALUES(?,?)",(9,'existing'))
for s in results['migration']['statements']:db.execute(s)
db.executemany(results['rows']['statement'],results['rows']['parameters'])
actual=db.execute('SELECT * FROM inventory ORDER BY id').fetchall();assert actual==[(1,'first',"quoted ' sample"),(2,'second',None),(9,'existing',None)];db.close();sqlite_checks+=1
(root/'p09w13-reference.json').write_text(json.dumps({'matrix':matrix,'negative':negative,'steps':steps,'expected':results,'jsonschema_oracles':0,'sqlite_oracles':sqlite_checks,'sqlite_version':sqlite3.sqlite_version,'actual_synthetic_rows':actual},separators=(',',':')))
print(len(matrix),'route positives;',sqlite_checks,'actual SQLite in-memory independent schema/row controls;',len(negative),'negative; real artifact workflow and synthetic DB verified; SQLite',sqlite3.sqlite_version)
