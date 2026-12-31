import copy,hashlib,itertools,json,random,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
CLI=Path(__file__).with_name('shortest_redundancy.py')
A=ROOT/'portable_lattice/l17/graph-delta/graph_delta.py'
B=ROOT/'portable_lattice/l17/descendant-delta/descendant_delta.py'
def cj(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)
def sha(v):return hashlib.sha256(cj(v).encode('ascii')).hexdigest()
def run(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else cj(q).encode('ascii'),capture_output=True,timeout=60)
def get(p,q):
    r=run(p,q);assert r.returncode==0 and not r.stderr,(r.returncode,r.stderr);return json.loads(r.stdout)
def node(t,i):return dict(type=t,id=i)
def key(n):return n['type'],n['id']
def ds(i,k='generated'):return dict(dataset_id=i,kind=k,sha256=hashlib.sha256(i.encode()).hexdigest())
def st(i,ins,outs):return dict(step_id=i,inputs=ins,outputs=outs)
def graph(multi=False):
    return dict(datasets=[ds('x','external'),ds('A'),ds('B'),ds('T')],steps=[st('p',['x'],['A','B']),st('q',['A','B'] if multi else ['A'],['T'])])
def pair(p,t,k='dataset'):return dict(producer_id=p,target=node(k,t))
def bind(b,a,pairs,invalid=False):
    q=dict(before=b,after=a,pairs=pairs)
    ids=sorted({x['producer_id'] for x in pairs});ts=[node(*t) for t in sorted({key(x['target']) for x in pairs})]
    q['descendant_receipt_sha256']='0'*64 if invalid else sha(get(B,dict(before=b,after=a,changed_producer_ids=ids)))
    q['ancestry_receipt_sha256']='0'*64 if invalid else sha(get(A,dict(before=b,after=a,targets=ts)))
    return q
def oracle(g,p):
    u=('step',p['producer_id']);v=key(p['target']);adj={('dataset',x['dataset_id']):[] for x in g['datasets']}
    adj.update({('step',s['step_id']):[] for s in g['steps']})
    for x in g['steps']:
        n=('step',x['step_id'])
        for i in x['inputs']:adj[('dataset',i)].append(n)
        for j in x['outputs']:adj[n].append(('dataset',j))
    if u not in adj or v not in adj:
        return ('both_absent' if u not in adj and v not in adj else 'producer_absent' if u not in adj else 'target_absent'),None,[],{},{}
    paths=[]
    def visit(path):
        if path[-1]==v:paths.append(path);return
        for j in adj[path[-1]]:
            if j not in path:visit(path+[j])
    visit([u])
    if not paths:return 'unreachable',None,[],{},{}
    d=min(map(len,paths))-1;short=[p for p in paths if len(p)==d+1]
    ns={k:sum(k in p for p in short) for k in set().union(*(set(p) for p in short))}
    es={k:sum(k in list(zip(p,p[1:])) for p in short) for k in set().union(*(set(zip(p,p[1:])) for p in short))}
    return 'reachable',d,short,ns,es
