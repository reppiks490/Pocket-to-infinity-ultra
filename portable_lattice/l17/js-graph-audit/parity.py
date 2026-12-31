"""Fixed Python/Node graph audit replay and independent graph oracle."""
import collections,hashlib,heapq,json,pathlib,random,subprocess,sys
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PIN='ae966054e98e7fceaee2b89630af0ea2c84164eec0397fdefc7c7ad7778289a6'
def enc(x,ascii=True):return json.dumps(x,sort_keys=True,ensure_ascii=ascii,allow_nan=False,separators=(',',':')).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def d(id,kind='external'):return dict(dataset_id=id,kind=kind,sha256='a'*64)
def s(id,inputs,outputs):return dict(step_id=id,inputs=inputs,outputs=outputs)
def q(ds,ss):return dict(datasets=ds,steps=ss)
def oracle(q,r):
    ds={d['dataset_id']:d['kind'] for d in q['datasets']};ss={s['step_id']:s for s in q['steps']};nodes={('dataset',x) for x in ds}|{('step',x) for x in ss}
    edges=set();missing=[];prod=collections.defaultdict(list)
    for st in sorted(ss):
        for role in ('input','output'):
            for x in sorted(ss[st][role+'s']):
                if x not in ds:missing.append(dict(step_id=st,role=role,dataset_id=x));continue
                if role=='input':edges.add((('dataset',x),('step',st)))
                else:edges.add((('step',st),('dataset',x)));prod[x].append(st)
    assert r['missing_references']==missing
    multiple=[dict(dataset_id=x,step_ids=prod[x]) for x in sorted(ds) if len(prod[x])>1]
    external=[dict(dataset_id=x,step_ids=prod[x]) for x in sorted(ds) if ds[x]=='external' and prod[x]]
    undeclared=[x for x in sorted(ds) if ds[x]=='generated' and not prod[x]]
    assert r['multiple_producers']==multiple and r['external_producer_violations']==external and r['undeclared_producer_dataset_ids']==undeclared
    dc=sorted(q['datasets'],key=lambda d:d['dataset_id']);sc=[dict(step_id=x,inputs=sorted(ss[x]['inputs']),outputs=sorted(ss[x]['outputs'])) for x in sorted(ss)]
    assert r['dataset_claims']==dc and r['step_claims']==sc
    assert r['claims_sha256']==sha(b'pocket-lattice-l17-claims-v1\0'+enc(dict(datasets=dc,steps=sc),False))
    c=r['counts'];assert c['declared_edges']==len(edges)+len(missing) and c['known_edges']==len(edges) and c['missing_edges']==len(missing)
    assert c['datasets']==len(ds) and c['steps']==len(ss) and c['external_datasets']==sum(k=='external' for k in ds.values()) and c['generated_datasets']==sum(k=='generated' for k in ds.values())
    assert c['multiple_producer_datasets']==len(multiple) and c['external_producer_datasets']==len(external) and c['undeclared_producer_datasets']==len(undeclared)
    def node(x):return (x['type'],x['id'])
    reported_components=[];witness_edges=0
    for comp in r['cycle_components']:
        group={node(x) for x in comp['nodes']};w=[node(x) for x in comp['witness']]
        assert group<=nodes and len(group)==len(comp['nodes']) and w[0]==w[-1] and len(w)>1 and set(w)<=group
        assert all(pair in edges for pair in zip(w,w[1:]));witness_edges+=len(w)-1;reported_components.append(group)
    assert c['cyclic_components']==len(reported_components) and c['cycle_witness_edges']==witness_edges
    # Independent small graph reachability via repeated edge relaxation, not Kosaraju.
    small=len(nodes)<=40
    if small:
        reach={u:{v for a,v in edges if a==u} for u in nodes}
        for k in nodes:
            for u in nodes:
                if k in reach[u]:reach[u]|=reach[k]
        expected=set()
        for u in nodes:
            if u in reach[u]:expected.add(frozenset(v for v in reach[u] if u in reach[v]))
        assert expected=={frozenset(g) for g in reported_components}
    assert r['valid']==not_any(missing,multiple,external,undeclared,reported_components)
    if r['valid']:
        order=[node(x) for x in r['topological_order']];assert len(order)==len(nodes) and set(order)==nodes
        rank={u:i for i,u in enumerate(order)};assert all(rank[a]<rank[b] for a,b in edges)
        # Independent lex minimal ready-set checked using predecessor sets.
        pred={u:set() for u in nodes};succ=collections.defaultdict(list)
        for a,b in edges:pred[b].add(a);succ[a].append(b)
        ready=[u for u in nodes if not pred[u]];heapq.heapify(ready)
        for u in order:
            assert heapq.heappop(ready)==u
            for v in succ[u]:
                pred[v].remove(u)
                if not pred[v]:heapq.heappush(ready,v)
        assert not ready and r['step_order']==[x[1] for x in order if x[0]=='step']
    else:assert r['topological_order'] is None and r['step_order'] is None
    return small,witness_edges
