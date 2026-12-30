import copy,json,sys,pathlib,random
from jsonschema import Draft202012Validator
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'execution-bridge'))
from pocket_executor import Executor
from workflow import run_workflow
from routing import recommendation
e=Executor(lambda *a:(_ for _ in ()).throw(AssertionError('network forbidden')))
route='dev.openapi_skeleton'
F=lambda n,t,r:dict(name=n,type=t,required=r)
P=lambda n,w,t,r:{**F(n,t,r),'in':w}
def ep(method,path,oid,parameters=(),request=(),code=200,response=()):
 return dict(method=method,path=path,operation_id=oid,summary='Endpoint '+oid,parameters=list(parameters),request_fields=list(request),response_status=code,response_fields=list(response))
def api(endpoints):return {'title':'Inventory service','version':'1.2.3','endpoints':endpoints}
spec=api([ep('POST','/items','createItem',request=[F('label','string',True),F('quantity','integer',False)],code=201,response=[F('id','string',True)]),ep('GET','/items/{id}','getItem',[P('id','path','string',True),P('detail','query','boolean',False)],response=[F('id','string',True),F('label','string',True)]),ep('PATCH','/items/{id}','updateItem',[P('id','path','string',True)],request=[F('quantity','integer',True)],response=[F('id','string',True)]),ep('DELETE','/items/{id}','deleteItem',[P('id','path','string',True)],code=204)])
values={'string':'x','integer':3,'number':2.5,'boolean':True};wrong={'string':3,'integer':'x','number':'x','boolean':'x'}
def oracle(a,r):
 d=r['document'];assert d['openapi']=='3.1.0' and d['info']=={'title':a['title'],'version':a['version']};assert r['operation_count']==len(a['endpoints']) and r['path_count']==len(set(x['path'] for x in a['endpoints']))
 assert 'servers' not in d and 'security' not in d and not r['server_started'] and not r['authentication_implemented']
 checks=0
 for row in a['endpoints']:
  op=d['paths'][row['path']][row['method'].lower()]
  assert op['operationId']==row['operation_id'] and op['summary']==row['summary']
  assert {(p['name'],p['in'],p['required'],p['schema']['type']) for p in op['parameters']}=={(p['name'],p['in'],p['required'],p['type']) for p in row['parameters']}
  response=op['responses'][str(int(row['response_status']))]
  for fields,container in [(row['request_fields'],op.get('requestBody')),(row['response_fields'],response if 'content'in response else None)]:
   if not fields:assert container is None;continue
   schema=container['content']['application/json']['schema'];Draft202012Validator.check_schema(schema);valid=Draft202012Validator(schema)
   minimal={f['name']:values[f['type']] for f in fields if f['required']};all_fields={f['name']:values[f['type']] for f in fields}
   assert valid.is_valid(minimal) and valid.is_valid(all_fields);assert not valid.is_valid({**all_fields,'unexpected':1});checks+=3
   for f in fields:
    assert not valid.is_valid({**all_fields,f['name']:wrong[f['type']]});checks+=1
    if f['required']:
     missing=dict(all_fields);missing.pop(f['name']);assert not valid.is_valid(missing);checks+=1
  if row['request_fields']:assert op['requestBody']['required']==any(f['required'] for f in row['request_fields'])
 return checks
random.seed(909);matrix=[];neg=[];checks=0;schema=e.describe(route)['input_schema'];Draft202012Validator.check_schema(schema)
for i in range(100):
 method=random.choice(['GET','POST','PUT','PATCH','DELETE','HEAD','OPTIONS']);path='/v'+str(i)+'/{itemId}' if i%2 else '/';parameters=[P('itemId','path','integer',True)] if i%2 else []
 parameters.append(P('limit','query','integer',False))
 req=[F('f'+str(j),random.choice(list(values)),bool(random.getrandbits(1))) for j in range(i%5)] if method in ('POST','PUT','PATCH') else []
 code=204 if i%7==0 else random.choice([200,201,202]);res=[F('r'+str(j),random.choice(list(values)),bool(random.getrandbits(1))) for j in range(i%4)] if method!='HEAD' and code!=204 else []
 a=api([ep(method,path,'operation'+str(i),parameters,req,code,res)]);Draft202012Validator(schema).validate(a)
 r=e.run(route,a,'execute');assert r['status']=='EXECUTED',r;checks+=oracle(a,r['result']);matrix.append([a,r['result']])
r=e.run(route,spec,'execute');assert r['status']=='EXECUTED';checks+=oracle(spec,r['result']);matrix.append([spec,r['result']])
p=copy.deepcopy(spec);p['endpoints'].reverse()
for row in p['endpoints']:
 for k in ('parameters','request_fields','response_fields'):row[k].reverse()
x=e.run(route,p,'execute');assert x['result']==r['result'];matrix.append([p,r['result']])
b=api([ep('GET','/x/{id}','getX',[P('id','path','string',True)])])
for k,v in [('path','/x/../a'),('path','/x//foo'),('path','/x/{id}/{id}'),('path','/x/%2E'),('path','https://example.com/x'),('path','/x/{other}'),('method','TRACE'),('operation_id','constructor'),('parameters',[]),('parameters',[P('id','path','string',False)]),('parameters',[P('id','path','string',True)]*2),('parameters',[P('id','header','string',True)]),('request_fields',[F('q','string',True)]),('response_status',404),('response_status',200.5),('response_fields',[F('x','object',True)]),('response_fields',[F('x','string',True)]*2),('response_fields',[F('prototype','string',True)])]:
 p=copy.deepcopy(b);p['endpoints'][0][k]=v;neg.append(p)
neg.extend([api([]),api([ep('GET','/a/{id}','getA',[P('id','path','string',True)]),ep('GET','/a/{name}','getB',[P('name','path','string',True)])]),api([ep('GET','/a','dup'),ep('POST','/b','dup')]),api([ep('GET','/a','one'),ep('GET','/a','two')]),api([ep('HEAD','/a','head',response=[F('x','string',True)])]),api([ep('DELETE','/a','del',code=204,response=[F('x','string',True)])]),api([ep('GET','/a'+str(i),'get'+str(i)) for i in range(33)])])
for a in neg:assert e.run(route,a,'execute')['status']=='REFUSED'
intents={'workflow_intents':[{'id':'api','intent':'route:dev.openapi_skeleton','arguments':spec},{'id':'schema','intent':'route:data.json_pointer','arguments':{'value':{'$ref':'api','path':'/document'},'pointer':'/paths/~1items~1{id}/patch/requestBody/content/application~1json/schema'}}]}
plan=recommendation(e,'Build inventory API contract',intents);assert plan['status']=='INTENT_WORKFLOW_PLANNED',plan
work=run_workflow(e,plan['steps'],'execute');assert work['status']=='WORKFLOW_EXECUTED',work
want={'value':{'type':'object','properties':{'quantity':{'type':'integer'}},'required':['quantity'],'additionalProperties':False}}
assert work['steps'][-1]['receipt']['result']==want
result={'matrix':matrix,'negative':neg,'schema_assertions':checks,'workflow_intents':intents,'workflow_steps':plan['steps'],'workflow_expected':want,'workflow_receipt':work}
pathlib.Path('p09w9-reference.json').write_text(json.dumps(result,indent=2)+'\n')
pathlib.Path('inventory-api.openapi.json').write_text(json.dumps(matrix[-2][1]['document'],indent=2)+'\n')
print(json.dumps({'positive':len(matrix),'negative':len(neg),'schema_assertions':checks,'actual_workflow':'WORKFLOW_EXECUTED','operation_count':4,'path_count':2}))
