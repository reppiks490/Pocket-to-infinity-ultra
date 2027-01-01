import json,pathlib,time
from pocket_executor import Executor,ProviderError
from universe_rest import worldbank_metadata
e=Executor();assert len(e.routes)==858
receipts=[]
for kind,name in [('formula','jq'),('cask','blender')]:
 route=f'homebrew.{kind}_metadata';a={'name':name};r=e.run(route,a,'execute');assert r['status']=='EXECUTED',r
 vals=r['result']['records'];assert vals['name' if kind=='formula' else 'token']==name
 for b in [{'name':'../jq'},{'name':'jq?extra=1'},{'name':name,'extra':1}]:
  t=e.run(route,b,'execute');assert t['status']=='REFUSED' and not t['attempted'],t
 for change in [{'tap':'different/core'},{'desc':''},{'disabled':1},{'versions.stable':None,'version':None}]:
  try:worldbank_metadata(route,a,{**vals,**change});raise AssertionError('bad source accepted')
  except ProviderError:pass
 receipts.append({'route':route,'arguments':a,'result':r['result']})
 time.sleep(3.1)
pathlib.Path('HOMEBREW_W42_PY.json').write_text(json.dumps({'receipts':receipts,'source':'https://formulae.brew.sh/docs/api/','source_scope':'current metadata, no signature or installation claim','checks':14},indent=2));print('Two real Homebrew calls, 14 negative controls')
