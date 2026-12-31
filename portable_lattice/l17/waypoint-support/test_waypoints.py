import collections,copy,hashlib,json,random,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
CLI=Path(__file__).with_name('waypoint_support.py')
D=ROOT/'portable_lattice/l17/all-path-necessity/all_path.py'
C=ROOT/'portable_lattice/l17/shortest-redundancy/shortest_redundancy.py'
B=ROOT/'portable_lattice/l17/descendant-delta/descendant_delta.py'
A=ROOT/'portable_lattice/l17/graph-delta/graph_delta.py'
R=ROOT/'portable_lattice/l17/provenance_dag.py'
def cj(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)
def sha(v):return hashlib.sha256(cj(v).encode('ascii')).hexdigest()
def run(p,q):return subprocess.run([sys.executable,'-I','-B',str(p)],input=q if isinstance(q,bytes) else cj(q).encode('ascii'),capture_output=True,timeout=60)
def get(p,q):
    x=run(p,q);assert x.returncode==0 and not x.stderr,(x.returncode,x.stderr);return json.loads(x.stdout)
def dataset(n,kind='generated'):return dict(dataset_id=n,kind=kind,sha256=hashlib.sha256(n.encode()).hexdigest())
def step(n,i,o):return dict(step_id=n,inputs=i,outputs=o)
def node(t,i):return dict(type=t,id=i)
def pair(p='p',t='T',kind='dataset'):return dict(producer_id=p,target=node(kind,t))
def graph(d,s):return dict(datasets=[dataset(x) for x in d],steps=s)
def bind(before,after,wp,pairs=None):
    if pairs is None:pairs=[pair()]
    common=dict(before=before,after=after)
    src=sorted({p['producer_id'] for p in pairs});targets=[node(*x) for x in sorted({(p['target']['type'],p['target']['id']) for p in pairs})]
    q=dict(common,pairs=pairs,descendant_receipt_sha256=sha(get(B,dict(common,changed_producer_ids=src))),ancestry_receipt_sha256=sha(get(A,dict(common,targets=targets))))
    d=dict(shortest=q,shortest_sha256=sha(get(C,q)))
    return dict(all_path_request=d,all_path_sha256=sha(get(D,d)),waypoints=[dict(p,nodes=w) for p,w in zip(pairs,wp)])
def sample():
    before=graph(['A','B','T'],[step('p',[],['A','B']),step('q',['A','B'],['T'])])
    after=graph(['A','B','C','T'],[step('p',[],['A','C']),step('r',['A'],['B']),step('q',['B','C'],['T'])])
    return before,after,[[node('dataset','A'),node('dataset','B')]]
def key(n):return n['type'],n['id']
def oracle(g,p,w):
    nodes={('dataset',x['dataset_id']) for x in g['datasets']}|{('step',x['step_id']) for x in g['steps']}
    s=('step',p['producer_id']);t=key(p['target']);lookup={key(x):i for i,x in enumerate(w)}
    adj=collections.defaultdict(list)
    for u in g['steps']:
        v=('step',u['step_id'])
        for a in u['inputs']:adj['dataset',a].append(v)
        for b in u['outputs']:adj[v].append(('dataset',b))
    counts=collections.Counter()
    def walk(path):
        if path[-1]==t:counts[tuple(lookup[x] for x in path if x in lookup)]+=1;return
        for v in adj[path[-1]]:walk(path+[v])
    if s in nodes and t in nodes:walk([s])
    return counts,[key(x) in nodes for x in w]
