import json,pathlib
from pocket_executor import Executor,ProviderError
from universe_rest import crossref_identity
e=Executor();assert len(e.routes)==759
a={'type':'journal-article'};r=e.run('crossref.type_metadata',a,'execute');assert r['status']=='EXECUTED',r
assert r['result']['records']=={'id':'journal-article','label':'Journal Article'}
for b in [{'type':'../journal-article'},{'type':'Journal Article'},{'type':'x'*51},{**a,'extra':1}]:
 x=e.run('crossref.type_metadata',b,'execute');assert x['status']=='REFUSED' and not x['attempted']
for bad in [{'id':'other','label':'Journal Article'},{'id':'journal-article','label':[]}]:
 try:crossref_identity('crossref.type_metadata',a,bad)
 except ProviderError:pass
 else:raise AssertionError('bad type record')
pathlib.Path('CROSSREF_TYPE_W10_PY.json').write_text(json.dumps({'arguments':a,'result':r['result']},indent=2))
print('759 integrated; exact actual Crossref type label; 4 input refusals, 2 malformed response controls')
