import json,pathlib
from pocket_executor import Executor,ProviderError
from universe_rest import worldbank_metadata
e=Executor();assert len(e.routes)==762
a={'source_id':'2'};r=e.run('worldbank.source_concepts',a,'execute');assert r['status']=='EXECUTED',r
row=r['result']['records'][0];assert row['id']=='2' and row['name']=='World Development Indicators' and {'Country','Series','Time'}<={x['id'] for x in row['concept']}
for b in [{'source_id':'0'},{'source_id':'02'},{'source_id':'10000'},{**a,'extra':1}]:
 x=e.run('worldbank.source_concepts',b,'execute');assert x['status']=='REFUSED' and not x['attempted']
for bad in [[{**row,'id':'999'}],[{**row,'concept':[{'id':'Time','value':'Time'},{'id':'Time','value':'duplicate'}]}],[{**row,'concept':[]}]]:
 try:worldbank_metadata('worldbank.source_concepts',a,bad)
 except ProviderError:pass
 else:raise AssertionError('wrong source metadata')
pathlib.Path('WB_CONCEPTS_W11_PY.json').write_text(json.dumps({'arguments':a,'result':r['result']},indent=2))
print('762 integrated; actual World Bank source concepts; four input refusals, three malformed-record controls')
