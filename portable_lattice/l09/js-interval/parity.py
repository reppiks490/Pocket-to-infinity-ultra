"""Fixed actual Python and Node interval ledgers and independent elementary interval oracle."""
import collections,hashlib,json,pathlib,random,subprocess,sys
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PIN='8df39a633a64d242854058cd0f004b2c0f708e3bd6f6c40b4a55ea3da1b98309'
def enc(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(',',':')).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def i(id,a,b):return dict(id=id,start=a,end=b)
def q(lo,hi,rows):return dict(window=[lo,hi],intervals=rows)
def oracle(q,r):
    lo,hi=q['window'];rows=q['intervals'];counts=dict(input=len(rows),fully_inside=0,clipped=0,outside=0,zero_length=0);account=[];endpoints={lo,hi}
    for v in sorted(rows,key=lambda x:x['id']):
        a,b=v['start'],v['end'];raw=b-a;left,right=max(a,lo),min(b,hi);inside=max(0,right-left)
        status='zero_length' if raw==0 else 'outside' if inside==0 else 'fully_inside' if raw==inside else 'clipped'
        counts[status]+=1
        if inside:endpoints.update((left,right))
        account.append(dict(id=v['id'],status=status,input_duration=raw,inside_duration=inside,outside_duration=raw-inside,inside=[left,right] if inside else None))
    assert r['counts']==counts and r['intervals']==account
    # Independent elementary span scan over original declarations, not sweep events.
    ends=sorted(endpoints);hist=collections.Counter();segments=[]
    for a,b in zip(ends,ends[1:]):
        active=sorted(v['id'] for v in rows if v['start']<=a and b<=v['end'] and v['start']<v['end'])
        n=len(active);hist[n]+=b-a
        segments.append(dict(start=a,end=b,count=n,kind='gap' if n==0 else 'covered' if n==1 else 'overlap',active_ids=active[:8],omitted_active_ids=max(0,n-8)))
    assert r['segments']==segments
    assert r['duration_by_concurrency']==[dict(count=n,duration=d) for n,d in sorted(hist.items())]
    assert r['peak_concurrency']==max(hist,default=0)
    gap=hist[0];union=sum(d for n,d in hist.items() if n);double=sum(d for n,d in hist.items() if n>=2);multi=sum(n*d for n,d in hist.items())
    assert r['durations']==dict(window=hi-lo,gap=gap,union=union,double_covered=double,multiplicity=multi,excess_multiplicity=multi-union)
    assert r['input_duration_accounting']==dict(raw=sum(v['input_duration'] for v in account),inside=sum(v['inside_duration'] for v in account),outside=sum(v['outside_duration'] for v in account))
    assert all(r['conservation'].values()) and gap+union==hi-lo and multi==r['input_duration_accounting']['inside']
    tiny=hi-lo<=100
    if tiny:
        brute=collections.Counter(sum(v['start']<=x<v['end'] for v in rows) for x in range(lo,hi))
        assert brute==+hist
    return len(segments),tiny
