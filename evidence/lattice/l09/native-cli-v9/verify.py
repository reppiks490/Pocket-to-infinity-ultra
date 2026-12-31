"""Exact pinned native v9 fixed-route independent qualification."""
import ast,hashlib,json,os,random,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
SRC=HERE/'native_data'
PIN_BYTES=(HERE/'SOURCE_PINS.json').read_bytes()
assert hashlib.sha256(PIN_BYTES).hexdigest()=='bc3bf3e47d151acc8f7390365e520c37e9f0b45f3a143367915f59f6f13fc2a5'
PINS=json.loads(PIN_BYTES)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def verify_pins():
    assert {p.name for p in SRC.iterdir()}==set(PINS)
    safe={'argparse','hashlib','json','pathlib','sys','re','fractions','math','collections','datetime','xml','decimal','html','csv','io','calendar'}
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
    assert PINS['interval_ledger.py']['sha256']=='8df39a633a64d242854058cd0f004b2c0f708e3bd6f6c40b4a55ea3da1b98309' and PINS['interval_ledger.py']['git_blob']=='a7d0f73e66c06206987357a5f4493b047e4a4299'
    return inventory
def run(raw):
    env={k:os.environ[k] for k in ('PATH','SYSTEMROOT','WINDIR','TMP','TEMP') if k in os.environ}
    args=[sys.executable,'-I','-B']
    return [subprocess.run(args+list(a),input=raw,capture_output=True,cwd=SRC,timeout=15,env=env) for a in [(str(SRC/'interval_ledger.py'),),(str(SRC/'native_data.py'),'call','data.interval_coverage_ledger')]]
from collections import Counter
def oracle(req):
    lo,hi=req['window'];rows=req['intervals'];counts=dict(input=len(rows),fully_inside=0,clipped=0,outside=0,zero_length=0);acct=[];ends={lo,hi}
    for r in rows:
        s,e=r['start'],r['end'];n=e-s;a,b=max(lo,s),min(hi,e);inside=max(0,b-a)
        status='zero_length' if n==0 else 'outside' if inside==0 else 'fully_inside' if n==inside else 'clipped'
        counts[status]+=1;acct.append(dict(id=r['id'],status=status,input_duration=n,inside_duration=inside,outside_duration=n-inside,inside=[a,b] if inside else None))
        if inside:ends.update((a,b))
    hist=Counter();segments=[];positions=sorted(ends)
    for a,b in zip(positions,positions[1:]):
        # Independent scan of all original intervals at each elementary span.
        active=sorted(r['id'] for r in rows if r['start']<=a and r['end']>=b);n=len(active)
        hist[n]+=b-a;segments.append(dict(start=a,end=b,count=n,kind='gap' if n==0 else 'covered' if n==1 else 'overlap',active_ids=active[:8],omitted_active_ids=max(0,n-8)))
    gap=hist[0];union=sum(v for k,v in hist.items() if k);double=sum(v for k,v in hist.items() if k>=2);multi=sum(k*v for k,v in hist.items())
    if hi-lo<=96:
        brute=Counter(sum(r['start']<=t<r['end'] for r in rows) for t in range(lo,hi))
        assert dict(brute)=={k:v for k,v in hist.items() if v}
    totals={k:sum(x[k+'_duration'] for x in acct) for k in ('input','inside','outside')}
    return dict(schema='pocket.lattice.l09.interval_conflict_ledger.v1',window=[lo,hi],scope='supplied_intervals_only',counts=counts,
      durations=dict(window=hi-lo,gap=gap,union=union,double_covered=double,multiplicity=multi,excess_multiplicity=multi-union),
      input_duration_accounting=dict(raw=totals['input'],inside=totals['inside'],outside=totals['outside']),peak_concurrency=max(hist,default=0),
      duration_by_concurrency=[dict(count=k,duration=v) for k,v in sorted(hist.items()) if v],segments=segments,intervals=sorted(acct,key=lambda r:r['id']),
      conservation=dict(window_partition=True,interval_partition=True,multiplicity=True))
