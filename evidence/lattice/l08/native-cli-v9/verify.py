"""Fixed paired native v9 category audit qualification, synthetic data only."""
import collections,hashlib,json,pathlib,random,subprocess,sys
HERE=pathlib.Path(__file__).resolve().parent
NATIVE=HERE/'reviewed-native'/'native_data.py'
ORIGINAL=HERE/'reviewed-original'/'crosswalk.py'
def canonical(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':')).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def verify_pins():
    pins=json.loads((HERE/'source-pins.json').read_bytes())
    assert set(pins)=={p.name for p in (HERE/'reviewed-native').iterdir() if p.is_file()}
    for k,v in pins.items():
        b=(HERE/'reviewed-native'/k).read_bytes()
        assert len(b)==v['bytes'] and sha(b)==v['sha256']
        assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==v['git_blob']
    ob=ORIGINAL.read_bytes();assert hashlib.sha1(b'blob '+str(len(ob)).encode()+b'\0'+ob).hexdigest()=='a056da58b33ca8ba78f856244b30877be5b51a52'
    assert ob==(HERE/'reviewed-native'/'crosswalk.py').read_bytes()
    assert sha(ORIGINAL.read_bytes())=='c59e0b6c08d0a091e56973577ba83f6c73815799a64ab385aa1d91d557259bee'
def typed(v):
    name={bool:'boolean',int:'integer',float:'real',str:'string'}[type(v)]
    return name,0.0 if type(v) is float and v==0 else v
def project(v):return [x[1] for x in sorted(v)]
def request(source,target,edges,selected='now',mode='one_to_one'):
    return dict(source_vocab=source,target_vocab=target,selected_version=selected,cardinality=mode,edges=[dict(source=s,target=t,version=v) for s,t,v in edges])
def oracle(q,r):
    # Brute sets per version, retaining multiplicities and explicit selected scope.
    S={typed(x) for x in q['source_vocab']};T={typed(x) for x in q['target_vocab']}
    versions={e['version'] for e in q['edges']}|{q['selected_version']}
    outputs={q['selected_version']:r['selected'],**{v['version']:v['audit'] for v in r['other_versions']}}
    assert set(outputs)==versions
    maps={}
    for v in versions:
        edges=[(typed(e['source']),typed(e['target'])) for e in q['edges'] if e['version']==v]
        freq=collections.Counter(edges)
        F={s:{t for a,t in edges if a==s and t in T} for s in S}
        R={t:{s for s,b in edges if b==t and s in S} for t in T}
        maps[v]=F
        missing={s for s in S if not F[s]};uncovered={t for t in T if not R[t]}
        dup=[dict(source=a[1],target=b[1],count=c) for (a,b),c in sorted(freq.items()) if c>1]
        unknown=[dict(source=a[1],target=b[1],count=c,unknown_source=a not in S,unknown_target=b not in T) for (a,b),c in sorted(freq.items()) if a not in S or b not in T]
        conflicts=[dict(source=s[1],targets=project(F[s])) for s in sorted(S) if len(F[s])>1]
        violations=[dict(target=t[1],sources=project(R[t])) for t in sorted(T) if len(R[t])>1 and q['cardinality']=='one_to_one']
        expected=dict(counts=dict(edges=len(edges),unique_valid_edges=sum(len(x) for x in F.values()),mapped_sources=sum(bool(x) for x in F.values()),covered_targets=sum(bool(x) for x in R.values())),
          unmapped_sources=project(missing),uncovered_targets=project(uncovered),duplicate_edges=dup,unknown_edges=unknown,conflicting_sources=conflicts,cardinality_violations=violations,valid=not any([missing,uncovered,dup,unknown,conflicts,violations]))
        assert canonical(expected)==canonical(outputs[v])
    selected=q['selected_version'];f=maps[selected];differences=[]
    for v in sorted(versions-{selected}):
        for s in sorted(S):
            g=maps[v]
            if f[s] and g[s] and f[s]!=g[s]:differences.append(dict(version=v,source=s[1],other_targets=project(g[s]),selected_targets=project(f[s])))
    assert canonical(differences)==canonical(r['version_differences'])
    present=any(e['version']==selected for e in q['edges']);assert r['selected_version_present']==present
    assert r['valid']==(present and outputs[selected]['valid'])
