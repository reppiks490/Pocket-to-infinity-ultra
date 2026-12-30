import json,math,subprocess,sys,tempfile
from pathlib import Path
from w82_learning_entry import checked,NAMES
from pocket_executor import Refused
root=Path(__file__).resolve().parent
assert len(NAMES)==3
def close(x,y):
 if isinstance(x,bool) or isinstance(y,bool):assert type(x)==type(y) and x==y
 elif isinstance(x,(int,float)) and isinstance(y,(int,float)):assert math.isclose(x,y,rel_tol=1e-9,abs_tol=1e-12),(x,y)
 elif isinstance(x,list):assert isinstance(y,list) and len(x)==len(y);[close(a,b) for a,b in zip(x,y)]
 elif isinstance(x,dict):assert isinstance(y,dict) and x.keys()==y.keys();[close(x[k],y[k]) for k in x]
 else:assert x==y
original=json.loads((root/'w82_learning/fixtures.json').read_text())
with tempfile.TemporaryDirectory() as temp:
 p=Path(temp)/'cases.json'
 subprocess.run([sys.executable,str(root/'generate-parity.py'),str(p)],check=True)
 extra=json.loads(p.read_text())
 pos=neg=cli_pos=cli_neg=0
 for i,c in enumerate(original+extra):
  try:r=checked(c['route'],c['arguments']);status='EXECUTED'
  except Refused:r=None;status='REFUSED'
  assert status==c['status'];close(r,c['result'])
  if i<len(original):
   cli=subprocess.run([sys.executable,str(root/'cli.py'),c['route']],input=json.dumps(c['arguments']),text=True,capture_output=True)
   assert cli.returncode==(0 if status=='EXECUTED' else 2)
   d=json.loads(cli.stdout);assert d['status']==status;close(d.get('result'),r)
   if status=='EXECUTED':cli_pos+=1
   else:cli_neg+=1
  if status=='EXECUTED':pos+=1
  else:neg+=1
 print(subprocess.run(['node',str(root/'verify.mjs')],input=p.read_text(),text=True,capture_output=True,check=True).stdout.strip())
 print(json.dumps(dict(python_positive=pos,python_refused=neg,cli_positive=cli_pos,cli_refused=cli_neg)))
