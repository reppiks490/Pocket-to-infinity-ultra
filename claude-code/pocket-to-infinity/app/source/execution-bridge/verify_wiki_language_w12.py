import json,pathlib,time
from pocket_executor import Executor,ProviderError
from universe_rest import wikidata_project
e=Executor();assert len(e.routes)==765
route='wikidata.entity_labels';out=[]
for a in [{'id':'Q193','language':'es'},{'id':'Q193'}]:
 r=e.run(route,a,'execute');assert r['status']=='EXECUTED',r
 result=r['result']['records'];assert result['items'][0]['id']=='Q193';assert result['items'][0]['label'] in ('Saturn','Saturno')
 if 'language' in a:assert result['language']=='es' and result['items'][0]['label']=='Saturno'
 else:assert 'language' not in result and result['items'][0]['label']=='Saturn'
 out.append({'arguments':a,'result':r['result']});time.sleep(2.6)
for a in [{'id':'Q193','language':'xx'},{'id':'Q193','language':'en|es'},{'id':'Q193','language':'ES'},{'id':'Q193','extra':1}]:
 r=e.run(route,a,'execute');assert r['status']=='REFUSED' and not r['attempted']
a={'id':'Q193','language':'es'};raw={'success':1,'entities':{'Q193':{'id':'Q193','labels':{'en':{'language':'en','value':'Saturn'}}}}};assert wikidata_project(route,a,raw)['items'][0]['label'] is None
raw['entities']['Q193']['labels']['es']={'language':'en','value':'wrong'}
try:wikidata_project(route,a,raw)
except ProviderError:pass
else:raise AssertionError('wrong language')
pathlib.Path('WIKI_LANGUAGE_W12_PY.json').write_text(json.dumps(out,indent=2,ensure_ascii=False));print('Two actual Wikidata language reads, four refusals, two exact-language controls')
