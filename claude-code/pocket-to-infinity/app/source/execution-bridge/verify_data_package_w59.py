import pathlib,json,copy
from pocket_executor import Executor,ProviderError
from universe_rest import execute,validate,cran_description
e=Executor();assert len(e.routes)==939
r='usgswater.time_series_metadata';a={'site':'USGS-01376520','parameter':'00095'}
raw=json.loads(pathlib.Path('../../data-w58/series.json').read_text())
d={'features':[{k:x[k] for k in ['id','properties']} for x in raw['features']]}
for x in d['features']:x['properties']={k:x['properties'][k] for k in ['monitoring_location_id','parameter_code','parameter_name','statistic_id','unit_of_measure','begin','end','computation_period_identifier'] if k in x['properties']}
pathlib.Path('USGS_SERIES_W58_FIXTURE.json').write_text(json.dumps(d,indent=2))
expected=execute(r,validate(r,a),fetch=lambda *_:d)
assert expected['returned_count']==2 and all(x['properties.unit_of_measure']=='uS/cm' for x in expected['records'])
for mut in [lambda b:b['features'].append(b['features'][0]),lambda b:b['features'][0]['properties'].update(parameter_code='00060'),lambda b:b['features'][0].update(id=b['features'][1]['id']),lambda b:b['features'][0]['properties'].update(unit_of_measure=1)]:
 b=copy.deepcopy(d);mut(b)
 try:execute(r,a,fetch=lambda *_:b);raise AssertionError('wrong data accepted')
 except ProviderError:pass
q=e.run(r,a,'execute');assert q['status']=='EXECUTED',q;assert q['result']==expected
out=[{'route':r,'arguments':a,'result':q['result']}]
for b in [{**a,'site':'bad'},{**a,'parameter':'05'},{**a,'limit':3}]:
 x=e.run(r,b,'execute');assert x['status']=='REFUSED' and not x['attempted']
r='cran.package_description';a={'name':'MASS'}
raw=pathlib.Path('../../package-w59/MASS.txt').read_text();v=cran_description('MASS',raw)
fixture='\n'.join([f'Package: {v["package"]}',f'Version: {v["version"]}',f'License: {v["license"]}']+[f'{k}: {v[f]}' for f,k in [('depends','Depends'),('imports','Imports'),('linking_to','LinkingTo'),('needs_compilation','NeedsCompilation')] if f in v])
pathlib.Path('CRAN_W59_FIXTURE.txt').write_text(fixture)
assert cran_description('MASS',fixture)==v
for b in [fixture.replace('Package: MASS','Package: Other'),fixture.replace('Version: '+v['version'],'Version: invalid'),fixture+'\nPackage: MASS','  '+fixture]:
 try:cran_description('MASS',b);raise AssertionError('wrong DCF accepted')
 except ValueError:pass
q=e.run(r,a,'execute');assert q['status']=='EXECUTED',q;assert q['result']['records']==v
out.append({'route':r,'arguments':a,'result':q['result']})
for b in [{},{'name':'../MASS'},{'name':'MASS','extra':1}]:
 x=e.run(r,b,'execute');assert x['status']=='REFUSED' and not x['attempted']
pathlib.Path('DATA_PACKAGE_W59_PY.json').write_text(json.dumps(out,indent=2));print('2 actual routes, 14 Python source/input refusals')
