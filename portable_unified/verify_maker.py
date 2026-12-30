"""Exercise Maker via a fresh shared MCP process and compare with the local engine."""
import base64
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1]
GATE=ROOT/'portable_unified'
cli=[sys.executable,'-I','-B',str(GATE/'unified.py')]
node=shutil.which('node')
assert node
reference="""import {catalog,execute} from './maker/engine.mjs'
console.log(JSON.stringify(catalog.map(t=>[t.id,t.example,execute(t.id,t.example)])))
"""
cases=json.loads(subprocess.check_output([node,'--input-type=module','-e',reference],
    cwd=ROOT,env={'LANG':'C.UTF-8'},timeout=30))
expected=json.loads((ROOT/'maker/manifest.json').read_bytes())
assert [t['name'] for t in expected]==[t[0] for t in cases]
assert len(set(t[0] for t in cases))==len(expected)
count=0
def request(method,**params):
    global count
    count+=1
    p.stdin.write(json.dumps(dict(jsonrpc='2.0',id=count,method=method,params=params))+'\n')
    p.stdin.flush()
    response=json.loads(p.stdout.readline())
    assert response['id']==count
    return response

with TemporaryDirectory() as work, subprocess.Popen(cli+['mcp'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
        cwd=work,text=True,encoding='utf-8') as p:
    try:
        init=request('initialize',protocolVersion='2025-11-25',clientInfo={'name':'check','version':'1'},capabilities={})
        assert init['result']['protocolVersion']=='2025-11-25'
        p.stdin.write('{"jsonrpc":"2.0","method":"notifications/initialized"}\n')
        listing=request('tools/list')['result']['tools']
        names={t['name'] for t in expected}
        assert [t for t in listing if t['name'] in names]==expected
        assert len(listing)==267+len(cases)
        for key,example,want in cases:
            msg=request('tools/call',name=key,arguments=example)
            assert 'result' in msg,(key,msg.get('error'))
            got=msg['result']
            assert not got['isError'] and got['structuredContent']==json.loads(got['content'][0]['text'])==want,key
            bad=request('tools/call',name=key,arguments={**example,'__unregistered':True})
            assert 'error' in bad,key
        def run(name,args):return request('tools/call',name=name,arguments=args)['result']['structuredContent']
        gear=run('project.gear',dict(teeth=24,module=2,pressureAngle=20,bore=10,height=5,density=1.24))
        stl=run('cad.binary_stl',dict(mesh=gear['mesh']))
        restored=run('cad.read_stl',dict(base64=stl['base64']))
        audit=run('solid.audit',dict(mesh=restored))
        assert audit['closed'] and abs(audit['signedVolume']/gear['volume']-1)<1e-6
        assert 'error' in request('tools/call',name='cad.read_obj',arguments={'text':'x'*500001})
        assert request('ping')['result']=={}
    finally:
        p.stdin.close()
        p.wait(timeout=20)
with TemporaryDirectory() as work:
    proc=subprocess.run(cli+['call','project.gear'],input=b'{}',env={'PATH':work,'LANG':'C.UTF-8'},cwd=work,
        stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=10)
    assert proc.returncode!=0 and not proc.stdout
print(json.dumps(dict(entrypoints=len(cases),parity=len(cases),extraFieldRefusals=len(cases),
    binaryRoundTrip=True,gearStlSha256=hashlib.sha256(base64.b64decode(stl['base64'])).hexdigest(),
    volumeMm3=audit['signedVolume'],largeInputRecovery=True,missingRuntimeRefused=True)))
