import copy,json,pathlib,sys
from universe_rest import execute,validate
from pocket_executor import Executor,Refused,ProviderError
route='nodejs.path_api_inventory';a={'version':'v24.24.0'};raw=json.loads(pathlib.Path('NODE_PATH_W33_SOURCE_FIXTURE.json').read_text());r=execute(route,validate(route,a),fetch=lambda *_:raw);assert len(r['records']['method_names'])==12 and 'join' in r['records']['method_names']
bad=[]
for key,val in [('source','doc/api/url.md'),('type','other')]:
 b=copy.deepcopy(raw);b[key]=val;bad.append(b)
for k,v in [('name','url'),('stability',True),('introduced_in','wrong'),('methods',[])]:b=copy.deepcopy(raw);b['modules'][0][k]=v;bad.append(b)
b=copy.deepcopy(raw);b['modules'][0]['methods'].append(b['modules'][0]['methods'][0]);bad.append(b)
b=copy.deepcopy(raw);b['modules'][0]['methods'][0]['name']='../../other';bad.append(b)
for b in bad:
 try:execute(route,validate(route,a),fetch=lambda *_:b);raise AssertionError('bad source')
 except ProviderError:pass
invalid=[{'version':'latest'},{'version':'v23.1.0'},{'version':'v24.01.0'},{'version':'v24.1.1/nightly'},{**a,'module':'url'}]
for b in invalid:
 try:validate(route,b);raise AssertionError('bad input')
 except Refused:pass
pathlib.Path('NODE_PATH_W33_FIXTURES.json').write_text(json.dumps({'case':{'route':route,'args':a,'result':r},'raw':raw,'negative':bad,'invalid':invalid},indent=2));print('1 projection positive, 8 malformed source refusals, 5 input refusals')
if '--live' in sys.argv:
 p=Executor().run(route,a,'execute');assert p['status']=='EXECUTED' and p['result']==r,p
 pathlib.Path('NODE_PATH_W33_PY.json').write_text(json.dumps(p,indent=2));print('actual Node documentation Pocket Python route matched')
