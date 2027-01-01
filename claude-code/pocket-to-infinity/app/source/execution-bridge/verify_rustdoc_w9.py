import json,pathlib
from pocket_executor import Executor
from rust_error_index import project
e=Executor();assert len(e.routes)==756
a={'code':'E0308'};r=e.run('rust.error_code_link',a,'execute');assert r['status']=='EXECUTED',r
assert r['result']['records']['documentation_url']=='https://doc.rust-lang.org/stable/error_codes/E0308.html'
for b in [{'code':'E0308.html'},{'code':'e0308'},{'code':'E12345'},{'code':'E0308','extra':1}]:
 v=e.run('rust.error_code_link',b,'execute');assert v['status']=='REFUSED' and not v['attempted']
h='<title>Rust error codes index - Error codes index</title>'+''.join(f'<a href="./E{i:04}.html">E{i:04}</a>' for i in range(100))
assert not project({'code':'E0308'},h)['found']
for invalid in [h.replace('Rust error codes index','Other'),h[:80],h.replace('E0000</a>','E9999</a>')]:
 try:project(a,invalid)
 except ValueError:pass
 else:raise AssertionError('incorrect index accepted')
pathlib.Path('RUSTDOC_W9_PY.json').write_text(json.dumps({'arguments':a,'result':r['result']},indent=2))
print('756 isolated, exact observed Rust error code index, 4 invalid inputs and 3 malformed index controls')
