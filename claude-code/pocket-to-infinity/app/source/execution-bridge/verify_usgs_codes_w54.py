import json,pathlib,copy,time
from pocket_executor import Executor,ProviderError
from universe_rest import execute,validate
e=Executor();assert len(e.routes)==935
results=[]
for kind,code in [('parameter','00060'),('statistic','00003')]:
 r='usgswater.'+kind+'_code';a={'code':code};d=json.loads(pathlib.Path('USGS_'+kind.upper()+'_W54_RAW.json').read_text())
 fixed=execute(r,validate(r,a),fetch=lambda *_:d)
 assert fixed['records']['id']==code
 for mutation in [lambda b:b.update(id='99999'),lambda b:b['properties'].update(id='99999'),lambda b:b['properties'].pop(kind+'_name'),lambda b:b['properties'].update({kind+'_description':123})]:
  b=copy.deepcopy(d);mutation(b)
  try:execute(r,a,fetch=lambda *_:b);raise AssertionError('bad data accepted')
  except ProviderError:pass
 q=e.run(r,a,'execute');assert q['status']=='EXECUTED',q;assert q['result']==fixed
 for invalid in [{'code':'1234'},{'code':'../../x'},{'code':60},{'code':code,'limit':1}]:
  x=e.run(r,invalid,'execute');assert x['status']=='REFUSED' and not x['attempted']
 results.append({'route':r,'arguments':a,'result':q['result']});time.sleep(5)
pathlib.Path('USGS_CODES_W54_PY.json').write_text(json.dumps(results,indent=2));print('two actual USGS exact-code metadata results, 16 refusal controls')
