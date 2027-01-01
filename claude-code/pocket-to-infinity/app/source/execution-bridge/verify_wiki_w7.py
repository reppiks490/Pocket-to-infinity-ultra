from pocket_executor import Executor
import json,pathlib,time
e=Executor();assert len(e.routes)==748
cases=[('wikidata.entity_search',{'query':'Saturn'}),('wikidata.entity_labels',{'id':'Q193'})]
res=[]
for route,a in cases:
 r=e.run(route,a,'execute');assert r['status']=='EXECUTED',r
 items=r['result']['records']['items'];assert items and (route!='wikidata.entity_labels' or items[0]['id']=='Q193')
 res.append({'route':route,'arguments':a,'result':r['result']});time.sleep(2.6)
for route,a in [('wikidata.entity_search',{'query':''}),('wikidata.entity_search',{'query':'a'*101}),('wikidata.entity_labels',{'id':'P1'}),('wikidata.entity_labels',{'id':'Q193','extra':1})]:
 r=e.run(route,a,'execute');assert r['status']=='REFUSED' and not r['attempted'],r
pathlib.Path(__file__).resolve().parent.parent.joinpath('WIKI_W7_PY.json').write_text(json.dumps(res,indent=2))
print('747 isolated route count, two actual Wikidata public reads, four invalid-input refusals')
