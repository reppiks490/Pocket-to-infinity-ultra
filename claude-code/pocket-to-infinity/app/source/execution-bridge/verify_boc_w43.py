import json,copy,time,pathlib
from pocket_executor import Executor,ProviderError
from universe_rest import bank_canada_response
e=Executor();assert len(e.routes)==860
g='bankcanada.fx_daily_group_metadata';h='bankcanada.fx_daily_panel_historical';a={'start':'2024-01-02','end':'2024-01-03'}
receipts=[]
for route,args,name in [(g,{},'GROUP'),(h,a,'PANEL')]:
 raw=json.loads(pathlib.Path(f'BOC_{name}_W43_RAW.json').read_text())
 projection=bank_canada_response(route,args,raw)
 p=e.run(route,args,'execute');assert p['status']=='EXECUTED',p
 assert p['result']['records']==projection
 for key,val in [('terms',{'url':'https://example.com'}),('groupDetail',{'label':'wrong'})]:
  bad=copy.deepcopy(raw);bad[key]=val
  try:bank_canada_response(route,args,bad);raise AssertionError('metadata mismatch accepted')
  except ProviderError:pass
 receipts.append({'route':route,'arguments':args,'result':p['result']})
 time.sleep(6.1)
raw=json.loads(pathlib.Path('BOC_PANEL_W43_RAW.json').read_text())
assert len(receipts[1]['result']['records']['observations'])==2
for changes in [{'d':'2024-01-04'},{'FXUSDCAD':{'v':True}},{'FXUSDCAD':{'v':'0'}},{'FXUSDCAD':{'v':'-1'}}]:
 b=copy.deepcopy(raw);b['observations'][0].update(changes)
 try:bank_canada_response(h,a,b);raise AssertionError('bad date or value accepted')
 except ProviderError:pass
b=copy.deepcopy(raw);b['observations'][0]['FXUSDCAD']['v']=None;del b['observations'][0]['FXEURCAD'];z=bank_canada_response(h,a,b)['observations'][0]['rates'];assert z['FXUSDCAD']=={'state':'null','value':None} and z['FXEURCAD']=={'state':'absent','value':None}
for args in [{**a,'start':'2024-02-30'},{**a,'end':'2024-01-09'},{**a,'end':'2026-12-29'},{**a,'series':'FXUSDCAD'}]:
 z=e.run(h,args,'execute');assert z['status']=='REFUSED' and not z['attempted'],z
pathlib.Path('BOC_W43_PY.json').write_text(json.dumps({'receipts':receipts,'source':'https://www.bankofcanada.ca/valet/docs/','terms':'https://www.bankofcanada.ca/terms/'},indent=2));print('Two actual Bank of Canada public calls; 12 input/source refusals; null/absent distinguished')
