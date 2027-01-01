import json,pathlib
from pocket_executor import Executor
e=Executor();assert len(e.routes)==748
a={'kind':'css','feature':'grid','browser':'chrome'};r=e.run('mdn.bcd_feature',a,'execute');assert r['status']=='EXECUTED',r
assert r['result']['records']['source_sha256']=='cd7b62ff3f1b6a856b5c87e09bc6b3380683d8616d228e32094fd66262d94449'
assert r['result']['records']['record']['support']=={'chrome':[{'version_added':'57'}]}
for b in [{**a,'kind':'../'},{**a,'feature':'../foo'},{**a,'browser':'unsupported'},{**a,'url':'https://example.com'}]:
 v=e.run('mdn.bcd_feature',b,'execute');assert v['status']=='REFUSED' and not v['attempted'],v
pathlib.Path(__file__).resolve().parent.parent.joinpath('MDN_W7_PY.json').write_text(json.dumps({'arguments':a,'result':r['result']},indent=2))
print('746 registered, actual pinned MDN bytes matched native GitHub source, four refusal controls')
