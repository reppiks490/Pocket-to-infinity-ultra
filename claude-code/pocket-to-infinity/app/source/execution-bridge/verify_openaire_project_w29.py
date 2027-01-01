import json,pathlib,copy
from universe_rest import execute,validate
from pocket_executor import Refused,ProviderError
c=json.loads(pathlib.Path('OPENAIRE_PROJECT_W29_PY.json').read_text());route,a=c['route'],c['args'];r=c['result']['records'];raw={'id':r['id'],'code':r['code'],'acronym':r['acronym'],'title':r['title'],'startDate':r['start_date'],'endDate':r['end_date']};neg=[]
for k,v in [('id','other::00000000000000000000000000000000'),('title',''),('startDate','2021-02-30'),('endDate','2020-01-01'),('code',True),('acronym',[])]:neg.append({**raw,k:v})
invalid=[{'id':'https://example.com'},{'id':'../x'},{'id':'corda__h2020::xyz'},{**a,'page':2}]
for v in invalid:
 try:validate(route,v);raise AssertionError('invalid request')
 except Refused:pass
assert execute(route,validate(route,a),fetch=lambda *_:raw)==c['result']
nullable={**raw,'code':None,'acronym':None,'startDate':None,'endDate':None};nullable_result=execute(route,validate(route,a),fetch=lambda *_:nullable);assert all(nullable_result['records'][k] is None for k in ('code','acronym','start_date','end_date'))
for b in neg:
 try:execute(route,validate(route,a),fetch=lambda *_:b);raise AssertionError('invalid provider')
 except ProviderError:pass
pathlib.Path('OPENAIRE_PROJECT_W29_FIXTURES.json').write_text(json.dumps({'case':c,'raw':raw,'negative':neg,'invalid':invalid,'empty':nullable,'empty_result':nullable_result},indent=2));print('2 projection fixtures, 6 malformed source refusals, 4 invalid inputs')
