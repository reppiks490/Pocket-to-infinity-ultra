import json,sys,subprocess,tempfile,math
from pathlib import Path
from sheet_math import compute,ARITIES,Refused
root=Path(__file__).resolve().parent
assert len(ARITIES)==9
original=json.loads((root/'fixtures.json').read_text())
def close(x,y):assert x['formula']==y['formula'] and math.isclose(x['value'],y['value'],rel_tol=1e-9,abs_tol=1e-12),(x,y)
with tempfile.TemporaryDirectory() as temp:
 p=Path(temp)/'cases.json'
 subprocess.run([sys.executable,str(root/'generate-parity.py'),str(p)],check=True)
 extra=json.loads(p.read_text());pos=neg=cli_pos=cli_neg=0
 for i,c in enumerate(original+extra):
  try:r=compute(c['route'],c['arguments']);status='EXECUTED'
  except Refused:r=None;status='REFUSED'
  assert status==c['status'],c
  if status=='EXECUTED':close(r,c['result']);pos+=1
  else:neg+=1
  if i<len(original):
   cli=subprocess.run([sys.executable,str(root/'cli.py'),c['route']],input=json.dumps(c['arguments']),text=True,capture_output=True)
   assert cli.returncode==(0 if status=='EXECUTED' else 2)
   d=json.loads(cli.stdout);assert d['status']==status
   if status=='EXECUTED':close(d['result'],r);cli_pos+=1
   else:cli_neg+=1
 print(subprocess.run(['node',str(root/'verify.mjs')],input=p.read_text(),text=True,capture_output=True,check=True).stdout.strip())
 print(json.dumps(dict(python_positive=pos,python_refused=neg,cli_positive=cli_pos,cli_refused=cli_neg)))