def spec(w,rows):return dict(window=w,intervals=rows)
def row(i,s,e):return dict(id=i,start=s,end=e)
def compare(q,raw=None):
    raw=canon(q) if raw is None else raw
    a,b=run(raw);assert a.returncode==b.returncode==0 and not a.stderr and not b.stderr,(a.stderr,b.stderr)
    x,y=json.loads(a.stdout),json.loads(b.stdout);expected=oracle(q);assert x==y==expected,(x,expected)
    return {'request_sha256':sha(raw),'canonical_result_sha256':sha(canon(x)),'direct_stdout_sha256':sha(a.stdout),'native_stdout_sha256':sha(b.stdout)}
def main():
    static=verify_pins();out={}
    q=spec([-4,8],[row('a',-9,0),row('b',0,5),row('c',0,0),row('d',5,12),row('e',-12,-4),row('f',8,10)]+[row(f'overlap-{i}',0,5) for i in range(12)])
    out['compound']=compare(q);rng=random.Random(417)
    for j in range(150):
        lo,hi=sorted(rng.sample(range(-20,21),2));rows=[]
        for k in range(rng.randrange(22)):
            a,b=sorted([rng.randrange(-30,31),rng.randrange(-30,31)]);rows.append(row(str(k),a,b))
        out[f'seed-{j:03}']=compare(spec([lo,hi],rows))
    m,M=-(2**31),2**31-1
    for j,q in enumerate([spec([0,0],[row('zero',0,0),row('spans',-1,1)]),spec([m,M],[row('full',m,M),row('right',0,M),row('left',m,0)]),spec([0,1],[row(str(i),-1,2) for i in range(2000)]),spec([0,2],[row('😀'*32,0,1),row('é'*64,1,2)]),spec([0,3],[])]):
        out[f'boundary-{j}']=compare(q)
    raw=canon(spec([0,1],[]));padded=raw+b' '*(1048576-len(raw));out['cap-exact']=compare(spec([0,1],[]),padded)
    a,b=run(padded+b' ');assert a.returncode!=0 and b.returncode!=0 and not a.stdout and not b.stdout
    invalid=[spec([1,0],[]),spec([True,1],[]),spec([0,2**31],[]),spec([0,1],[row('x',2,1)]),spec([0,1],[row('x',0,1)]*2),spec([0,1],[row('😀'*33,0,1)]),spec([0,1],[row(' ',0,1)]),spec([0,1],[row(str(i),0,1) for i in range(2001)]),spec([0,1],[dict(row('x',0,1),extra=True)]),spec([0,1],[row('x',0.0,1)]),spec([0,1],[row('x',False,1)]),spec([0,1],[row('\ud800',0,1)]),dict(spec([0,1],[]),extra=True)]
    refusals=[]
    for raw in [canon(x) for x in invalid]+[b'\xff',b'{"window":[0,1],"window":[0,2],"intervals":[]}',b'{"window":[0,NaN],"intervals":[]}']:
        a,b=run(raw);assert a.returncode!=0 and b.returncode!=0 and not a.stdout and not b.stdout;refusals.append(sha(raw))
    assert verify_pins()==static
    return {'schema':'l09-i.native-v9.qualification.v1','main':'64cee0bbf864a68bc83098841e2e5c7b6b606d55','root_producer_ref':'0279a24b9c86bebe2bc49506a14c05a697f24d19','route':'data.interval_coverage_ledger','source_pins':PINS,'static_import_review':static,'valid_paired':len(out),'cases':out,'paired_refused':len(refusals),'refusal_request_sha256':refusals,'both_1mib_boundary':{'at_cap_passed':True,'above_cap_both_refused':True},'scope':'synthetic root half-open integer interval ledger only; canonical equality, raw stdout order differs; no MCP, live monitoring, scheduler, capacity optimization or deployment'}
if __name__=='__main__':print(json.dumps(main(),sort_keys=True,indent=2))
