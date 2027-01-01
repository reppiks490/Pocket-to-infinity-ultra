import json,pathlib,copy
from universe_rest import execute,validate
from pocket_executor import Refused,ProviderError
cases=json.loads(pathlib.Path('USGS_W18_PY.json').read_text());assert len(cases)==2
fixtures=[];input_refusals=0
for c in cases:
 route,a,expected=c['route'],c['args'],c['result'];r=expected['records']
 wrong=[{**a,'start':'2024-02-30'},{**a,'end':'2024-01-10'},{**a,'start':a['end']},{**a,'min_magnitude':3},{**a,'url':'https://example.com'},{**a,'end':'2099-01-01'}]
 if route.endswith('search'):
  wrong.append({**a,'limit':11});raw={'type':'FeatureCollection','features':[{'type':'Feature','id':v['id'],'properties':{'type':'earthquake','time':v['time_utc_ms'],'mag':v['magnitude']},'geometry':{'type':'Point','coordinates':[0,0,v['depth_km']]}} for v in r['items']]}
  bad=copy.deepcopy(raw);bad['features'][0]['properties']['mag']=3
  dup=copy.deepcopy(raw);dup['features'].append(dup['features'][0]);rev=copy.deepcopy(raw);rev['features'].reverse();missing=copy.deepcopy(raw);missing['features'][0]['properties']['time']=0;neg=[bad,dup,rev,missing]
 else:
  raw={'count':r['count'],'maxAllowed':r['max_allowed']};neg=[{'count':-1,'maxAllowed':20000},{'count':True,'maxAllowed':20000},{'count':2,'maxAllowed':0}]
 for v in wrong:
  try:validate(route,v);raise AssertionError('accepted invalid input')
  except Refused:input_refusals+=1
 assert execute(route,validate(route,a),fetch=lambda *_:raw)==expected
 for v in neg:
  try:execute(route,validate(route,a),fetch=lambda *_:v);raise AssertionError('accepted invalid response')
  except ProviderError:pass
 fixtures.append({**c,'positive':raw,'negative':neg,'invalid':wrong})
assert cases[0]['result']['records']['returned']==cases[1]['result']['records']['count']
pathlib.Path('USGS_W18_FIXTURES.json').write_text(json.dumps(fixtures,indent=2));print('2 derived fixture matches, 7 invalid responses refused;',input_refusals,'invalid input refusals; independent historical count matches search')
