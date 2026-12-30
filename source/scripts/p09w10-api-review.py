import json,sys,pathlib,copy,itertools
from jsonschema import Draft202012Validator
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'execution-bridge'))
from pocket_executor import Executor
from routing import recommendation
from workflow import run_workflow
e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError('network forbidden')))
D='dev.openapi_contract_diff';V='dev.openapi_request_validate';G='dev.openapi_skeleton'
F=lambda n,t,r:dict(name=n,type=t,required=r)
P=lambda n,w,t,r:{**F(n,t,r),'in':w}
def endpoint(path='/items/{id}',method='PATCH',oid='updateItem',summary='Update item',params=None,req=None,code=200,resp=None):
 return dict(path=path,method=method,operation_id=oid,summary=summary,parameters=[P('id','path','string',True),P('dry','query','boolean',False)] if params is None else params,request_fields=[F('quantity','integer',True),F('label','string',False)] if req is None else req,response_status=code,response_fields=[F('id','string',True)] if resp is None else resp)
def api(rows):return {'title':'Inventory','version':'1.0.0','endpoints':rows}
def gen(rows):
 r=e.run(G,api(rows),'execute');assert r['status']=='EXECUTED',r;return r['result']['document']
def call(route,a):
 r=e.run(route,a,'execute');assert r['status']=='EXECUTED',r;return r['result']
base=endpoint();doc=gen([base]);matrix=[];neg=[]
# Independent standards-based oracle: parameter maps and request body checked using installed JSON Schema.
schemas={
'path':{'type':'object','properties':{'id':{'type':'string'}},'required':['id'],'additionalProperties':False},
'query':{'type':'object','properties':{'dry':{'type':'boolean'}},'required':[],'additionalProperties':False},
'body':{'type':'object','properties':{'quantity':{'type':'integer'},'label':{'type':'string'}},'required':['quantity'],'additionalProperties':False}}
for path,query,body in itertools.product([{'id':'x'},{},{'id':3},{'id':'x','extra':'y'}],[{}, {'dry':True},{'dry':1},{'unknown':True}],[None,{}, {'quantity':3},{'quantity':'3'},{'quantity':4,'label':'x'},{'quantity':4,'extra':2}]):
 a={'document':doc,'method':'PATCH','path':'/items/{id}','path_parameters':path,'query_parameters':query,'body':body}
 want=all(Draft202012Validator(schemas[k]).is_valid(v) for k,v in [('path',path),('query',query),('body',body)])
 r=call(V,a);assert r['valid']==want and r['request_dispatched'] is False
 matrix.append([V,a,r])
a={**matrix[0][1],'method':'GET'};r=call(V,a);assert r['issues']==[{'location':'operation','name':None,'code':'UNKNOWN_OPERATION'}];matrix.append([V,a,r])
# Independent exact hand-predicted change records across scalar type and required flag transitions.
for typ,req in itertools.product(['string','integer','number','boolean'],[False,True]):
 after=copy.deepcopy(base);after['request_fields'][0]=F('quantity',typ,req)
 a={'before':doc,'after':gen([after])};r=call(D,a)
 before={'type':'integer','required':True};now={'type':typ,'required':req}
 expected=[] if now==before else [{'path':'/items/{id}','method':'PATCH','changes':[{'field':'request_fields','name':'quantity','before':before,'after':now}]}]
 assert r['changed_operations']==expected and r['review_required']==bool(expected) and r['compatibility_proven'] is False;matrix.append([D,a,r])
for kind,mut,want in [('status',{'response_status':201},{'field':'response_status','before':200,'after':201}),('id',{'operation_id':'updateV2'},{'field':'operation_id','before':'updateItem','after':'updateV2'}),('parameter',{'parameters':[P('id','path','string',True),P('dry','query','boolean',True)]},{'field':'parameters','name':'query:dry','before':{'type':'boolean','required':False},'after':{'type':'boolean','required':True}}),('response',{'response_fields':[]},{'field':'response_fields','name':'id','before':{'type':'string','required':True},'after':None})]:
 a={'before':doc,'after':gen([{**base,**mut}])};r=call(D,a);assert r['changed_operations'][0]['changes']==[want];matrix.append([D,a,r])
