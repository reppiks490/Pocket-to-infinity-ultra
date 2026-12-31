"""Exact pinned native v9 fixed-route continuity qualification."""
import ast,hashlib,json,os,random,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
SRC=HERE/'native_data'
PINS=json.loads((HERE/'SOURCE_PINS.json').read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def verify_pins():
    assert {p.name for p in SRC.iterdir()}==set(PINS)
    safe={'argparse','hashlib','json','pathlib','sys','re','fractions','math','collections','datetime','xml','csv','io','calendar','html','decimal'}
    inventory={}
    for n,pin in PINS.items():
        p=SRC/n;assert p.is_file() and not p.is_symlink();b=p.read_bytes()
        assert sha(b)==pin['sha256'] and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\x00'+b).hexdigest()==pin['git_blob'] and len(b)==pin['bytes']
        a=ast.parse(b);imports=[]
        for node in ast.walk(a):
            if isinstance(node,ast.Import):imports.extend(x.name.split('.')[0] for x in node.names)
            elif isinstance(node,ast.ImportFrom):assert node.level==0;imports.append(node.module.split('.')[0])
            elif isinstance(node,ast.Call) and isinstance(node.func,ast.Name):assert node.func.id not in {'eval','exec','compile','__import__','open'}
        assert set(imports)<=safe|({p.removesuffix('.py') for p in PINS if p!='native_data.py'} if n=='native_data.py' else set())
        inventory[n]={'imports':sorted(set(imports)),'top_level_statement_types':[type(node).__name__ for node in a.body]}
    w=ast.parse((SRC/'native_data.py').read_bytes())
    pins=next(ast.literal_eval(x.value) for x in w.body if isinstance(x,ast.Assign) and isinstance(x.targets[0],ast.Name) and x.targets[0].id=='PINS')
    assert pins=={n:p['sha256'] for n,p in PINS.items() if n!='native_data.py'}
    assert PINS['native_data.py']['git_blob']=='be5e9ecabf66bd17cb79a64ff37ee995d3bd85f6'
    assert PINS['foreign_key_audit.py']['sha256']=='38e610a730148306577e502015fc400eda5f2a4f2f3d9e866e4a22c81e3fbc17'
    upstream=(HERE/'UPSTREAM_SHA256SUMS').read_bytes()
    assert hashlib.sha1(b'blob '+str(len(upstream)).encode()+b'\x00'+upstream).hexdigest()=='df2be80c7aec2713beb59e9e4ded0a872cc062a4'
    sums={n:h for h,n in (line.split() for line in upstream.decode().splitlines())}
    assert all(sums[n]==x['sha256'] for n,x in PINS.items())
    assert len(pins)==40
    assert (HERE/'reviewed-original/foreign_key_audit.py').read_bytes()==(SRC/'foreign_key_audit.py').read_bytes()
    return inventory
def run(raw):
    env={k:os.environ[k] for k in ('PATH','SYSTEMROOT','WINDIR','TMP','TEMP') if k in os.environ}
    args=[sys.executable,'-I','-B']
    return [subprocess.run(args+list(a),input=raw,capture_output=True,cwd=SRC,timeout=15,env=env) for a in [(str(HERE/'reviewed-original/foreign_key_audit.py'),),(str(SRC/'native_data.py'),'call','data.foreign_key_audit')]]
def typed(v):return (type(v).__name__,v.hex() if type(v) is float else v)
def oracle(q):
    pk,ck=q['parent_keys'],q['child_keys'];p=q['parents'];c=q['children']
    cl=[]
    for r in c:
        absent=[i for i,k in enumerate(ck) if k not in r]
        null=[i for i,k in enumerate(ck) if k in r and r[k] is None]
        matches=[]
        if absent or null:status='absent' if absent else 'null'
        else:
            vals=tuple(typed(r[k]) for k in ck)
            matches=[i for i,x in enumerate(p) if all(k in x and x[k] is not None for k in pk) and tuple(typed(x[k]) for k in pk)==vals]
            status='orphan' if not matches else 'valid' if len(matches)==1 else 'ambiguous'
        cl.append((status,absent,null,matches))
    return cl
def make(p,c,pk=['account','tag'],ck=['fk','kind']):return dict(parents=p,children=c,parent_keys=pk,child_keys=ck)
def compare(q,raw=None):
    raw=canon(q) if raw is None else raw
    a,b=run(raw);assert a.returncode==b.returncode==0 and not a.stderr and not b.stderr
    x,y=json.loads(a.stdout),json.loads(b.stdout);assert x==y
    for row,(status,absent,null,matches) in zip(y['children'],oracle(q)):
        assert row['status']==status
        if status in ('absent','null'):assert row['absent_positions']==absent and row['null_positions']==null
        elif status=='valid':assert row['parent_index']==matches[0]
        elif status=='ambiguous':assert y['duplicate_parent_groups'][row['group_id']]['parent_indices']==matches
    assert sum(v for k,v in y['counts']['children'].items() if k!='input')==len(q['children'])
    return {'request_sha256':sha(raw),'canonical_result_sha256':sha(canon(x)),'direct_stdout_sha256':sha(a.stdout),'native_stdout_sha256':sha(b.stdout)}
def main():
    static=verify_pins()
    q=make([{'account':True,'tag':'x'},{'account':1,'tag':'x'},{'account':1.0,'tag':'x'},{'account':-0.0,'tag':'x'},{'account':0.0,'tag':'x'},{'account':True,'tag':'x'}],
        [{'fk':True,'kind':'x'},{'fk':1,'kind':'x'},{'fk':1.0,'kind':'x'},{'fk':-0.0,'kind':'x'},{'fk':0.0,'kind':'x'},{'fk':'1','kind':'x'},{'fk':None},{'fk':None,'kind':'x'}])
    out={'compound':compare(q)};rng=random.Random(496)
    values=[True,False,0,1,-1,0.0,-0.0,1.0,'1','é','😀',None]
    for j in range(100):
        def rows(ks):return [{k:rng.choice(values) for k in ks if rng.randrange(5)} for _ in range(rng.randrange(12))]
        out[f'seed-{j:03}']=compare(make(rows(['account','tag']),rows(['fk','kind'])))
    for i,q in enumerate([make([],[]),make([{'account':i,'tag':'t'} for i in range(10000)],[{'fk':9999,'kind':'t'}]),make([{'account':2**53-1,'tag':'😀'*4096}],[{'fk':2**53-1,'kind':'😀'*4096}]),make([{'a'+str(i):i for i in range(16)}],[{'b'+str(i):i for i in range(16)}],['a'+str(i) for i in range(16)],['b'+str(i) for i in range(16)])]):
        out[f'boundary-{i}']=compare(q)
    empty=make([],[]);raw=canon(empty);padded=raw+b' '*(1048576-len(raw));out['native-cap-exact']=compare(empty,padded)
    a,b=run(padded+b' ');assert a.returncode==0 and b.returncode!=0 and not b.stdout
    invalid=[make([],[],['a'],['b','c']),make([],[],['a','a'],['b','c']),make([],[],[' '],['b']),make([{'account':2**53}],[]),make([], [{'fk':[]}]),make([{'account':'\ud800'}],[]),make([{}]*10001,[]),make([{'account':1,'other':'x'*4097}],[]),dict(empty,extra=True),make([{'key'+str(i):i for i in range(65)}],[])]
    refusals=[]
    for raw in [canon(x) for x in invalid]+[b'\xff',b'{"parents":[],"parents":[],"children":[],"parent_keys":["a"],"child_keys":["b"]}',b'{"parents":[{"a":NaN}],"children":[],"parent_keys":["a"],"child_keys":["b"]}',b'{"parents":[{"a":1e999}],"children":[],"parent_keys":["a"],"child_keys":["b"]}']:
        a,b=run(raw);assert a.returncode!=0 and b.returncode!=0 and not a.stdout and not b.stdout;refusals.append(sha(raw))
    assert verify_pins()==static
    prior=json.loads((HERE/'PRIOR_RECEIPT.json').read_bytes())
    assert prior['cases']==out and prior['refusal_request_sha256']==refusals
    assert prior['valid_paired']==len(out) and prior['paired_refused']==len(refusals)
    assert prior['native_1mib_boundary']=={'at_cap_passed':True,'above_cap_native_refused_direct_passed':True}
    return {'previous_receipt_sha256':sha((HERE/'PRIOR_RECEIPT.json').read_bytes()),'previous_main':prior['main'],'unchanged_accepted_case_receipts':len(out),'unchanged_refusal_request_hashes':len(refusals),'unchanged_native_cap_outcomes':True,'new_test_credit':0,'schema':'l07-h.native-v9.continuity.v1','main':'64cee0bbf864a68bc83098841e2e5c7b6b606d55','route':'data.foreign_key_audit','source_pins':PINS,'static_import_review':static,'valid_paired':len(out),'cases':out,'paired_refused':len(refusals),'refusal_request_sha256':refusals,'native_1mib_boundary':{'at_cap_passed':True,'above_cap_native_refused_direct_passed':True},'scope':'synthetic fixed CLI only; parsed structure exact, raw stdout order differs; no MCP, live host, provider, mutation, deployment or completeness claim'}
if __name__=='__main__':print(json.dumps(main(),sort_keys=True,indent=2))
