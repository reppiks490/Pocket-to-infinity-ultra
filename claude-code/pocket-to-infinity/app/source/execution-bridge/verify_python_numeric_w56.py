import pathlib,json,re,hashlib,time
from pocket_executor import Executor
from universe_rest import python_numeric_inventory
e=Executor();assert len(e.routes)==936
results=[]
for m in ['math','fractions']:
 raw=pathlib.Path('../'+m+'.html').read_bytes();text=raw.decode();expected=python_numeric_inventory(m,text)
 title=re.search(r'<title>.*?</title>',text,re.S).group(0);tags='\n'.join(f'<dt class="sig sig-object py" id="{n}">' for n in expected['symbol_names'])
 fixture=title+'\n'+tags;pathlib.Path('PY_NUMERIC_'+m+'_W56_FIXTURE.html').write_text(fixture);assert python_numeric_inventory(m,fixture)==expected
 for b in [fixture.replace('Python 3.13.','Python 3.12.'),fixture.replace(m+'.', 'wrong.'),fixture+'\n'+fixture]:
  try:python_numeric_inventory(m,b);raise AssertionError('bad source accepted')
  except ValueError:pass
 r=e.run('python.numeric_api_inventory',{'module':m},'execute');assert r['status']=='EXECUTED',r;assert r['result']['records']==expected
 results.append({'arguments':{'module':m},'result':r['result'],'source_sha256':hashlib.sha256(raw).hexdigest()});time.sleep(4)
for a in [{},{'module':'os'},{'module':'../math'},{'module':'math','extra':1}]:
 r=e.run('python.numeric_api_inventory',a,'execute');assert r['status']=='REFUSED' and not r['attempted']
pathlib.Path('PY_NUMERIC_W56_PY.json').write_text(json.dumps(results,indent=2));print('2 actual Python doc inventories, 73 documented identifiers; 10 refusal controls')
