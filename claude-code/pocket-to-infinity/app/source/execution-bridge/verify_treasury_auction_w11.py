import json,pathlib
from pocket_executor import Executor,ProviderError
from universe_rest import worldbank_metadata
e=Executor();assert len(e.routes)==762
a={'date':'2024-01-08','limit':5};r=e.run('treasury.auction_date_metadata',a,'execute');assert r['status']=='EXECUTED',r
rows=r['result']['records'];assert len(rows)==2 and {x['security_term'] for x in rows}=={'13-Week','26-Week'}
for b in [{**a,'date':'2024-02-30'},{**a,'date':'2099-01-01'},{**a,'limit':6},{**a,'extra':1}]:
 x=e.run('treasury.auction_date_metadata',b,'execute');assert x['status']=='REFUSED' and not x['attempted']
for bad in [[{**rows[0],'auction_date':'2024-01-09'}],[{**rows[0],'maturity_date':'2023-01-01'}],[{**rows[0],'security_type':'unknown'}]]:
 try:worldbank_metadata('treasury.auction_date_metadata',a,bad)
 except ProviderError:pass
 else:raise AssertionError('wrong auction metadata')
pathlib.Path('TREASURY_AUCTION_W11_PY.json').write_text(json.dumps({'arguments':a,'result':r['result']},indent=2))
print('762 integrated; actual historical Treasury calendar; 4 input refusals, 3 malformed response controls')
