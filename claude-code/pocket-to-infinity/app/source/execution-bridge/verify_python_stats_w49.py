import pathlib,json,re,hashlib
from pocket_executor import Executor
from universe_rest import python_statistics_inventory
raw=pathlib.Path('../statistics.html').read_bytes() if pathlib.Path('../statistics.html').exists() else pathlib.Path('PY_STATS_W49_FIXTURE.html').read_bytes()
text=raw.decode('utf8');expected=python_statistics_inventory(text)
# Store identity and identifiers only, not whole doc content.
title=re.search(r'<title>.*?</title>',text,re.S).group(0)
tags='\n'.join(f'<dt class="sig sig-object py" id="{n}">' for n in expected['symbol_names'])
pathlib.Path('PY_STATS_W49_FIXTURE.html').write_text(title+'\n'+tags)
assert python_statistics_inventory(title+'\n'+tags)==expected
for a in [text.replace('Python 3.13.','Python 3.12.'),title+'\n'+tags.replace('statistics.mean','statistics.other'),title+'\n'+tags+'\n'+tags]:
 try:python_statistics_inventory(a);raise AssertionError('mismatched source accepted')
 except ValueError:pass
e=Executor();assert len(e.routes)==894
r=e.run('python.statistics_api_inventory',{},'execute');assert r['status']=='EXECUTED',r;assert r['result']['records']==expected
bad=e.run('python.statistics_api_inventory',{'module':'os'},'execute');assert bad['status']=='REFUSED' and not bad['attempted']
pathlib.Path('PY_STATS_W49_PY.json').write_text(json.dumps({'arguments':{},'result':r['result'],'source_sha256':hashlib.sha256(raw).hexdigest()},indent=2));print('Actual official Python statistics identifier index, version',expected['observed_documentation_version'],len(expected['symbol_names']),'symbols; four refusals')
