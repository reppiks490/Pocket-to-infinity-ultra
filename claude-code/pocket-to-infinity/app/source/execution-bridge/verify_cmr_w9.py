import json,pathlib
from pocket_executor import Executor,ProviderError
from universe_rest import worldbank_metadata
e=Executor();assert len(e.routes)==756
a={'id':'C1379767668-LAADS'}
r=e.run('nasa_cmr.collection_metadata',a,'execute');assert r['status']=='EXECUTED',r
rows=r['result']['records'];assert len(rows)==1 and rows[0]['id']==a['id'] and rows[0]['short_name']=='MOD03'
assert set(rows[0])<=set(('id','short_name','version_id','title','data_center','time_start','time_end'))
for b in [{'id':'MOD03'},{'id':'C-ABC'},{'id':a['id'],'extra':1}]:
 v=e.run('nasa_cmr.collection_metadata',b,'execute');assert v['status']=='REFUSED' and not v['attempted']
for bad in [[],rows*2,[{**rows[0],'id':'different'}],[{**rows[0],'time_start':'unknown'}]]:
 try:worldbank_metadata('nasa_cmr.collection_metadata',a,bad)
 except ProviderError:pass
 else:raise AssertionError('bad metadata')
pathlib.Path('CMR_W9_PY.json').write_text(json.dumps({'arguments':a,'result':r['result']},indent=2))
print('756 isolated routes; exact public CMR collection; 3 invalid input and 4 malformed response refusals')
