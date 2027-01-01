import json,pathlib,copy
from pocket_executor import Executor,ProviderError
from universe_rest import execute,validate
route='nasa_cmr.granule_metadata';a={'id':'G1679603754-LAADS'}
e=Executor();p=e.run(route,a,'execute');assert p['status']=='EXECUTED',p
row=p['result']['records'][0];assert row['id']==a['id'] and row['collection_concept_id']=='C1379767668-LAADS'
raw={'feed':{'entry':[row]}}
for change in [{'id':'G1-LAADS'},{'collection_concept_id':'bad'},{'time_end':'1900-01-01T00:00:00Z'},{'title':''}]:
 bad=copy.deepcopy(raw);bad['feed']['entry'][0].update(change)
 try:execute(route,a,fetch=lambda *_:bad);raise AssertionError('mismatch accepted')
 except ProviderError:pass
for b in [{'id':'C1379767668-LAADS'},{'id':'G*'},{'id':a['id'],'limit':1}]:
 r=e.run(route,b,'execute');assert r['status']=='REFUSED' and not r['attempted'],r
pathlib.Path('CMR_GRANULE_W40_PY.json').write_text(json.dumps({'arguments':a,'result':p['result'],'source':'https://cmr.earthdata.nasa.gov/search/site/docs/search/api.html','fixture':raw},indent=2))
print('actual NASA granule response and seven refusals')
