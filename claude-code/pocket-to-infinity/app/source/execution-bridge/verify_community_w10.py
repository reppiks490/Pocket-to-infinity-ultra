import json,pathlib
from pocket_executor import Executor,ProviderError
from register_repo_w4 import execute
e=Executor();assert len(e.routes)==759
a={'repo':'pallets/flask'};route='github.community_documents'
r=e.run(route,a,'execute');assert r['status']=='EXECUTED',r
assert r['result']['documents']['readme']=='repository' and r['result']['documents']['code_of_conduct_file']=='owner_default'
for b in [{'repo':'pallets'},{'repo':'pallets/flask','extra':1},{'repo':'pallets/../flask'}]:
 x=e.run(route,b,'execute');assert x['status']=='REFUSED' and not x['attempted']
for bad in [{'files':{}},{'files':{'readme':{'html_url':'https://github.com/other/repo/blob/main/README.md'}}}]:
 try:execute(route,a,lambda _:bad)
 except ProviderError:pass
 else:raise AssertionError('bad identity')
pathlib.Path('COMMUNITY_W10_PY.json').write_text(json.dumps({'arguments':a,'result':r['result']},indent=2))
print('759 integrated, exact public contributor documentation, 3 invalid inputs and 2 malformed responses refused')