def not_any(*xs):return not any(xs)
def run():
    assert sha((ROOT/'portable_lattice/l17/provenance_dag.py').read_bytes())==PIN
    rng=random.Random(20270106);counts=collections.Counter();cases=[]
    def pair(label,raw,good=True):
        p=subprocess.run([sys.executable,'-I','-B',str(ROOT/'portable_lattice/l17/provenance_dag.py')],cwd=ROOT,input=raw,capture_output=True,timeout=40)
        j=subprocess.run(['node',str(HERE/'cli.mjs')],cwd=ROOT,input=raw,capture_output=True,timeout=40)
        digest=None;actual=None
        if good:
            assert p.returncode==j.returncode==0 and p.stderr==j.stderr==b'',(label,p.stderr,j.stderr)
            actual=json.loads(j.stdout);assert enc(actual)==enc(json.loads(p.stdout)),label
            small,w=oracle(json.loads(raw),actual);counts['oracle_cases']+=1;counts['small_scc_oracle']+=int(small);counts['checked_witness_edges']+=w;digest=sha(enc(actual));counts['valid_graphs']+=actual['valid']
        else:
            assert p.returncode==j.returncode==2 and p.stdout==j.stdout==b'' and json.loads(p.stderr)==json.loads(j.stderr),(label,p,j)
        counts['accepted' if good else 'refused']+=1
        cases.append(dict(case=label,request_sha256=sha(raw),canonical_output_sha256=digest,producer_exit=p.returncode,node_exit=j.returncode,producer_stdout_sha256=sha(p.stdout),node_stdout_sha256=sha(j.stdout),producer_stderr_sha256=sha(p.stderr),node_stderr_sha256=sha(j.stderr)))
        return actual
    fixed=[
      ('fixture',json.loads((HERE/'example.json').read_bytes())),
      ('empty',q([],[])),
      ('typed same literal',q([d('a'),d('b','generated')],[s('a',['a'],['b'])])),
      ('self cycle',q([d('a','generated')],[s('x',['a'],['a'])])),
      ('two SCCs',q([d('a','generated'),d('b','generated')],[s('x',['a'],['a']),s('y',['b'],['b'])])),
      ('complex SCC',q([d(x,'generated') for x in 'abc'],[s('x',['a','b'],['c']),s('y',['c'],['a','b'])])),
      ('all violations',q([d('a'),d('b','generated')],[s('x',['missing'],['a']),s('y',[],['a'])])),
      ('Unicode names',q([d('𐀀'),d('\ue000'),d('a\u0000b','generated')],[s('__proto__',['𐀀','\ue000'],['a\u0000b'])])),
      ('max codepoint ID',q([d('𐀀'*256)],[])),
      ('max typed nodes',q([d('d'+str(i)) for i in range(10000)],[s('s'+str(i),[],[]) for i in range(10000)])),
      ('max edges and reference role',q([d(str(i)) for i in range(256)],[s('s'+str(i),[str(j) for j in range(256 if i==0 else 248 if i==1 else 250)],[]) for i in range(200)])),
      ('long cycle',q([d('d'+str(i),'generated') for i in range(1500)],[s('s'+str(i),['d'+str(i)],['d'+str((i+1)%1500)]) for i in range(1500)])),
    ]
    # adjust exact 50k edges; first 256 (+6), second 244 (-6)
    fixed[-2][1]['steps'][1]['inputs']=[str(j) for j in range(244)]
    for label,req in fixed:pair(label,enc(req))
    raw=enc(q([],[]));pair('exact byte cap',raw+b' '*(4194304-len(raw)))
    pool=['a','b','c','é','𐀀','\ue000','__proto__']
    for i in range(120):
        ds=rng.sample(pool,rng.randrange(0,7));ss=rng.sample(pool,rng.randrange(0,7));allids=ds+['missing'];req=q([d(x,rng.choice(['external','generated'])) for x in ds],[s(x,rng.sample(allids,rng.randrange(len(allids)+1)),rng.sample(allids,rng.randrange(len(allids)+1))) for x in ss])
        r=pair(f'generated-{i:03}',enc(req))
        if i<30:
            rng.shuffle(req['datasets']);rng.shuffle(req['steps'])
            for st in req['steps']:rng.shuffle(st['inputs']);rng.shuffle(st['outputs'])
            assert pair(f'permutation-{i:03}',enc(req))==r;counts['permutations']+=1
    for i in range(40):
        ds=[d('root'+str(j)) for j in range(rng.randrange(1,5))];steps=[]
        for k in range(rng.randrange(1,10)):
            available=[x['dataset_id'] for x in ds];outputs=['g'+str(k)+'_'+str(j) for j in range(rng.randrange(1,4))]
            steps.append(s(rng.choice(['s','𐀀','\ue000'])+str(k),rng.sample(available,rng.randrange(min(5,len(available))+1)),outputs))
            ds.extend(d(x,'generated') for x in outputs)
        rng.shuffle(ds);rng.shuffle(steps);rq=q(ds,steps)
        rr=pair(f'valid-dag-{i:03}',enc(rq));assert rr['valid']
    invalid=[b'{}',b'[]',b'{"datasets":[],"datasets":[]}',b'\xff',b' '*4194305,b'{"datasets":[],"steps":NaN}',b'{"datasets":[],"steps":1}',b'{"datasets":[],"steps":1e0}',b'{"datasets":[],"steps":[}']
    for req in [q([d('a'),d('a')],[]),q([], [s('a',[],[]),s('a',[],[])]),q([], [s('a',['x','x'],[])]),q([d(' ')],[]),q([d('\ud800')],[]),q([d('𐀀'*257)],[]),q([dict(d('a'),sha256='A'*64)],[]),q([dict(d('a'),sha256='a'*64+'\n')],[]),q([d('a','wrong')],[]),q([dict(d('a'),extra=False)],[]),q([], [s('a',[str(i) for i in range(257)],[])]),q([d(str(i)) for i in range(10001)],[]),q([], [s(str(i),[],[]) for i in range(10001)]),q([], [s(str(i),[str(j) for j in range(250 if i<200 else 1)],[]) for i in range(201)]),dict(q([],[]),extra=True)]:invalid.append(enc(req))
    for i,raw in enumerate(invalid):pair(f'refused-{i:03}',raw,False)
    return dict(schema='pocket.lattice.l17.js_graph_audit_parity.v1',counts=dict(counts),case_count=len(cases),cases=cases)
if __name__=='__main__':sys.stdout.buffer.write(enc(run())+b'\n')
