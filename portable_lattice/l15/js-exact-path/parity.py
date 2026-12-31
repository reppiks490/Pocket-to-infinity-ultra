"""Fixed actual Python/Node exact path shape reports and independent per-document map oracle."""
import collections,hashlib,json,pathlib,random,subprocess,sys
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PIN='04ce1ba4d5ec6043aa5c82aa81e2fced4d2171c93873438e58ebe828b9dd125d'
EMPTY='uncomparable_empty_dataset'
def enc(x,ascii=True):return json.dumps(x,sort_keys=True,ensure_ascii=ascii,allow_nan=False,separators=(',',':')).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def q(b,a,m='value'):return dict(before=b,after=a,mode=m)
def extract(v):
    out={};stack=[((),v)]
    names={type(None):'null',bool:'boolean',int:'integer',float:'real',str:'string',list:'array',dict:'object'}
    while stack:
        p,x=stack.pop();k=names[type(x)]
        out[p]=(k,k=='object' and not x,k=='array' and not x)
        if isinstance(x,dict):stack.extend((p+(('key',key),),v) for key,v in x.items())
        if isinstance(x,list):stack.extend((p+(('index',i),),v) for i,v in enumerate(x))
    return out
def oracle(q,r):
    docs=[[q[k]] if q['mode']=='value' else q[k] for k in ['before','after']]
    maps=[[extract(v) for v in side] for side in docs];bn,an=map(len,docs);comparable=bool(bn and an)
    paths={()}|{p for side in maps for m in side for p in m}
    def snap(ms,p):
        values=[m[p] for m in ms if p in m]
        return dict(present=len(values),absent=len(ms)-len(values),types=dict(collections.Counter(x[0] for x in values)),empty_objects=sum(x[1] for x in values),empty_arrays=sum(x[2] for x in values))
    def rate(b,a):
        if not comparable:return EMPTY
        from fractions import Fraction
        d=Fraction(a,an)-Fraction(b,bn)
        return 'increased' if d>0 else 'decreased' if d<0 else 'unchanged'
    expected=[]
    for p in sorted(paths):
        b,a=[snap(ms,p) for ms in maps]
        presence=EMPTY if not comparable else 'introduced' if not b['present'] else 'removed' if not a['present'] else 'observed_on_both_sides'
        expected.append(dict(path=[{k:v} for k,v in p],before=b,after=a,presence_change=presence,types_added=sorted(a['types'].keys()-b['types'].keys()) if comparable else [],types_removed=sorted(b['types'].keys()-a['types'].keys()) if comparable else [],absent_rate_change=rate(b['absent'],a['absent']),null_rate_change=rate(b['types'].get('null',0),a['types'].get('null',0))))
    assert r==dict(schema='pocket.lattice.l15.nested_json_shape.v1',observation_only=True,mode=q['mode'],documents_before=bn,documents_after=an,nodes_before=sum(map(len,maps[0])),nodes_after=sum(map(len,maps[1])),comparison_available=comparable,paths=expected)
    return len(paths)