def run():
    verify_pins();cases=[];counts=collections.Counter();rng=random.Random(20270101)
    def compare(label,raw,kind='parity'):
        n=subprocess.run([sys.executable,'-I','-B',str(NATIVE),'call','data.category_crosswalk_audit'],input=raw,capture_output=True,timeout=15,cwd=HERE)
        p=subprocess.run([sys.executable,'-I','-B',str(ORIGINAL)],input=raw,capture_output=True,timeout=15,cwd=HERE)
        digest=None
        if kind=='parity':
            assert n.returncode==p.returncode==0 and n.stderr==p.stderr==b'',(label,n.stderr,p.stderr)
            nr,pr=json.loads(n.stdout),json.loads(p.stdout)
            assert canonical(nr)==canonical(pr),label;oracle(json.loads(raw),nr);digest=sha(canonical(nr));counts['oracle']+=1
        elif kind=='both_refuse':
            assert n.returncode!=0 and p.returncode==2 and n.stdout==b'' and n.stderr==b'Local data operation refused\n' and 'error' in json.loads(p.stdout),(label,n,p)
        elif kind=='gateway_refuse':
            assert n.returncode!=0 and p.returncode==0 and n.stdout==b'' and n.stderr==b'Local data operation refused\n' and p.stderr==b'',(label,n,p)
        elif kind=='lexical_difference':
            # Root parser's 620-character numeric lexical cap is absent in the native wrapper.
            assert n.returncode==0 and p.returncode==2 and n.stderr==b'' and json.loads(p.stdout)=={'error':'invalid_number'},(label,n,p)
            nr=json.loads(n.stdout);oracle(json.loads(raw),nr);digest=sha(canonical(nr))
        else:raise AssertionError(kind)
        counts[kind]+=1
        cases.append(dict(case=label,kind=kind,request_sha256=sha(raw),native_exit=n.returncode,producer_exit=p.returncode,canonical_output_sha256=digest,native_stdout_sha256=sha(n.stdout),producer_stdout_sha256=sha(p.stdout),native_stderr_sha256=sha(n.stderr),producer_stderr_sha256=sha(p.stderr)))
        return digest
    fixed=[
      ('empty',request([],[],[])),
      ('selected absent',request(['x'],['y'],[('x','y','old')])),
      ('typed zero and real',request([False,0,0.0,True,1,1.0,'0',''],[False,0,0.0,True,1,1.0,'0',''],[(v,v,'now') for v in [False,0,-0.0,True,1,1.0,'0','']])),
      ('signed zero duplicate edge',request([0.0],[-0.0],[(0.0,-0.0,'now'),(-0.0,0.0,'now')])),
      ('many to one valid',request(['a','b'],['z'],[('a','z','now'),('b','z','now')],mode='many_to_one')),
      ('one to one collision',request(['a','b'],['z'],[('a','z','now'),('b','z','now')])),
      ('unicode version',request(['𐀀','\ue000'],['μ','é'],[('𐀀','μ','now'),('\ue000','é','now'),('𐀀','é','old'),('\ue000','μ','old')])),
      ('unknown both',request([1],[2],[(True,2,'now'),(1,2.0,'now'),('1','2','old')])),
      ('safe integer limits',request([2**53-1,-(2**53-1)],[True,False],[(2**53-1,True,'now'),(-(2**53-1),False,'now')])),
      ('max categories',request(list(range(1000)),list(range(1000)),[(i,i,'now') for i in range(1000)])),
      ('max edges',request([1],[2],[(1,2,'now')]*10000)),
      ('max versions',request([1],[2],[(1,2,'v%02d'%i) for i in range(32)],selected='v00')),
      ('max multibyte label',request(['é'*256],['x'],[('é'*256,'x','now')])),
    ]
    for label,q in fixed:compare(label,canonical(q))
    pool=[False,True,0,1,-1,0.0,1.0,-1.0,'0','1','é','𐀀','']
    for i in range(120):
        S=rng.sample(pool,rng.randrange(0,7));T=rng.sample(pool,rng.randrange(0,7));edges=[]
        for _ in range(rng.randrange(25)):
            a=rng.choice(S+['unknown-source']);b=rng.choice(T+['unknown-target']);v=rng.choice(['now','old','later'])
            if type(a) is float and not a:a=-0.0
            if type(b) is float and not b:b=-0.0
            edges.append((a,b,v))
        q=request(S,T,edges,mode=rng.choice(['one_to_one','many_to_one']));d=compare(f'generated-{i:03}',canonical(q))
        if i<30:
            for k in ['source_vocab','target_vocab','edges']:rng.shuffle(q[k])
            assert compare(f'permutation-{i:03}',canonical(q))==d;counts['permutations']+=1
    invalid=[b'{}',b'[]',b'{"source_vocab":[],"source_vocab":[]}',b'\xff',
        canonical(request([0.0,-0.0],[],[])),canonical(request([1,1],[],[])),canonical(request([None],[],[])),
        canonical(request([[]],[],[])),canonical(request(['\ud800'],[],[])),canonical(request(['é'*257],[],[])),
        canonical(request(list(range(1001)),[],[])),canonical(request([1],[2],[(1,2,'now')]*10001)),
        canonical(request([1],[2],[(1,2,'v%d'%i) for i in range(33)],selected='v0')),
        canonical(request([],[],[],selected=' ')),canonical(request([],[],[],mode='guess')),
        canonical(dict(request([],[],[]),extra=1)),
        b'{"source_vocab":[NaN],"target_vocab":[],"selected_version":"now","cardinality":"one_to_one","edges":[]}',
        b'{"source_vocab":[1e999],"target_vocab":[],"selected_version":"now","cardinality":"one_to_one","edges":[]}',
        canonical(request([1],[2],[(1,2,'é'*257)]))]
    for i,raw in enumerate(invalid):compare(f'refusal-{i:03}',raw,'both_refuse')
    for i,q in enumerate([request([2**53],[],[]),request([],[ -(2**53)],[]),request([1],[2],[(2**53,2,'old')]),request([1],[2],[(1,-(2**53),'now')]),request([2**2000],[1],[(2**2000,1,'now')])]):
        compare(f'gateway-int-{i}',canonical(q),'gateway_refuse')
    raw=canonical(request(['x'],['y'],[('x','y','now')]));compare('gateway-byte-limit',raw+b' '*(1048577-len(raw)),'gateway_refuse')
    # Lexically overlong finite floating token accepted by native but refused by root; record explicitly.
    raw=canonical(request([1.0],[2],[(1.0,2,'now')])).replace(b'1.0',b'1.'+b'0'*621)
    compare('root-float-lexical-cap',raw,'lexical_difference')
    return dict(schema='pocket.lattice.l08.native_cli_v9_continuity.v1',claim_comment_id=8251632304,main='64cee0bbf864a68bc83098841e2e5c7b6b606d55',producer_pr122='5a22008b4802112bad6de4c54625cef4b74d7708',wrapper_blob='be5e9ecabf66bd17cb79a64ff37ee995d3bd85f6',source_pins_sha256=sha((HERE/'source-pins.json').read_bytes()),counts=dict(counts),case_count=len(cases),cases=cases)
if __name__=='__main__':sys.stdout.buffer.write(canonical(run())+b'\n')
