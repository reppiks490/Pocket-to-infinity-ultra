from pathlib import Path
import json,subprocess,sys,tempfile
from retrieval_pack import compute,FIELDS
from pocket_executor import Refused
root=Path(__file__).resolve().parent
cases=json.loads((root/'retrieval-cases.json').read_text())
assert len(cases)==len(FIELDS)==15
for c in cases:
    assert compute(c['route'],c['args'])==c['expected']
    try:compute(c['route'],c['invalid'])
    except Refused:pass
    else:raise AssertionError(c['route'])
    p=subprocess.run([sys.executable,str(root/'cli.py'),c['route']],input=json.dumps(c['args']),text=True,capture_output=True,check=True)
    assert json.loads(p.stdout)['result']==c['expected']
    p=subprocess.run([sys.executable,str(root/'cli.py'),c['route']],input=json.dumps(c['invalid']),text=True,capture_output=True)
    assert p.returncode==2 and json.loads(p.stdout)=={'status':'REFUSED'}
with tempfile.TemporaryDirectory() as d:
    f=Path(d)/'cases.json'
    subprocess.run([sys.executable,str(root/'generate-parity.py'),str(f)],check=True)
    out=subprocess.run(['node',str(root/'verify.mjs')],input=f.read_text(),text=True,capture_output=True,check=True)
    print(out.stdout.strip())
print(json.dumps({'exact_python':15,'python_refusals':15,'cli_positive':15,'cli_refused':15}))
