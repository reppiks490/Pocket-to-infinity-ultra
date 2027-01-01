import json,pathlib,copy
from universe_rest import execute,validate
from pocket_executor import ProviderError
cases=json.loads(pathlib.Path('STAC_W16_PY.json').read_text());rows=[]
for c in cases:
 route,a,result=c['route'],c['args'],c['result'];record=result['records']
 if route.endswith('metadata'):
  raw={k:record[k] for k in ('id','title','license','stac_version')};bad={**raw,'id':'other'};neg=[bad]
 else:
  raw={'features':[{'id':i['id'],'collection':i['collection'],'properties':{'datetime':i['acquired_utc'],'eo:cloud_cover':i['cloud_cover_percent']},'assets':{'image':{'href':'https://example.com/not-fetched'}}} for i in record['items']]}
  bad=copy.deepcopy(raw);bad['features'][0]['collection']='other'
  bad2=copy.deepcopy(raw);bad2['features'][0]['properties']['datetime']='2025-01-04T29:99:99Z'
  neg=[bad,bad2]
 assert execute(route,validate(route,a),fetch=lambda *_:raw)==result
 for n in neg:
  try:execute(route,validate(route,a),fetch=lambda *_:n);raise AssertionError('expected provider refusal')
  except ProviderError:pass
 rows.append({'route':route,'args':a,'expected':result,'positive':raw,'negative':neg})
pathlib.Path('STAC_W16_FIXTURES.json').write_text(json.dumps(rows,indent=2));print('2 exact projected fixture matches, 3 malformed source cases refused')
