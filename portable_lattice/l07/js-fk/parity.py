"""Fixed actual Python/Node CLI parity and independent binary64 typed-key oracle."""
import hashlib,json,random,subprocess,sys,shutil,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sha=lambda x:hashlib.sha256(x).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(',',':')).encode()
def typ(v):
    if type(v) is float:return ('float',struct.pack('>d',v))
    return (type(v).__name__,v)
def oracle(q):
    def row(r,keys,i):
        a=[j for j,k in enumerate(keys) if k not in r];n=[j for j,k in enumerate(keys) if k in r and r[k] is None]
        return (None,dict(index=i,status='absent' if a else 'null',absent_positions=a,null_positions=n)) if a or n else (tuple(typ(r[k]) for k in keys),dict(index=i))
    p=[row(r,q['parent_keys'],i) for i,r in enumerate(q['parents'])];c=[row(r,q['child_keys'],i) for i,r in enumerate(q['children'])]
    # Independent direct scan instead of producer hash index.
    distinct=[]
    for k,_ in p:
        if k is not None and k not in distinct:distinct.append(k)
    dup=[k for k in distinct if sum(x==k for x,_ in p)>1]
    groups=[dict(group_id=i,parent_indices=[j for j,(x,_) in enumerate(p) if x==k]) for i,k in enumerate(dup)]
    for k,r in p:
        if k is not None:r.update(dict(status='duplicate',group_id=dup.index(k)) if k in dup else dict(status='unique'))
    for k,r in c:
        if k is None:continue
        matches=[j for j,(x,_) in enumerate(p) if x==k]
        r.update(dict(status='orphan') if not matches else dict(status='valid',parent_index=matches[0]) if len(matches)==1 else dict(status='ambiguous',group_id=dup.index(k)))
    ps=[x for _,x in p];cs=[x for _,x in c]
    def count(rows,labels):return {'input':len(rows),**{k:sum(r['status']==k for r in rows) for k in labels}}
    return dict(parent_keys=q['parent_keys'],child_keys=q['child_keys'],parents=ps,children=cs,duplicate_parent_groups=groups,counts=dict(parents=count(ps,['unique','duplicate','absent','null']),children=count(cs,['valid','ambiguous','orphan','absent','null'])))
def run():
    p=ROOT/'portable_lattice/l07/foreign_key_audit.py';b=p.read_bytes();assert sha(b)=='38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17' and hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()=='fc6fa769b88e99ec56abb55683e0e599ffc0813f'
    node=shutil.which('node');assert node
    def call(raw):
        a=subprocess.run([sys.executable,'-I','-B',str(p)],cwd=ROOT,input=raw,capture_output=True,timeout=30)
        z=subprocess.run([node,str(HERE/'cli.mjs')],cwd=ROOT,input=raw,capture_output=True,timeout=30)
        return a,z
    def q(p,c,pk=['k'],ck=['k']):return dict(parents=p,children=c,parent_keys=pk,child_keys=ck)
    cases=[canon(q([],[])),b'{"parents":[{"k":-0},{"k":-0.0},{"k":0.0},{"k":1},{"k":1.0},{"k":true},{"k":"1"}],"children":[{"k":0},{"k":-1e-400},{"k":1e-400},{"k":1e0},{"k":true},{"k":"1"}],"parent_keys":["k"],"child_keys":["k"]}',
    b'{"parents":[{"k":1.0000000000000002},{"k":1.0000000000000001},{"k":5e-324},{"k":-5e-324}],"children":[{"k":1.0},{"k":1.0000000000000002},{"k":4.9406564584124654e-324},{"k":-4.9406564584124654e-324}],"parent_keys":["k"],"child_keys":["k"]}',
    canon(q([{'k':2**53-1},{'k':-(2**53-1)},{'k':'😀'*4096}],[{'k':2**53-1},{'k':'😀'*4096}])),
    canon(q([{'a':2,'b':0},{'a':1,'b':0},{'a':1,'b':0},{'a':2,'b':0}],[{'x':1,'y':0},{'y':None},{'x':None,'y':0}],['a','b'],['x','y'])),
    canon(q([{'k':'雪','ignored':'<private-looking synthetic>'}],[{'k':'雪','ignored':None}]))]
    cases.extend([canon(q([{'k':1}]*10000,[])),canon(q([{'k':1}],[{'k':1}]*10000)),
    canon(q([{**{f'k{j}':j for j in range(63)},'😀'*256:0}],[{f'k{j}':j for j in range(16)}],[f'k{j}' for j in range(16)],[f'k{j}' for j in range(16)]))])
    rng=random.Random(7072026);values=[None,True,False,0,-1,1,1.0,-0.0,0.0,1.0000000000000002,5e-324,1e308,'1','雪','𐀀','']
    for i in range(128):
        def side(keys):
            return [{**{k:rng.choice(values) for k in keys if rng.randrange(4)},'ignored':i} for _ in range(rng.randrange(30))]
        cases.append(canon(q(side(['a','b']),side(['x','y']),['a','b'],['x','y'])))
    receipts=[]
    for i,raw in enumerate(cases):
        a,z=call(raw);expected=canon(oracle(json.loads(raw)))+b'\n'
        assert a.returncode==z.returncode==0 and not a.stderr and not z.stderr and a.stdout==z.stdout==expected,(i,a.stderr,z.stderr)
        receipts.append({'case':i,'input_sha256':sha(raw),'python_stdout_sha256':sha(a.stdout),'node_stdout_sha256':sha(z.stdout)})
    bad=[b'{"x":1,"x":2}',b'{"x":NaN}',b'\xff',b' '* (4*1024*1024+1),canon(q([{'k':1,'ignored':2**53}],[])),canon(q([{'k':1,'ignored':{}}],[])),canon(q([{'k':1,'ignored':'a'*4097}],[])),canon(q([{'k':1,'ignored':'\ud800'}],[])),canon(q([],[],['k','k'],['k','k'])),b'{"parents":[{"k":1e999}],"children":[],"parent_keys":["k"],"child_keys":["k"]}',canon(q([],[],['k'],['x','y']))]
    bad.extend([canon(q([{'k':1}]*10001,[])),canon(q([],[{'k':1}]*10001)),canon(q([{**{f'f{j}':j for j in range(64)},'k':1}],[])),canon(q([],[],[str(j) for j in range(17)],[str(j) for j in range(17)])),canon(q([{'k':1,'a'*257:0}],[]))])
    for raw in bad:
        a,z=call(raw);assert a.returncode==z.returncode==2 and not a.stdout and not z.stdout and a.stderr==z.stderr
    return dict(status='PASS',actual_positive_both_cli_cases=len(cases),generated_cases=128,negative_exact_refusals=len(bad),independent_oracle_cases=len(cases),cases=receipts)
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,separators=(',',':')))