a={'before':doc,'after':gen([{**base,'summary':'Changed docs'}])};r=call(D,a);assert r['documentation_changed']==[{'path':'/items/{id}','method':'PATCH'}] and not r['review_required'];matrix.append([D,a,r])
other=endpoint('/other','GET','readOther',params=[],req=[],resp=[])
a={'before':doc,'after':gen([other])};r=call(D,a);assert r['added_operations']==[{'path':'/other','method':'GET'}] and r['removed_operations']==[{'path':'/items/{id}','method':'PATCH'}] and r['review_required'];matrix.append([D,a,r])
# Malformed document controls apply to both routes; unsupported constructs never accepted.
for mutation in range(9):
 x=copy.deepcopy(doc);op=x['paths']['/items/{id}']['patch']
 if mutation==0:x['servers']=[{'url':'https://example.org'}]
 elif mutation==1:x['openapi']='3.0.0'
 elif mutation==2:op['requestBody']['required']=1
 elif mutation==3:op['requestBody']['content']['application/json']['schema']['additionalProperties']=True
 elif mutation==4:op['operationId']='constructor'
 elif mutation==5:op['responses']['200']['description']='Other'
 elif mutation==6:op['parameters'][0]['schema']={'$ref':'#/secret'}
 elif mutation==7:op['requestBody']['content']['application/json']['schema']['required'].append('unknown')
 else:op['parameters'].reverse()
 neg.extend([[D,{'before':doc,'after':x}],[V,{**matrix[0][1],'document':x}]])
for a in [{**matrix[0][1],'body':[]},{**matrix[0][1],'query_parameters':[]},{**matrix[0][1],'method':'TRACE'},{**matrix[0][1],'path':'/../x'},{**matrix[0][1],'path_parameters':{'constructor':'x'}}]:neg.append([V,a])
for route,a in neg:assert e.run(route,a,'execute')['status']=='REFUSED',(route,a)
# Actual build → compare migration → validate request against new skeleton.
new={**base,'request_fields':[F('quantity','integer',True),F('tag','string',True)]}
ref=lambda id:{'$ref':id,'path':'/document'}
steps=[{'id':'old','intent':'route:'+G,'arguments':api([base])},{'id':'new','intent':'route:'+G,'arguments':api([new])},{'id':'review','intent':'route:'+D,'arguments':{'before':ref('old'),'after':ref('new')}},{'id':'validate','intent':'route:'+V,'arguments':{'document':ref('new'),'method':'PATCH','path':'/items/{id}','path_parameters':{'id':'A'},'query_parameters':{},'body':{'quantity':2}}}]
intents={'workflow_intents':steps};p=recommendation(e,'Build and validate API migration',intents);assert p['status']=='INTENT_WORKFLOW_PLANNED',p
w=run_workflow(e,p['steps'],'execute');assert w['status']=='WORKFLOW_EXECUTED',w
assert w['steps'][2]['receipt']['result']['review_required'];assert w['steps'][3]['receipt']['result']['issues']==[{'location':'body','name':'tag','code':'MISSING'}]
artifact={'before':doc,'after':gen([new]),'contract_review':w['steps'][2]['receipt']['result'],'request_review':w['steps'][3]['receipt']['result']}
pathlib.Path('p09w10-api-migration.json').write_text(json.dumps(artifact,indent=2)+'\n')
pathlib.Path('p09w10-reference.json').write_text(json.dumps({'matrix':matrix,'negative':neg,'workflow_intents':intents,'workflow_steps':p['steps'],'workflow_receipt':w},indent=2)+'\n')
print(json.dumps({'positive':len(matrix),'request_jsonschema_oracles':96,'contract_hand_oracles':14,'negative':len(neg),'workflow':'WORKFLOW_EXECUTED'}))
