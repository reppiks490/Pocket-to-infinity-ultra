"""Fixed actual Python L06 and Node cooccurrence CLI comparisons."""
import collections,hashlib,json,pathlib,random,subprocess,sys,itertools
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PIN='ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7'
def enc(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':')).encode()
def sha(v):return hashlib.sha256(v).hexdigest()
def oracle(q,r):
    cols=q['columns'];rows=q['rows'];n=len(rows);states=['MISSING','NULL','OBSERVED']
    def st(row,c):return 'MISSING' if c not in row else 'NULL' if row[c] is None else 'OBSERVED'
    pats=collections.Counter(tuple(st(row,c) for c in cols) for row in rows)
    assert r['patterns']==[dict(states=list(k),count=v) for k,v in sorted(pats.items())]
    assert r['columns']==cols and r['row_count']==n and sum(pats.values())==n
    for c,ct in zip(cols,r['column_counts']):
        a=sum(c not in row for row in rows);z=sum(c in row and row[c] is None for row in rows)
        assert ct==dict(column=c,denominator=n,absent=a,null=z,observed=n-a-z,unobserved=a+z)
    assert len(r['pairs'])==len(cols)*(len(cols)-1)//2
    for (a,b),p in zip(itertools.combinations(cols,2),r['pairs']):
        m={s:{t:sum(st(row,a)==s and st(row,b)==t for row in rows) for t in states} for s in states}
        assert p['left']==a and p['right']==b and p['states']==m and p['denominator']==n
        both=sum(a in row and row[a] is not None and b in row and row[b] is not None for row in rows)
        joint=sum((a not in row or row[a] is None) and (b not in row or row[b] is None) for row in rows)
        assert p['both_observed']==both and p['joint_missing']==joint and p['either_missing']==n-both and p['exactly_one_missing']==n-both-joint
        assert p['joint_missing_breakdown']==dict(absent_absent=m['MISSING']['MISSING'],absent_null=m['MISSING']['NULL'],null_absent=m['NULL']['MISSING'],null_null=m['NULL']['NULL'])
    return len(r['pairs'])
