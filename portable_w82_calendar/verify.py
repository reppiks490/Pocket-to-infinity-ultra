import json,subprocess,sys,tempfile
from pathlib import Path
from w82_calendar_entry import checked,NAMES
from pocket_executor import Refused
root=Path(__file__).resolve().parent
cases=json.loads((root/'w82_calendar/fixtures.json').read_text())
assert len(NAMES)==14
ok=bad=0
for c in cases:
    try:r=checked(c['route'],c['arguments']);status='EXECUTED'
    except Refused:r=None;status='REFUSED'
    assert status==c['status'] and r==c['result']
    p=subprocess.run([sys.executable,str(root/'cli.py'),c['route']],input=json.dumps(c['arguments']),text=True,capture_output=True)
    assert p.returncode==(0 if status=='EXECUTED' else 2)
    d=json.loads(p.stdout);assert d['status']==status and d.get('result')==r
    if status=='EXECUTED':ok+=1
    else:bad+=1
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'cases.json'
    subprocess.run([sys.executable,str(root/'generate-parity.py'),str(p)],check=True)
    print(subprocess.run(['node',str(root/'verify.mjs')],input=p.read_text(),text=True,capture_output=True,check=True).stdout.strip())
print(json.dumps({'python_exact':ok,'python_refused':bad,'cli_exact':ok,'cli_refused':bad}))
