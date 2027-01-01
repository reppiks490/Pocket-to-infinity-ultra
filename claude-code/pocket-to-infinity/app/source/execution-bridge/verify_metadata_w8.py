import json,pathlib
from pocket_executor import Executor,ProviderError
from register_repo_w4 import execute
from universe_rest import crates_project
e=Executor();assert len(e.routes)==751
cases=[('github.license_metadata',{'repo':'pallets/flask'}),('crates.version_metadata',{'name':'itoa','version':'1.0.15'})]
res=[]
for route,a in cases:
 r=e.run(route,a,'execute');assert r['status']=='EXECUTED',r
 res.append({'route':route,'arguments':a,'result':r['result']})
good={'url':'https://api.github.com/repos/pallets/flask/license','license':{'key':'bsd-3-clause','name':'BSD 3-Clause','spdx_id':'BSD-3-Clause'},'path':'LICENSE.txt','sha':'a'*40}
assert execute(cases[0][0],cases[0][1],lambda _:good)['file']=='LICENSE.txt'
raw={'name':'itoa','vers':'1.0.15','cksum':'a'*64,'yanked':False,'deps':[],'rust_version':'1.36','v':2}
assert crates_project(cases[1][0],cases[1][1],json.dumps(raw).encode())['rust_version']=='1.36'
for bad in [{**good,'path':None},{**good,'license':{**good['license'],'name':[]}}]:
 try:execute(cases[0][0],cases[0][1],lambda _:bad)
 except ProviderError:pass
 else:raise AssertionError('accepted malformed metadata')
for bad in [{**raw,'rust_version':[]},{**raw,'v':3},{**raw,'v':True}]:
 try:crates_project(cases[1][0],cases[1][1],json.dumps(bad).encode())
 except ProviderError:pass
 else:raise AssertionError('accepted malformed metadata')
pathlib.Path('METADATA_W8_PY.json').write_text(json.dumps(res,indent=2));print('Two actual public metadata reads, five malformed response controls')
