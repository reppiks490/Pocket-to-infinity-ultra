import json,pathlib,copy
from pocket_executor import Executor,ProviderError
from universe_rest import worldbank_metadata,execute
e=Executor();assert len(e.routes)==892
n='openlibrary.author_works';a={'id':'OL23919A','limit':2}
fixture=json.loads(pathlib.Path('OPENLIB_AUTHOR_WORKS_W47_FIXTURE.json').read_text())
project=worldbank_metadata(n,a,fixture['entries'])
assert len(project)==2
for changes in [{'key':'/books/OL1M'},{'authors':[{'author':{'key':'/authors/OL1A'}}]},{'title':''}]:
 b=copy.deepcopy(fixture['entries']);b[0].update(changes)
 try:worldbank_metadata(n,a,b);raise AssertionError('mismatch accepted')
 except ProviderError:pass
for b in [fixture['entries']*2,[fixture['entries'][0]]*2]:
 try:execute(n,a,fetch=lambda *_: {'entries':b});raise AssertionError('invalid page accepted')
 except ProviderError:pass
r=e.run(n,a,'execute');assert r['status']=='EXECUTED',r;assert r['result']['records']==project
for b in [{**a,'id':'OL1W'},{**a,'limit':4},{**a,'offset':1}]:
 z=e.run(n,b,'execute');assert z['status']=='REFUSED' and not z['attempted']
pathlib.Path('OPENLIB_AUTHOR_WORKS_W47_PY.json').write_text(json.dumps({'arguments':a,'result':r['result'],'source':'https://openlibrary.org/dev/docs/api/authors'},indent=2));print('Actual public author work page; eight refusals; linked catalog not verified authorship')