def run():
    assert sha((ROOT/'portable_lattice/l09/interval_ledger.py').read_bytes())==PIN
    rng=random.Random(20270108);counts=collections.Counter();cases=[]
    def pair(label,raw,good=True):
        p=subprocess.run([sys.executable,'-I','-B',str(ROOT/'portable_lattice/l09/interval_ledger.py')],cwd=ROOT,input=raw,capture_output=True,timeout=40)
        j=subprocess.run(['node',str(HERE/'cli.mjs')],cwd=ROOT,input=raw,capture_output=True,timeout=40)
        digest=None;actual=None
        if good:
            assert p.returncode==j.returncode==0 and p.stderr==j.stderr==b'',(label,p.stderr,j.stderr)
            actual=json.loads(j.stdout);assert enc(actual)==enc(json.loads(p.stdout)),label
            n,tiny=oracle(json.loads(raw),actual);counts['elementary_segments']+=n;counts['tiny_integer_brute_cases']+=int(tiny);counts['oracle_cases']+=1;digest=sha(enc(actual));counts['accepted']+=1
        else:
            assert p.returncode==j.returncode==2 and p.stdout==j.stdout==b'' and json.loads(p.stderr)==json.loads(j.stderr),(label,p,j);counts['refused']+=1
        cases.append(dict(case=label,request_sha256=sha(raw),canonical_output_sha256=digest,producer_exit=p.returncode,node_exit=j.returncode,producer_stdout_sha256=sha(p.stdout),node_stdout_sha256=sha(j.stdout),producer_stderr_sha256=sha(p.stderr),node_stderr_sha256=sha(j.stderr)))
        return actual
    lo=-2**31;hi=2**31-1
    fixed=[
      ('fixture',json.loads((HERE/'example.json').read_bytes())),
      ('zero window',q(0,0,[i('a',-1,1),i('b',0,0)])),
      ('zero intervals',q(-5,5,[])),
      ('both touching',q(0,6,[i('a',0,3),i('b',3,6)])),
      ('clipped edges',q(0,8,[i('a',-3,1),i('b',7,12),i('c',-5,15),i('out',8,9),i('zero',-2,-2)])),
      ('Unicode witness and cap',q(0,2,[i(x,0,2) for x in ['𐀀','\ue000','a','b','c','d','e','f','g','h','é','__proto__']])),
      ('max ID bytes',q(0,1,[i('é'*64,0,1)])),
      ('signed extremes max multiplicity',q(lo,hi,[i(str(j),lo,hi) for j in range(2000)])),
      ('signed extremes partial clipping',q(lo+1,hi-1,[i('a',lo,hi),i('b',lo,lo+1),i('c',hi-1,hi),i('d',lo,lo)])),
      ('max intervals many segments',q(0,4000,[i(str(j),2*j,2*j+1) for j in range(2000)])),
    ]
    for label,req in fixed:pair(label,enc(req))
    pair('integer negative zero',b'{"window":[-0,1],"intervals":[{"id":"a","start":-0,"end":1}]}')
    raw=enc(q(0,1,[]));pair('exact raw cap',raw+b' '*(1048576-len(raw)))
    for n in range(120):
        a=rng.randint(-15,5);b=rng.randint(a,25);rows=[]
        for j in range(rng.randrange(30)):
            x,y=sorted([rng.randint(-20,30),rng.randint(-20,30)])
            rows.append(i(rng.choice(['x','𐀀','\ue000','__proto__'])+str(j),x,y))
        req=q(a,b,rows);r=pair(f'generated-{n:03}',enc(req))
        if n<30:rng.shuffle(rows);assert pair(f'permutation-{n:03}',enc(req))==r;counts['permutations']+=1
    bad=[b'{}',b'[]',b'{"window":[0,1],"window":[0,1],"intervals":[]}',b'\xff',b' '*1048577,
         b'{"window":[0,1.0],"intervals":[]}',b'{"window":[0,1e0],"intervals":[]}',b'{"window":[0,NaN],"intervals":[]}',
         enc(q(0,hi+1,[])),enc(q(lo-1,0,[])),enc(q(True,1,[])),enc(q(2,1,[])),
         enc(dict(window=[0,1,2],intervals=[])),enc(q(0,1,[i('x',2,1)])),enc(q(0,1,[i('x',0,1),i('x',0,1)])),
         enc(q(0,1,[i(' ',0,1)])),enc(q(0,1,[i('é'*65,0,1)])),enc(q(0,1,[i('\ud800',0,1)])),
         enc(q(0,1,[i(str(j),0,1) for j in range(2001)])),enc(q(0,1,[dict(i('x',0,1),extra=True)])),enc(dict(q(0,1,[]),extra=True)),enc(dict(window=[0,1],intervals={})),enc(q(0,1,[i('x',0,hi+1)]))]
    for n,raw in enumerate(bad):pair(f'refused-{n:03}',raw,False)
    return dict(schema='pocket.lattice.l09.js_interval_parity.v1',counts=dict(counts),case_count=len(cases),cases=cases)
if __name__=='__main__':sys.stdout.buffer.write(enc(run())+b'\n')