class Support(unittest.TestCase):
    def check(self,q):
        x=get(CLI,q);self.assertEqual(x['all_path_sha256'],q['all_path_sha256'])
        d=q['all_path_request']['shortest'];wp={(x['producer_id'],key(x['target'])):x for x in q['waypoints']}
        for p in x['pairs']:
            w=wp[p['producer_id'],key(p['target'])]['nodes'];self.assertEqual(p['waypoints_sha256'],sha(w))
            for side in ('before','after'):
                c,present=oracle(d[side],p,w);v=p[side];n=len(w)
                self.assertEqual(v['all_path_count'],str(sum(c.values())))
                self.assertEqual({tuple(z['waypoint_ordinals']):int(z['path_count']) for z in v['visitation_sequences']},c)
                self.assertEqual(v['waypoint_present'],present)
                self.assertEqual(v['waypoint_path_counts'],[str(sum(k for seq,k in c.items() if j in seq)) for j in range(n)])
                self.assertEqual(v['all_waypoints_any_order_count'],str(sum(k for seq,k in c.items() if len(seq)==n)))
                self.assertEqual(v['all_waypoints_caller_order_count'],str(c[tuple(range(n))]))
        self.assertNotIn('paths',x);return x
    def bad(self,q):
        x=run(CLI,q);self.assertEqual(x.returncode,2,x.stderr);self.assertFalse(x.stdout)
    def test_equal_marginals_joint_changes(self):
        x=self.check(bind(*sample()))['pairs'][0]
        self.assertEqual(x['before']['waypoint_path_counts'],['1','1']);self.assertEqual(x['after']['waypoint_path_counts'],['1','1'])
        self.assertEqual(x['before']['all_waypoints_any_order_count'],'0');self.assertEqual(x['after']['all_waypoints_caller_order_count'],'1')
    def test_reverse_order(self):
        a,b,w=sample();x=self.check(bind(a,b,[list(reversed(w[0]))]))['pairs'][0]
        self.assertEqual(x['after']['all_waypoints_any_order_count'],'1');self.assertEqual(x['after']['all_waypoints_caller_order_count'],'0')
    def test_absent_waypoint(self):
        a,b,_=sample();x=self.check(bind(a,b,[[node('dataset','C')]]))['pairs'][0]
        self.assertEqual(x['before']['waypoint_present'],[False]);self.assertEqual(x['before']['waypoint_path_counts'],['0'])
    def test_absent_and_unreachable(self):
        a=graph(['A','T'],[step('p',[],['A']),step('q',[],['T'])]);b=graph(['A','T'],[step('other',[],['A']),step('q',[],['T'])])
        x=self.check(bind(a,b,[[node('dataset','A')]]))['pairs'][0];self.assertEqual(x['before']['status'],'unreachable');self.assertEqual(x['after']['status'],'producer_absent')
    def test_typed_collision(self):
        g=graph(['p','q','T'],[step('p',[],['p']),step('q',['p'],['q']),step('t',['q'],['T'])])
        self.check(bind(g,g,[[node('dataset','p'),node('step','q'),node('dataset','q')]]))
    def test_multiple_pairs(self):
        g=graph(['p','q','T'],[step('p',[],['p']),step('q',['p'],['q']),step('t',['q'],['T'])])
        self.check(bind(g,g,[[node('dataset','p')],[node('step','q'),node('dataset','q')]], [pair('p','T'),pair('p','t','step')]))
    def test_big_path_count(self):
        ds=['root'];ss=[step('p',[],['root'])];prev=['root']
        for l in range(14):
            cur=[f'd{l}a',f'd{l}b'];ds+=cur;ss.extend(step(f's{l}{i}',prev,[n]) for i,n in enumerate(cur));prev=cur
        ds+=['T'];ss.append(step('t',prev,['T']));g=graph(ds,ss)
        q=bind(g,g,[[node('dataset','d0a'),node('dataset','d1a'),node('dataset','d2a'),node('dataset','d3a')]])
        x=get(CLI,q)['pairs'][0]['before'];self.assertEqual(x['all_path_count'],str(2**14));self.assertEqual(x['all_waypoints_caller_order_count'],str(2**10))
    def test_invalid_waypoints(self):
        q=bind(*sample())
        for w in ([],[node('dataset','A')]*2,[node('step','p')],[node('dataset','T')],[node('dataset','missing')],[node('other','A')],[node('dataset','A'),node('dataset','B'),node('dataset','C'),node('step','r'),node('step','q')]):
            x=copy.deepcopy(q);x['waypoints'][0]['nodes']=w;self.bad(x)
        self.bad(dict(q,waypoints=[]));self.bad(dict(q,waypoints=q['waypoints']*2))
    def test_stale_and_graph_invalid(self):
        q=bind(*sample());self.bad(dict(q,all_path_sha256='0'*64))
        x=copy.deepcopy(q);x['all_path_request']['shortest']['before']['steps'][0]['inputs'].append('T');self.bad(x)
        x=copy.deepcopy(q);x['all_path_request']['shortest_sha256']='0'*64;self.bad(x)
    def test_wire(self):
        q=cj(bind(*sample())).encode();self.assertEqual(run(CLI,q+b' '*(524288-len(q))).returncode,0);self.bad(q+b' '*(524289-len(q)))
        for raw in (b'[]',b'\xff',b'{"x":1,"x":2}',b'{"x":NaN}'):self.bad(raw)
    def test_seeded_oracle(self):
        rng=random.Random(20261231)
        def make():
            ds=['d0'];ss=[step('p',[],['d0'])]
            for j in range(1,7):
                ds.append(f'd{j}');ins=[f'd{i}' for i in range(j) if rng.randrange(2)];ss.append(step(f's{j}',ins,[f'd{j}']))
            return graph(ds,ss)
        for _ in range(24):
            w=[node('dataset',f'd{i}') for i in rng.sample(range(6),rng.randrange(1,5))]
            self.check(bind(make(),make(),[w],[pair('p','d6')]))
    def test_dependency_guard(self):
        with tempfile.TemporaryDirectory(prefix='l17f-test-') as d:
            t=Path(d)
            for p in (CLI,D,C,B,A,R):
                out=t/p.relative_to(ROOT);out.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,out)
            marker=t/'marker';p=t/D.relative_to(ROOT);p.write_bytes(p.read_bytes()+('\nfrom pathlib import Path\nPath('+repr(str(marker))+').touch()\n').encode())
            q=bind(*sample());x=run(t/CLI.relative_to(ROOT),q);self.assertEqual(x.returncode,2);self.assertFalse(x.stdout);self.assertFalse(marker.exists())
if __name__=='__main__':unittest.main()
