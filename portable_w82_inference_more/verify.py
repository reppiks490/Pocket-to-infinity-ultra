import importlib.util,json,math,subprocess,sys,tempfile
from pathlib import Path
from w82_inference_more_entry import checked,NAMES
from pocket_executor import Refused
root=Path(__file__).resolve().parent
cases=json.loads((root/'w82_inference_more/fixtures.json').read_text())
assert len(NAMES)==9
def same(a,b):
    if isinstance(a,(int,float)) and not isinstance(a,bool) and isinstance(b,(int,float)) and not isinstance(b,bool):
        return math.isclose(a,b,rel_tol=1e-9,abs_tol=1e-12)
    if isinstance(a,dict) and isinstance(b,dict):return a.keys()==b.keys() and all(same(a[k],b[k]) for k in a)
    if isinstance(a,list) and isinstance(b,list):return len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
    return a==b
ok=bad=0
for c in cases:
    try:r=checked(c['route'],c['arguments']);status='EXECUTED'
    except Refused:r=None;status='REFUSED'
    assert status==c['status'] and same(r,c['result'])
    p=subprocess.run([sys.executable,str(root/'cli.py'),c['route']],input=json.dumps(c['arguments']),text=True,capture_output=True)
    assert p.returncode==(0 if status=='EXECUTED' else 2)
    d=json.loads(p.stdout);assert d['status']==status and same(d.get('result'),r)
    if status=='EXECUTED':ok+=1
    else:bad+=1
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'cases.json'
    if importlib.util.find_spec('scipy') is None:
        p.write_text('[]');print('Independent SciPy oracle skipped: dependency not present; no installation attempted')
    else:
        subprocess.run([sys.executable,str(root/'generate-parity.py'),str(p)],check=True)
    print(subprocess.run(['node',str(root/'verify.mjs')],input=p.read_text(),text=True,capture_output=True,check=True).stdout.strip())
print(json.dumps({'python_within_tolerance':ok,'python_refused':bad,'cli_within_tolerance':ok,'cli_refused':bad}))
