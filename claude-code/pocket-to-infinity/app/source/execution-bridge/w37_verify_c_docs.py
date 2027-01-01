import pathlib,json,copy
from pocket_executor import Executor
from jsonschema import Draft202012Validator
def forbidden(*a,**kw):raise AssertionError('network not allowed')
e=Executor(http=forbidden);assert len(e.routes)==819
M='docs.measurements';C='docs.coverage';V='docs.verify_quotes'
for k in (M,C,V):Draft202012Validator.check_schema(e.routes[k].input_schema)
cases=[]
def ck(route,a,expected=None,status='EXECUTED'):
 r=e.run(route,a,'execute');assert r['status']==status,(route,r)
 if status=='REFUSED':assert not r['attempted']
 else:
  for k,v in (expected or {}).items():assert r['result'][k]==v,(k,r)
  assert r['result']['scope']=='SUPPLIED_TEXT_ONLY'
 cases.append({'route':route,'arguments':copy.deepcopy(a),'status':status,'result':r.get('result')})
def docs(*texts):return [{'name':f'Source {i+1}','text':s} for i,s in enumerate(texts)]
for texts,status in [(('Distance: 1.25 km','Distance: 1250 m'),'AGREEMENT'),(('Distance: 1.25 km','Distance: 1300 m'),'CONFLICT'),(('Distance: -0.000 mm','Distance: 0 m'),'AGREEMENT'),(('Distance: 2 m','Distance: 2 kg'),'INCOMPARABLE'),(('Distance: 5 foo','Distance: 5 m'),'INCOMPARABLE'),(('Distance: 5 m','No measurement'),'INSUFFICIENT'),(('Distance: 0.000000001 km','Distance: 0.000001 m'),'AGREEMENT'),(('Distance: 2 m','Distance: 2 m\nDistance: 3 m'),'CONFLICT')]:ck(M,{'documents':docs(*texts),'field':'Distance'},{'status':status})
for texts,q,uncovered in [(('Blue roof','Blue roof repair planned'),['blue roof'],[]),(('Blue roof','repair planned'),['blue repair'],['blue repair']),(('埼玉 東京','東京のみ'),['埼玉 東京'],[]),(('Cafe\u0301 open','Other'),['Café'],[]),(('A\nB','A B'),['A B'],[]),(('Launch in June','Budget pending'),['owner launch','budget'],['owner launch'])]:ck(C,{'documents':docs(*texts),'questions':q},{'uncovered':uncovered})
def q(source,line,quote):return {'source':source,'line':line,'quote':quote}
for texts,quotes,valid,states in [(('Before\r\nExact line','Other'),[q('Source 1',2,'Exact line')],True,['MATCH']),(('Exact line\nOther','Other'),[q('Source 1',2,'Exact line')],False,['WRONG_LINE']),(('Alpha','Beta'),[q('Unknown',1,'Alpha')],False,['UNKNOWN_SOURCE']),(('Alpha','Beta'),[q('Source 1',1,'alpha')],False,['QUOTE_ABSENT']),(('😀 exact','Other'),[q('Source 1',1,'😀 exact')],True,['MATCH']),(('Alpha','Beta'),[],False,[])]:
 a={'documents':docs(*texts),'quotes':quotes};ck(V,a,{'valid':valid});assert [x['status'] for x in cases[-1]['result']['checks']]==states
a={'documents':docs('Distance: 1 m','Distance: 1 m'),'field':'Distance'}
for k,b in [(M,{**a,'field':':Distance'}),(M,{**a,'documents':[] }),(M,{**a,'documents':[{'name':'X','text':'m'},{'name':'x','text':'m'}]}),(M,{**a,'source_url':'https://example.com'}),(C,{'documents':docs('alpha'),'questions':[]}),(C,{'documents':docs('alpha'),'questions':['???']}),(V,{'documents':docs('alpha'),'quotes':[q('Source 1',0,'alpha')]}),(V,{'documents':docs('alpha'),'quotes':[q('Source 1',1,'alpha\nother')]}),(V,{'documents':[{'name':'x','text':'\x00'}],'quotes':[]})]:ck(k,b,status='REFUSED')
assert all(k not in e.routes for k in ['docs.search','docs.digest','docs.concordance','docs.duplicates'])
pathlib.Path('W37_C_DOCS_PY.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2));print(len(cases),'actual Python cases; 20 executed, 9 refused; four overlaps not exposed')