class Shortest(unittest.TestCase):
    def check(self,q):
        p=run(CLI,q);self.assertEqual((p.returncode,p.stderr),(0,b''),p.stderr);self.assertTrue(p.stdout,'missing shortest multiplicity receipt')
        r=json.loads(p.stdout);self.assertEqual(r['descendant_receipt_sha256'],q['descendant_receipt_sha256']);self.assertEqual(r['ancestry_receipt_sha256'],q['ancestry_receipt_sha256'])
        for x in r['pairs']:
            pp=dict(producer_id=x['producer_id'],target=x['target'])
            for side in ('before','after'):
                status,d,paths,ns,es=oracle(q[side],pp);v=x[side]
                self.assertEqual((v['status'],v['distance_edges'],v['shortest_path_count']),(status,d,str(len(paths))))
                self.assertEqual({key(y['node']):int(y['path_count']) for y in v['nodes']},ns)
                self.assertEqual({(key(y['from']),key(y['to'])):int(y['path_count']) for y in v['edges']},es)
                self.assertEqual({key(y['node']) for y in v['nodes'] if y['mandatory']},{k for k,n in ns.items() if n==len(paths)})
                self.assertEqual({(key(y['from']),key(y['to'])) for y in v['edges'] if y['mandatory']},{k for k,n in es.items() if n==len(paths)})
            self.assertEqual(x['shortest_path_count_delta'],str(int(x['after']['shortest_path_count'])-int(x['before']['shortest_path_count'])))
        return r
    def bad(self,q,code='INVALID_INPUT'):
        p=run(CLI,q);self.assertEqual(p.returncode,2,p.stderr);self.assertFalse(p.stdout);self.assertEqual(json.loads(p.stderr)['error'],code)
    def test_same_forward_witness_alternate_path(self):
        x=self.check(bind(graph(),graph(True),[pair('p','T')]))['pairs'][0]
        self.assertTrue(x['forward_witness_unchanged']);self.assertEqual(x['shortest_path_count_delta'],'1')
        self.assertEqual(x['mandatory_nodes_removed'],[node('dataset','A')]);self.assertEqual(x['distance_delta_edges'],0)
    def test_unreachable_and_absent(self):
        a=graph();a['datasets'].append(ds('z','external'))
        x=self.check(bind(graph(),a,[pair('p','z'),pair('q','A'),pair('p','x')]))
        self.assertTrue(any(p['before']['status']=='target_absent' for p in x['pairs']))
    def test_typed_same_id(self):
        g=graph();g['datasets'].append(ds('p','external'));self.check(bind(g,g,[pair('p','p'),pair('p','q','step')]))
    def test_removed_and_shortened(self):
        a=graph(True);a['steps'][1]['inputs']=['B'];self.check(bind(graph(True),a,[pair('p','T'),pair('q','T')]))
    def test_producer_absent(self):
        b=graph();a=dict(datasets=[ds('T','external')],steps=[])
        self.check(bind(b,a,[pair('p','T')]))
    def test_invalid_graph(self):
        g=graph();g['steps'][0]['inputs']=['T'];self.bad(bind(g,graph(),[pair('p','T')],True),'INVALID_GRAPH')
    def test_stale_and_invalid_pairs(self):
        q=bind(graph(),graph(True),[pair('p','T')])
        for k in ('descendant_receipt_sha256','ancestry_receipt_sha256'):
            x=copy.deepcopy(q);x[k]='0'*64;self.bad(x)
        for pairs in ([],[pair('p','T')]*2,[pair('p','T')]*9,[pair('p','p','step')],[pair('unknown','T')],[pair('p','unknown')]):
            x=copy.deepcopy(q);x['pairs']=pairs;self.bad(x)
    def test_exact_node_cap(self):
        g=dict(datasets=[ds('x','external')]+[ds('d'+str(i)) for i in range(31)],steps=[st('p'+str(i),['x' if i==0 else 'd'+str(i-1)],['d'+str(i)]) for i in range(31)])
        g['datasets'].append(ds('extra','external'));self.check(bind(g,g,[pair('p0','d30')]))
        g['datasets'].append(ds('too-many','external'));self.bad(bind(g,g,[pair('p0','d30')],True))
    def test_exact_edge_cap(self):
        g=dict(datasets=[ds('x'+str(i),'external') for i in range(8)],steps=[st('p'+str(i),['x'+str(j) for j in range(8)],[]) for i in range(16)])
        self.check(bind(g,g,[pair('p0','p1','step')]))
        g['datasets'].append(ds('out'));g['steps'][0]['outputs'].append('out');self.bad(bind(g,g,[pair('p0','p1','step')],True))
    def test_longer_alternative_not_shortest(self):
        g=graph();g['datasets'].append(ds('Z'));g['steps'].append(st('r',['B'],['Z']));g['steps'][1]['inputs'].append('Z')
        r=self.check(bind(graph(),g,[pair('p','T')]))['pairs'][0];self.assertEqual(r['after']['shortest_path_count'],'1');self.assertTrue(any(x['node']==node('dataset','A') and x['mandatory'] for x in r['after']['nodes']))
    def test_wire(self):
        q=cj(bind(graph(),graph(True),[pair('p','T')])).encode();self.assertEqual(run(CLI,q+b' '*(524288-len(q))).returncode,0);self.bad(q+b' '*(524289-len(q)))
        for q in (b'[]',b'\xff',b'{"x":1,"x":2}',b'{"x":NaN}'):self.bad(q)
    def test_seeded_path_enumeration(self):
        rng=random.Random(20261231)
        def g():
            datasets=[ds('x','external')];steps=[]
            for i in range(6):
                ins=[x['dataset_id'] for x in datasets if rng.random()<0.5];d='d'+str(i);steps.append(st('p'+str(i),ins,[d]));datasets.append(ds(d))
            return dict(datasets=datasets,steps=steps)
        for _ in range(24):self.check(bind(g(),g(),[pair('p0','d5'),pair('p1','p5','step')]))
    def test_dependency_guard(self):
        with tempfile.TemporaryDirectory(prefix='l17c-test-') as d:
            t=Path(d)
            for p in (CLI,A,B,ROOT/'portable_lattice/l17/provenance_dag.py'):
                out=t/p.relative_to(ROOT);out.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,out)
            marker=t/'marker';p=t/B.relative_to(ROOT);p.write_bytes(p.read_bytes()+('\nfrom pathlib import Path\nPath('+repr(str(marker))+').touch()\n').encode())
            x=run(t/CLI.relative_to(ROOT),bind(graph(),graph(True),[pair('p','T')]));self.assertEqual(x.returncode,2);self.assertFalse(x.stdout);self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
