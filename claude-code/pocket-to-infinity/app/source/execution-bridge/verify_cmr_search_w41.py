import json,copy,pathlib
from pocket_executor import Executor,ProviderError
from universe_rest import worldbank_metadata,execute,cooldown
route='nasa_cmr.granule_search';a={'collection':'C1379767668-LAADS','start':'2020-01-01','end':'2020-01-01','limit':2}
e=Executor();p=e.run(route,a,'execute');assert p['status']=='EXECUTED',p
rows=p['result']['records'];assert len(rows)==2 and len({r['id'] for r in rows})==2
for b in [{**a,'collection':'C*'},{**a,'start':'2020-02-30'},{**a,'end':'2020-01-08'},{**a,'limit':4},{**a,'bbox':'0,0,1,1'}]:
 r=e.run(route,b,'execute');assert r['status']=='REFUSED' and not r['attempted'],r
for changes in [{'collection_concept_id':'C1-LAADS'},{'time_start':'2018-01-01T00:00:00Z','time_end':'2018-01-01T00:01:00Z'},{'id':'G*'},{'time_start':'2020-02-30T00:00:00Z'}]:
 r=copy.deepcopy(rows);r[0].update(changes)
 try:worldbank_metadata(route,a,r);raise AssertionError('source mismatch accepted')
 except ProviderError:pass
try:worldbank_metadata(route,a,[rows[0],rows[0]]);raise AssertionError('duplicate accepted')
except ProviderError:pass
assert worldbank_metadata(route,a,[])==[]
# Isolated fixture only, after the live endpoint cooldown.
import time; time.sleep(2.6)
try:execute(route,a,fetch=lambda *_:{"feed":{"entry":rows+[rows[0]]}});raise AssertionError("oversized source page accepted")
except ProviderError:pass
pathlib.Path('CMR_SEARCH_W41_PY.json').write_text(json.dumps({'arguments':a,'result':p['result'],'source':'https://cmr.earthdata.nasa.gov/search/site/docs/search/api.html'},indent=2))
print('actual historical NASA two-granule metadata; 11 negatives and valid empty page')
