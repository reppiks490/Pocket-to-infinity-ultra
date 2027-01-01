import json,pathlib,copy,time
from pocket_executor import Executor,ProviderError
from universe_rest import execute
e=Executor();assert len(e.routes)==893
route="nodejs.standard_module_inventory";out=[]
for mod in ["assert","string_decoder"]:
 a={'version':'v24.24.0','module':mod};source=json.loads(pathlib.Path('NODE_DOC_W48_'+mod+'_FIXTURE.json').read_text())
 fixture=execute(route,a,fetch=lambda *_:source)
 z=e.run(route,a,'execute');assert z['status']=='EXECUTED',z;assert z['result']==fixture
 if mod=='assert':assert 'strictEqual' in fixture['records']['method_names'] and fixture['records']['method_occurrences']==20 and len(fixture['records']['method_names'])==19
 else:assert fixture['records']['classes']==[{'name':'StringDecoder','method_names':['end','write'],'method_occurrences':2}]
 for b in [{**a,'module':'child_process'},{**a,'module':'../assert'},{**a,'version':'latest'}]:
  q=e.run(route,b,'execute');assert q['status']=='REFUSED' and not q['attempted']
 time.sleep(15.1)
 for changes in [{'source':'doc/api/fs.md'},{'type':'class'},{'modules':[]}]:
  b=copy.deepcopy(source);b.update(changes)
  try:execute(route,a,fetch=lambda *_:b);raise AssertionError('bad source accepted')
  except ProviderError:pass
 out.append({'arguments':a,'result':z['result']})
pathlib.Path('NODE_DOC_W48_PY.json').write_text(json.dumps({'receipts':out,'source':'https://nodejs.org/download/release/v24.24.0/docs/api/documentation.html'},indent=2));print('Two exact actual Node public docs reads; twelve input/source negatives, preserve overload count')
