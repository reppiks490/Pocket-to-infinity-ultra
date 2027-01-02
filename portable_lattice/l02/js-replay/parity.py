"""Exact reviewed Python producer/replay vs literal Node CLI, synthetic only."""
import hashlib,json,random,subprocess,sys,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def run():
    pins={'portable_lattice/l02/multiset_delta.py':'b63a26f8160254dd55408d6fcf61610be94532687bedf1f7d99405d670a4c347','portable_lattice/l02/replay/replay_delta.py':'7ba84d274e495285121575a397f5137c80841712eb1656b43b7dc6506e162c61'}
    for n,h in pins.items():
        p=ROOT/n;assert p.is_file() and not p.is_symlink() and sha(p.read_bytes())==h
    sys.path.insert(0,str(ROOT))
    from portable_lattice.l02.multiset_delta import compare
    from portable_lattice.l02.replay.replay_delta import replay
    node=shutil.which('node');assert node
    def call(raw):return subprocess.run([node,str(HERE/'cli.mjs')],cwd=ROOT,input=raw,capture_output=True,timeout=20)
    rng=random.Random(2026123102)
    cases=[([],[],['id']),([{'id':True,'x':None},{'id':1,'x':False},{'id':'1'}],[{'id':True},{'id':1,'x':0},{'id':'1','x':None}],['id']),([{'id':'𐀀'},{'id':'\uE000'}],[{'id':'é'},{'id':'e\u0301'}],['id']),([{'id':2**53-1,'x':-2**53+1}],[{'id':2**53-1}],['id']),([{'id':1,'x':0}]*1000,[{'id':1,'x':False}]*1000,['id'])]
    values=[True,False,0,1,-9,'1','雪','𐀀','\uE000',None,'']
    for i in range(128):
        def side():
            rows=[]
            for j in range(rng.randrange(20)):
                r={'id':rng.choice(values[:-2]),'salt':i}
                if rng.randrange(3):r['v']=rng.choice(values)
                rows.append(r)
            return rows
        cases.append((side(),side(),['id','salt']))
    receipts=[]
    for i,(b,a,k) in enumerate(cases):
        report=compare(b,a,k);req={'before':b,'key_fields':k,'report':report};raw=canon(req)
        expected=replay(**req);expected['request_sha256']=sha(raw);p=call(raw)
        assert p.returncode==0 and p.stdout==canon(expected)+b'\n' and not p.stderr,(i,p.stderr)
        assert sorted(map(canon,expected['target']))==sorted(map(canon,a))
        assert sorted(map(canon,expected['inverse']))==sorted(map(canon,b))
        receipts.append({'case':i,'input_sha256':sha(raw),'stdout_sha256':sha(p.stdout)})
    negative=[b'{"before":[],"before":[]}',b'{"x":1.0}',b'{"x":1e0}',b'{"x":9007199254740992}',b'\xff',b' '* (4*1024*1024+1)]
    b,a,k=cases[1];r=compare(b,a,k)
    for field in ('rows_before','rows_after','unchanged_rows'):
        tam=json.loads(canon(r));tam[field]+=1;negative.append(canon({'before':b,'key_fields':k,'report':tam}))
    for raw in negative:
        p=call(raw);assert p.returncode==2 and not p.stdout
    return {'status':'PASS','positive_exact_cli_cases':len(cases),'generated_cases':128,'negative_refusals':len(negative),'receipt_cases':receipts,'source_pins':pins}
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,separators=(',',':')))
