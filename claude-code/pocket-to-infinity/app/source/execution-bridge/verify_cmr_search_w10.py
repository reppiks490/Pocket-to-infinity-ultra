import json,pathlib
from pocket_executor import Executor,ProviderError
from universe_rest import worldbank_metadata
e=Executor();assert len(e.routes)==759
a={'short_name':'MOD03','limit':1}
r=e.run('nasa_cmr.collection_by_short_name',a,'execute');assert r['status']=='EXECUTED',r
rows=r['result']['records'];assert len(rows)==1 and rows[0]['short_name']=='MOD03'
for b in [{**a,'short_name':'MOD*'},{**a,'limit':4},{**a,'extra':1}]:
 x=e.run('nasa_cmr.collection_by_short_name',b,'execute');assert x['status']=='REFUSED' and not x['attempted']
for bad in [rows*2,[{**rows[0],'short_name':'wrong'}],[{**rows[0],'id':'invalid'}]]:
 try:worldbank_metadata('nasa_cmr.collection_by_short_name',a,bad)
 except ProviderError:pass
 else:raise AssertionError('bad identity')
pathlib.Path('CMR_SEARCH_W10_PY.json').write_text(json.dumps({'arguments':a,'result':r['result']},indent=2))
print('759 integrated routes; actual public collection search; 3 pre-call refusals and 3 malformed response controls')