def run():
    assert sha((ROOT/'portable_lattice/l15/nested_shape.py').read_bytes())==PIN
    counts=collections.Counter();cases=[];rng=random.Random(20270108)
    def pair(label,raw,good=True):
        p=subprocess.run([sys.executable,'-I','-B',str(ROOT/'portable_lattice/l15/nested_shape.py')],cwd=ROOT,input=raw,capture_output=True,timeout=40)
        j=subprocess.run(['node',str(HERE/'cli.mjs')],cwd=ROOT,input=raw,capture_output=True,timeout=40)
        digest=None;actual=None
        if good:
            assert p.returncode==j.returncode==0 and p.stderr==j.stderr==b'',(label,p.stderr,j.stderr)
            actual=json.loads(j.stdout);assert enc(actual)==enc(json.loads(p.stdout)),label
            counts['independent_path_reports']+=oracle(json.loads(raw),actual);counts['oracle_cases']+=1;digest=sha(enc(actual));counts['accepted']+=1
        else:
            assert p.returncode==j.returncode==2 and not p.stdout and not j.stdout and p.stderr.startswith(b'L15 input error: ') and json.loads(j.stderr)['error']['code']=='INVALID_INPUT',(label,p,j);counts['refused']+=1
        cases.append(dict(case=label,request_sha256=sha(raw),canonical_output_sha256=digest,producer_exit=p.returncode,node_exit=j.returncode,producer_stdout_sha256=sha(p.stdout),node_stdout_sha256=sha(j.stdout),producer_stderr_sha256=sha(p.stderr),node_stderr_sha256=sha(j.stderr)))
        return actual
    def nested(v,depth,key='k'):
        for _ in range(depth):v={key:v}
        return v
    fixed=[
        ('fixture',json.loads((HERE/'example.json').read_bytes())),
        ('empty documents',q([],[],'documents')),
        ('one empty side',q([],[None,{},[]],'documents')),
        ('typed index/key dotted',q([[1],{'0':1},{'a.b':None},{'a':{'b':'secret'}}],[[1.0],{'0':0.0},{'a.b':{}},{'a':{'b':None}}],'documents')),
        ('Unicode key sort',q({'𐀀':1,'\ue000':{},'__proto__':None,'0':[],'x\u0000y':True},[1,None,{}])),
        ('max depth',q(nested(0,24),None)),
        ('max array',q([0]*1000,[None]*1000)),
        ('max object',q({str(i):None for i in range(128)},{})),
        ('max UTF8 payload text/key',q({'é'*64:'é'*2048},{})),
        ('max nodes and docs',q([{str(i):i for i in range(9)}]*1000,[{str(i):i for i in range(9)}]*1000,'documents')),
        ('max distinct paths',q({**{'a'+str(i):[0]*1000 for i in range(4)},'a4':[0]*90},None)),
        ('near path byte limit',q(nested([0]*400,16,'k'*128),None)),
        ('exact integer extremes',q([2**53-1,-(2**53-1),True],[1.0,0.0,-0.0])),
    ]
    for label,req in fixed:pair(label,enc(req))
    for label,raw in [
        ('numeric lexemes',b'{"before":[1,1.0,-0,-0.0,1e0,1e-999,1e308],"after":[0,0.0],"mode":"documents"}'),
        ('very long finite real',b'{"before":1.'+b'0'*10000+b',"after":2,"mode":"value"}')]:
        pair(label,raw)
    raw=enc(q(1,None));pair('exact byte cap',raw+b' '*(1048576-len(raw)))
    keys=['a','a.b','0','𐀀','\ue000','__proto__','']
    leaves=[True,False,None,0,1,-1,0.0,1.0,-0.0,1e-200,'secret','μ','']
    def value(depth):
        if depth>=3 or rng.random()<.45:return rng.choice(leaves)
        if rng.random()<.5:return [value(depth+1) for _ in range(rng.randrange(5))]
        return {k:value(depth+1) for k in rng.sample(keys,rng.randrange(5))}
    for i in range(120):
        m=rng.choice(['value','documents'])
        req=q(value(0),value(0),m) if m=='value' else q([value(0) for _ in range(rng.randrange(6))],[value(0) for _ in range(rng.randrange(6))],m)
        r=pair(f'generated-{i:03}',enc(req))
        if i<30 and m=='documents':
            rng.shuffle(req['before']);rng.shuffle(req['after']);assert pair(f'permutation-{i:03}',enc(req))==r;counts['permutations']+=1
    bad=[b'{}',b'[]',b'{"before":1,"before":2,"after":0,"mode":"value"}',b'\xff',b' '*1048577,b'{"before":NaN,"after":0,"mode":"value"}',b'{"before":1e999,"after":0,"mode":"value"}',enc(q(2**53,0)),enc(q('\ud800',0)),enc(q({'\ud800':0},0)),enc(q(nested(0,25),None)),enc(q([0]*1001,None)),enc(q({str(i):0 for i in range(129)},None)),enc(q({'é'*65:0},None)),enc(q('é'*2049,None)),enc(q([None]*1001,[],'documents')),enc(q(1,[],'documents')),enc(q([],[],'other')),enc(dict(q(1,2),extra=True)),enc(q([{str(i):i for i in range(9)}]*1000,[{str(i):i for i in range(10)}]*1000,'documents')),enc(q({**{'a'+str(i):[0]*1000 for i in range(4)},'a4':[0]*91},None)),enc(q(nested([0]*500,16,'k'*128),None))]
    for i,raw in enumerate(bad):pair(f'refused-{i:03}',raw,False)
    return dict(schema='pocket.lattice.l15.js_exact_path_parity.v1',counts=dict(counts),case_count=len(cases),cases=cases)
if __name__=='__main__':sys.stdout.buffer.write(enc(run())+b'\n')
