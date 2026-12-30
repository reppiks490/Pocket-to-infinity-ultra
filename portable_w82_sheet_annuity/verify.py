import json,math,sys,pathlib,tempfile,subprocess
from annuity import calculate
p=pathlib.Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as d:
 out=pathlib.Path(d)/'independent.json';subprocess.run([sys.executable,str(p/'generate-parity.py'),str(out)],check=True)
 cases=json.loads((p/'fixtures.json').read_text())+json.loads(out.read_text())
 count=reject=0
 for c in cases:
  try: v=calculate(c['route'],c['arguments']);st='EXECUTED'
  except (ValueError,ArithmeticError):st='REFUSED';v=None
  assert st==c['status'],(c,st,v)
  if st=='EXECUTED':
   assert v['formula']==c['result']['formula'] and math.isclose(v['value'],c['result']['value'],rel_tol=1e-9,abs_tol=1e-12),(c,v)
   count+=1
  else:reject+=1
  if c in cases[:103]:
   x=json.loads(subprocess.run([sys.executable,str(p/'cli.py')],input=json.dumps(dict(route=c['route'],arguments=c['arguments'])),text=True,capture_output=True,check=True).stdout)
   assert x['status']==st
   if v is not None:assert x['result']==v
 subprocess.run(['node',str(p/'verify.mjs'),str(out)],check=True)
 print(json.dumps({'python_numeric':count,'python_refusals':reject,'cli_original':103}))
