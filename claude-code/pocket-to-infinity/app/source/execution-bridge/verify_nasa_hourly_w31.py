import copy,json,pathlib,sys
from universe_rest import execute,validate
from pocket_executor import Executor,Refused,ProviderError
route='nasa_power.hourly_temperature_point';a={'lat':'38.9','lon':'-77','date':'20200101'}
raw=json.loads(pathlib.Path('NASA_HOURLY_RAW.json').read_text())
r=execute(route,validate(route,a),fetch=lambda *_:raw)
assert len(r['records']['hourly_values'])==24 and r['records']['hourly_values']['2020010112']==-.63
negative=[]
for keys,v in [(('header','time_standard'),'LST'),(('header','start'),'20200102'),(('header','sources'),['GEOS']), (('parameters','T2M','units'),'K'),(('geometry','coordinates'),[-78,38.9]),(('properties','parameter','T2M','2020010100'),True)]:
 b=copy.deepcopy(raw);q=b
 for k in keys[:-1]:q=q[k]
 q[keys[-1]]=v;negative.append(b)
b=copy.deepcopy(raw);b['properties']['parameter']['T2M'].pop('2020010100');negative.append(b)
b=copy.deepcopy(raw);b['properties']['parameter']['T2M']['2020010124']=3;negative.append(b)
for b in negative:
 try:execute(route,validate(route,a),fetch=lambda *_:b);raise AssertionError('bad source accepted')
 except ProviderError:pass
invalid=[{**a,'date':'20200230'},{**a,'date':'20261228'},{**a,'date':'20000101'},{**a,'lat':'91'},{**a,'lon':'181'},{**a,'parameter':'WS10M'}]
for b in invalid:
 try:validate(route,b);raise AssertionError('invalid input accepted')
 except Refused:pass
b=copy.deepcopy(raw);b['properties']['parameter']['T2M']['2020010100']=raw['header']['fill_value'];missing=execute(route,validate(route,a),fetch=lambda *_:b)
assert missing['records']['missing_hours']==['2020010100']
pathlib.Path('NASA_HOURLY_W31_FIXTURES.json').write_text(json.dumps({'raw':raw,'case':{'route':route,'args':a,'result':r},'negative':negative,'invalid':invalid,'missing':b,'missing_result':missing},indent=2))
# Actual route only with explicit live flag; separate from offline replay.
if "--live" in sys.argv:
 e=Executor();p=e.run(route,a,'execute');assert p['status']=='EXECUTED',p;assert p['result']==r,(p,r)
 pathlib.Path('NASA_HOURLY_W31_PY.json').write_text(json.dumps(p,indent=2));print('actual Python Pocket route matched')
print('2 projected positives, 8 source refusals, 6 invalid inputs')