def run():
    assert sha((ROOT/'portable_lattice/l06/missingness.py').read_bytes())==PIN
    rng=random.Random(20270105);counts=collections.Counter();cases=[]
    def pair(label,raw,kind='valid'):
        p=subprocess.run([sys.executable,'-I','-B',str(ROOT/'portable_lattice/l06/missingness.py')],cwd=ROOT,input=raw,capture_output=True,timeout=40)
        j=subprocess.run(['node',str(HERE/'cli.mjs')],cwd=ROOT,input=raw,capture_output=True,timeout=40)
        digest=None;actual=None
        if kind=='valid':
            assert p.returncode==j.returncode==0 and p.stderr==j.stderr==b'',(label,p.stderr,j.stderr)
            actual=json.loads(j.stdout);assert enc(actual)==enc(json.loads(p.stdout)),label
            counts['independent_pair_matrices']+=oracle(json.loads(raw),actual);counts['oracle_cases']+=1;digest=sha(enc(actual))
        elif kind=='refused':
            assert p.returncode==j.returncode==2 and not p.stdout and not j.stdout and p.stderr.startswith(b'L06 input error: ') and json.loads(j.stderr)['error']['code']=='INVALID_INPUT',(label,p,j)
        elif kind=='restricted':
            assert p.returncode==0 and j.returncode==2 and not p.stderr and not j.stdout and json.loads(j.stderr)['error']['code']=='INVALID_INPUT',(label,p,j)
        else:raise AssertionError(kind)
        counts[kind]+=1;cases.append(dict(case=label,kind=kind,request_sha256=sha(raw),canonical_output_sha256=digest,producer_exit=p.returncode,node_exit=j.returncode,producer_stdout_sha256=sha(p.stdout),node_stdout_sha256=sha(j.stdout),producer_stderr_sha256=sha(p.stderr),node_stderr_sha256=sha(j.stderr)))
        return actual
    cols=['a','b','c']
    def parity_rows(parity):return [{c:0 for j,c in enumerate(cols) if i&(1<<j)} for i in range(8) if i.bit_count()%2==parity]
    even=pair('higher-order-even',enc(dict(columns=cols,rows=parity_rows(0))))
    odd=pair('higher-order-odd',enc(dict(columns=cols,rows=parity_rows(1))))
    assert even['column_counts']==odd['column_counts'] and even['pairs']==odd['pairs'] and even['patterns']!=odd['patterns'];counts['higher_order_witness']=1
    fixed=[
        ('fixture',json.loads((HERE/'example.json').read_bytes())),
        ('empty',dict(columns=['b','a'],rows=[])),
        ('explicit absent/null',dict(columns=['b','a'],rows=[{},dict(a=None),dict(b=None),dict(a=False,b=0)])),
        ('empty key',dict(columns=['','__proto__','constructor'],rows=[{'':None,'__proto__':1,'constructor':False}])),
        ('max rows and columns',dict(columns=[str(i) for i in range(32)],rows=[{str(j):None if (i+j)%3==0 else 1 for j in range(32) if (i+j)%2} for i in range(1000)])),
        ('max fields',dict(columns=['0'],rows=[{str(i):i for i in range(128)}])),
        ('max multibyte',dict(columns=['é'*64],rows=[{'é'*64:'é'*2048}])),
        ('safe integer extremes',dict(columns=['a'],rows=[{'a':2**53-1},{'a':-(2**53-1)}])),
        ('unselected scalar validation',dict(columns=['a'],rows=[{'a':1,'z':'𐀀','other':False}]))]
    for label,q in fixed:pair(label,enc(q))
    pair('integer negative zero',b'{"columns":["a"],"rows":[{"a":-0}]}')
    raw=enc(dict(columns=['a'],rows=[{'a':1}]))
    pair('max raw bytes',raw+b' '*(1048576-len(raw)))
    names=['x','y','z','é','𐀀','\ue000','__proto__','']
    for i in range(120):
        cols=rng.sample(names,rng.randint(1,len(names)));rows=[]
        for _ in range(rng.randrange(0,25)):
            row={k:rng.choice([None,False,True,0,1,'','μ']) for k in names if rng.random()<.65};rows.append(row)
        q=dict(columns=cols,rows=rows);r=pair(f'generated-{i:03}',enc(q))
        if i<30:
            rng.shuffle(rows);assert pair(f'permutation-{i:03}',enc(q))==r;counts['permutations']+=1
    invalid=[b'{}',b'[]',b'{"columns":[],"columns":[]}',b'\xff',b' '*1048577,
        enc(dict(columns=[],rows=[])),enc(dict(columns=['x','x'],rows=[])),enc(dict(columns=[str(i) for i in range(33)],rows=[])),
        enc(dict(columns=['x'],rows=[{}]*1001)),enc(dict(columns=['x'],rows=[{str(i):0 for i in range(129)}])),
        enc(dict(columns=['x'],rows=[{str(i):0 for i in range(128)}])),
        enc(dict(columns=['é'*65],rows=[])),enc(dict(columns=['x'],rows=[{'é'*65:0}])),
        enc(dict(columns=['x'],rows=[{'x':'é'*2049}])),enc(dict(columns=['x'],rows=[{'y':'\ud800'}])),
        enc(dict(columns=['x'],rows=[{'y':[]}])) ,enc(dict(columns=['x'],rows=[{'x':{}}])),
        enc(dict(columns=['x'],rows=[{'x':2**53}])),enc(dict(columns=['x'],rows=[None])),
        enc(dict(columns=['x'],rows={})),enc(dict(columns=['x'],rows=[],extra=1)),
        b'{"columns":["x"],"rows":[{"x":NaN}]}',b'{"columns":["x"],"rows":[{"x":1e999}]}',
        b'{"columns":["x"],"rows":[{"x":0,"x":1}]}',
        enc(dict(columns=['x'],rows=[{'x':'a'*4096}]*300))]
    for i,raw in enumerate(invalid):pair(f'refused-{i:03}',raw,'refused')
    for i,raw in enumerate([b'{"columns":["x"],"rows":[{"x":1.0}]}',b'{"columns":["x"],"rows":[{"x":1e0}]}',b'{"columns":["x"],"rows":[{"x":-0.0}]}',b'{"columns":["x"],"rows":[{"unused":2.5}]}']):pair(f'restricted-{i}',raw,'restricted')
    return dict(schema='pocket.lattice.l06.js_cooccurrence_parity.v1',counts=dict(counts),case_count=len(cases),cases=cases)
if __name__=='__main__':sys.stdout.buffer.write(enc(run())+b'\n')
