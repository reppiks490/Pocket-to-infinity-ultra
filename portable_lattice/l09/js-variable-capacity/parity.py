"""Actual Node CLI parity with reviewed Python and independent direct slice oracle."""
import hashlib,json,random,subprocess,sys,shutil,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(',',':')).encode()
PINS={'portable_lattice/l09/variable-capacity/variable.py':'b77abebcf633cdb32b84fab39e2afb0a4fbe8f5e48b9e29265d273821c380535','portable_lattice/l09/capacity/capacity_audit.py':'134fe399714d9d82e322d87cdec3501ad63b519e1291ddef4198493f954b7fc5','portable_lattice/l09/interval_ledger.py':'8df39a633a64d242854058cd0f004b2c0f708e3bd6f6c40b4a55ea3da1b98309'}
def oracle(req,out):
    lo,hi=req['window'];b={lo,hi}
    for r in req['intervals']:
        a,z=max(lo,r['start']),min(hi,r['end'])
        if a<z:b.update((a,z))
    for s in req['schedule']:b.update((s['start'],s['end']))
    points=sorted(b);slices=list(zip(points,points[1:]))
    assert len(slices)==len(out['segments'])
    for (a,z),x in zip(slices,out['segments']):
        active=[r for r in req['intervals'] if r['start']<=a<r['end']]
        cap=next((s['capacity'] for s in req['schedule'] if s['start']<=a<s['end']),None)
        load=sum(r['weight'] for r in active);status='unknown' if cap is None else 'over' if load>cap else 'at' if load==cap else 'under'
        assert (x['start'],x['end'],x['capacity'],x['load'],x['active_count'],x['zero_weight_count'],x['status'])==(a,z,cap,load,len(active),sum(r['weight']==0 for r in active),status)
        assert x['demand_unit_time']==str(load*(z-a))
        assert x['capacity_unit_time']==(None if cap is None else str(cap*(z-a)))
        assert x['overload_unit_time']==(None if cap is None else str(max(0,load-cap)*(z-a)))
        assert x['unused_capacity_unit_time']==(None if cap is None else str(max(0,cap-load)*(z-a)))
    return len(slices)
def run():
    for n,h in PINS.items():
        p=ROOT/n;assert p.is_file() and not p.is_symlink() and sha(p.read_bytes())==h
    sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'portable_lattice/l09/variable-capacity'))
    from variable import audit
    node=shutil.which('node');assert node
    def call(raw):return subprocess.run([node,str(HERE/'cli.mjs')],cwd=ROOT,input=raw,capture_output=True,timeout=20)
    def r(i,a,b,w):return dict(id=i,start=a,end=b,weight=w)
    def s(a,b,c):return dict(start=a,end=b,capacity=c)
    cases=[dict(window=[0,6],intervals=[r('a',0,3,2),r('b',3,6,5)],schedule=[s(0,2,0),s(3,6,5)]),dict(window=[0,0],intervals=[r('x',-1,1,2)],schedule=[]),
      dict(window=[-2147483648,2147483647],intervals=[r('雪',-2147483648,2147483647,2147483647),r('😀',-2147483648,2147483647,2147483647)],schedule=[s(-2147483648,2147483647,2147483647)]),
      dict(window=[0,1],intervals=[r(str(i),0,1,2147483647) for i in range(2000)],schedule=[s(0,1,0)]),
      dict(window=[0,5],intervals=[r('a',-4,2,0),r('b',2,8,3),r('c',3,3,7)],schedule=[s(1,2,1),s(2,4,2)])]
    rng=random.Random(9012026)
    for i in range(128):
        lo,hi=0,rng.randrange(0,21);rows=[]
        for j in range(rng.randrange(20)):
            a,b=sorted([rng.randrange(-7,25),rng.randrange(-7,25)]);rows.append(r(f'{i}-{j}-雪',a,b,rng.randrange(7)))
        caps=[s(t,t+1,rng.choice([0,1,5,2147483647])) for t in range(lo,hi) if rng.randrange(3)]
        rng.shuffle(caps);rng.shuffle(rows);cases.append(dict(window=[lo,hi],intervals=rows,schedule=caps))
    receipts=[];checks=0
    for i,req in enumerate(cases):
        raw=canon(req);expected=audit(**req);expected['request_sha256']=sha(raw);p=call(raw)
        q=subprocess.run([sys.executable,'-B',str(ROOT/'portable_lattice/l09/variable-capacity/variable.py')],cwd=ROOT,input=raw,capture_output=True,timeout=20,env={'PATH':os.defpath,'PYTHONPATH':str(ROOT)})
        assert p.returncode==q.returncode==0 and not p.stderr and not q.stderr and p.stdout==q.stdout==canon(expected)+b'\n',(i,p.stderr,q.stderr)
        checks+=oracle(req,json.loads(p.stdout));receipts.append({'case':i,'input_sha256':sha(raw),'stdout_sha256':sha(p.stdout),'python_cli_stdout_sha256':sha(q.stdout),'node_exit_code':p.returncode,'python_cli_exit_code':q.returncode})
    bad=[b'{"x":1.0}',b'{"x":1e0}',b'{"x":1,"x":2}',b'\xff',b' '*1048577,canon(dict(window=[0,2],intervals=[],schedule=[s(0,2,1),s(1,2,2)])),canon(dict(window=[0,2],intervals=[],schedule=[s(-1,2,1)])),canon(dict(window=[0,2],intervals=[r('x',0,2,True)],schedule=[])),canon(dict(window=[0,2],intervals=[r('x',0,2,1),r('x',0,1,0)],schedule=[]))]
    for raw in bad:
        p=call(raw);q=subprocess.run([sys.executable,'-B',str(ROOT/'portable_lattice/l09/variable-capacity/variable.py')],cwd=ROOT,input=raw,capture_output=True,timeout=20,env={'PATH':os.defpath,'PYTHONPATH':str(ROOT)})
        assert p.returncode==q.returncode==2 and not p.stdout and not q.stdout and p.stderr==q.stderr
    return {'status':'PASS','positive_exact_both_cli_cases':len(cases),'positive_exact_cli_cases':len(cases),'generated_cases':128,'negative_refusals':len(bad),'independent_segment_checks':checks,'receipt_cases':receipts}
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,separators=(',',':')))
