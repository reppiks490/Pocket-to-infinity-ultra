"""Verify the actual registered Python adapter, original and independent fixtures."""
import json,math,sys
from pathlib import Path
from cli import checked
from pocket_executor import Refused
def close(a,b):
 if type(a) is list and type(b) is list:
  assert len(a)==len(b)
  for x,y in zip(a,b):close(x,y)
 elif type(a) is dict and type(b) is dict:
  assert a.keys()==b.keys()
  for k in a:close(a[k],b[k])
 elif type(a) in (float,int) and type(b) in (float,int):
  assert math.isclose(a,b,rel_tol=1e-9,abs_tol=1e-12),(a,b)
 else:assert a==b,(a,b)
original=json.loads((Path(__file__).parent/'sequence_fixtures.json').read_text())
independent=json.loads(Path(sys.argv[1]).read_text())
ok=bad=0
for c in original+independent:
 try: result=checked(c['route'],c['arguments'])
 except Refused:
  assert c['status']=='REFUSED',c;bad+=1
 else:
  assert c['status']=='EXECUTED',c;close(result,c['result']);ok+=1
print(dict(original=len(original),independent=len(independent),positive=ok,refusal=bad))
