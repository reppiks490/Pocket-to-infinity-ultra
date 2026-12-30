import json,sys,pathlib,itertools,copy
from jsonschema import Draft202012Validator
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'execution-bridge'))
from pocket_executor import Executor
from workflow import run_workflow
e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError('network forbidden')))
V='dev.openapi_response_validate';F='dev.openapi_response_fixtures';R='dev.openapi_response_regression';S='dev.openapi_skeleton'
matrix=[];negative=[];checks=0
def call(route,a,record=True):
 r=e.run(route,a,'execute');assert r['status']=='EXECUTED',r
 if route!=S:assert r['result']['response_received'] is False
 if record:matrix.append([route,a,r['result']])
 return r['result']
def endpoint(code,method='GET',fields=None):
 return {'method':method,'path':'/items','operation_id':'getItems','summary':'Synthetic inventory summary','parameters':[],'request_fields':[],'response_status':code,'response_fields':fields or []}
def skel(ep):return {'title':'Synthetic Items','version':'1.0.0','endpoints':[ep]}
def doc(ep):return call(S,skel(ep),False)['document']
def fields(required=True):
 return [{'name':k,'type':t,'required':required if k!='flag' else False} for k,t in [('label','string'),('quantity','integer'),('weight','number'),('flag','boolean')]]
def expected(d,r):
 if r['path'] not in d['paths'] or r['method'].lower() not in d['paths'][r['path']]:return False
 response=d['paths'][r['path']][r['method'].lower()]['responses'];code,body=next(iter(response.items()))
 if str(r['status'])!=code:return False
 if 'content' not in body:return r['body'] is None and r['content_type'] is None
 if r['body'] is None or r['content_type']!='application/json':return False
 return Draft202012Validator(body['content']['application/json']['schema']).is_valid(r['body'])
def arg(d,status,ctype,body,method='GET',path='/items'):return dict(document=d,method=method,path=path,status=status,content_type=ctype,body=body)
base={'label':'sample','quantity':7,'weight':1.5,'flag':True}
bodies=[None,{},base,{'label':'x','quantity':2,'weight':3},dict(base,quantity='7'),dict(base,quantity=True),dict(base,weight='bad'),dict(base,label=4),dict(base,flag=0),dict(base,unused=3)]
docs=[doc(endpoint(200,fields=fields(True))),doc(endpoint(201,'POST',fields(False))),doc(endpoint(204,'DELETE')),doc(endpoint(200,'HEAD')),doc(endpoint(202,fields=[]))]
for d in docs:
 path=next(iter(d['paths']));method=next(iter(d['paths'][path])).upper();correct=int(next(iter(d['paths'][path][method.lower()]['responses'])))
 for status,ctype,body in itertools.product([correct,404],[None,'application/json','text/plain'],bodies):
  a=arg(d,status,ctype,body,method,path);out=call(V,a);assert out['valid']==expected(d,a),(a,out);checks+=1
 a={'document':d,'method':method,'path':path};f=call(F,a);assert f['count']==len(f['fixtures']) and len({x['name'] for x in f['fixtures']})==f['count']
 assert any(x['expected_valid'] for x in f['fixtures']) and any(not x['expected_valid'] for x in f['fixtures'])
 for x in f['fixtures']:
  assert x['expected_valid']==expected(d,x['response']),(x,d);checks+=1
 reg=call(R,{'document':d,'fixtures':f['fixtures']});assert reg['all_matched'] and reg['checked']==f['count'];checks+=1
# Unknown but well-formed operation and status mismatch must not masquerade as valid.
d=docs[0];a=arg(d,200,'application/json',base,path='/elsewhere');out=call(V,a);assert not out['valid'] and not out['operation_found'];checks+=1
new=fields(True);new[1]['type']='string';updated=doc(endpoint(200,fields=new));f=call(F,{'document':d,'method':'GET','path':'/items'},False)
reg=call(R,{'document':updated,'fixtures':f['fixtures']});changed=[x['name'] for x in f['fixtures'] if x['expected_valid']!=expected(updated,x['response'])];assert reg['changed_expectations']==changed and changed;checks+=1
a=arg(d,200,'application/json',base)
negative.extend((V,{**a,**x}) for x in [{'status':True},{'status':99},{'status':600},{'content_type':4},{'body':[]},{'method':'INVALID'},{'document':{'openapi':'3.1.0'}}])
negative.extend((F,x) for x in [{'document':d,'method':'GET','path':'/unknown'},{'document':d,'method':'bad','path':'/items'}])
negative.extend((R,x) for x in [{'document':d,'fixtures':[]},{'document':d,'fixtures':[f['fixtures'][0]]*2},{'document':d,'fixtures':[dict(f['fixtures'][0],expected_valid=1)]}])
for route,a in negative:
 for mode in ('plan','execute'):assert e.run(route,a,mode)['status']=='REFUSED',(route,a)
ref=lambda s,p:{'$ref':s,'path':p}
steps=[{'id':'old','route':S,'arguments':skel(endpoint(200,fields=fields(True)))},{'id':'fixtures','route':F,'arguments':{'document':ref('old','/document'),'method':'GET','path':'/items'}},{'id':'new','route':S,'arguments':skel(endpoint(200,fields=new))},{'id':'regression','route':R,'arguments':{'document':ref('new','/document'),'fixtures':ref('fixtures','/fixtures')}}]
w=run_workflow(e,steps,'execute');assert w['status']=='WORKFLOW_EXECUTED',w;results={x['id']:x['receipt']['result'] for x in w['steps']};assert results['regression']['changed_expectations']==changed
(root/'p09w17-reference.json').write_text(json.dumps({'matrix':matrix,'negative':negative,'steps':steps,'expected':results,'sqlite_oracles':checks,'changed_expectations':changed},separators=(',',':')))
print(len(matrix),'positive executions;',checks,'independent JSON Schema controls;',len(negative),'malformed; actual 4-step response-contract workflow found changed expectations',changed)
