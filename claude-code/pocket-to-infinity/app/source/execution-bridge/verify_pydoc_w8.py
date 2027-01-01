import json,pathlib
from pocket_executor import Executor
from python_docindex import project
e=Executor();assert len(e.routes)==751
a={'module':'csv'};r=e.run('python.doc_module_link',a,'execute');assert r['status']=='EXECUTED',r
rec=r['result']['records'];assert rec['found'] and rec['documentation_url']=='https://docs.python.org/3.12/library/csv.html#module-csv'
for b in [{'module':'../csv'},{'module':'https://example.org/'},{'module':'a'*81},{'module':'csv','extra':1}]:
 x=e.run('python.doc_module_link',b,'execute');assert x['status']=='REFUSED' and not x['attempted'],x
fixture=pathlib.Path(__file__).resolve().parents[2]/'prior-index.html'
if fixture.exists():
 assert project({'module':'pathlib'},fixture.read_text())['found']
 assert not project({'module':'example_unavailable_module_xyz'},fixture.read_text())['found']
pathlib.Path(__file__).resolve().parent.parent.joinpath('PYDOC_W8_PY.json').write_text(json.dumps({'arguments':a,'result':r['result']},indent=2))
print('751 combined registered; official Python index module link and four refusals')
