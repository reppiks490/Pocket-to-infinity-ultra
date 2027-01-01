import json,pathlib
from pocket_executor import Executor,ProviderError
from universe_rest import nws_metadata
e=Executor();assert len(e.routes)==762
a={'office':'TOP'};r=e.run('nws.office_metadata',a,'execute');assert r['status']=='EXECUTED',r
assert r['result']['records']=={'id':'TOP','name':'Topeka, KS'}
for b in [{'office':'TO'},{'office':'top'},{'office':'TOPEKA'},{**a,'extra':1}]:
 x=e.run('nws.office_metadata',b,'execute');assert x['status']=='REFUSED' and not x['attempted']
for value,raw in [({'id':'OTHER','name':'Topeka, KS'},{'@id':'https://api.weather.gov/offices/TOP'}),({'id':'TOP','name':''},{'@id':'https://api.weather.gov/offices/TOP'}),({'id':'TOP','name':'Topeka, KS'},{'@id':'https://api.weather.gov/offices/OTHER'})]:
 try:nws_metadata('nws.office_metadata',a,value,raw)
 except ProviderError:pass
 else:raise AssertionError('wrong office metadata')
pathlib.Path('NWS_OFFICE_W11_PY.json').write_text(json.dumps({'arguments':a,'result':r['result']},indent=2))
print('762 integrated; actual NWS public office identity and name; four input refusals, three malformed-record controls')
