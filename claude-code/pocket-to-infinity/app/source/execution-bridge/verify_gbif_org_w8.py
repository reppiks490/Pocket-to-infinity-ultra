from pocket_executor import Executor,ProviderError
from universe_rest import worldbank_metadata
import json,pathlib
e=Executor();assert len(e.routes)==751
a={'key':'e2e717bf-551a-4917-bdc9-4fa0f342c530'}
r=e.run('gbif.organization_metadata',a,'execute');assert r['status']=='EXECUTED',r
p=r['result']['records'];assert p['key']==a['key'] and p['title']=='Cornell Lab of Ornithology'
assert set(p)<=set(('key','title','country','endorsementApproved','created','modified'))
for b in [{'key':'bad'},{'key':'https://example.test'},{'key':a['key'],'extra':1}]:
 v=e.run('gbif.organization_metadata',b,'execute');assert v['status']=='REFUSED' and not v['attempted'],v
for b in [{**p,'key':'other'},{**p,'country':'USA'},{**p,'endorsementApproved':1}]:
 try:worldbank_metadata('gbif.organization_metadata',a,b)
 except ProviderError:pass
 else:raise AssertionError('unexpected identity accepted')
pathlib.Path('GBIF_ORG_W8_PY.json').write_text(json.dumps({'arguments':a,'result':r['result']},indent=2))
print('751 routes, one observed GBIF institution, 3 refused inputs, 3 malformed response controls')
