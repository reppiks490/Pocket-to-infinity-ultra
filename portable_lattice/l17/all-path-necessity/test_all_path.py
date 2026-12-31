from collections import Counter
import copy,hashlib,json,pathlib,random,sys,subprocess,unittest,importlib.util,tempfile,shutil
D=pathlib.Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('all_path',D/'all_path.py');M=importlib.util.module_from_spec(s);s.loader.exec_module(M)
def dataset(n,kind='generated'):return dict(dataset_id=n,kind=kind,sha256=hashlib.sha256(n.encode()).hexdigest())
def step(n,i,o):return dict(step_id=n,inputs=i,outputs=o)
def bind(q):
    src=sorted({p['producer_id'] for p in q['pairs']});targets=[dict(type=t[0],id=t[1]) for t in sorted({(p['target']['type'],p['target']['id']) for p in q['pairs']})]
    common={k:q[k] for k in ('before','after')};q['descendant_receipt_sha256']=M.C.digest(M.C.B.audit(dict(common,changed_producer_ids=src)))
    q['ancestry_receipt_sha256']=M.C.digest(M.C.A.audit(dict(common,targets=targets)))
    return dict(shortest=q,shortest_sha256=M.C.digest(M.C.audit(q)))
def fixture():
    q=json.loads((D.parent/'shortest-redundancy/example.json').read_text())
    q['after']=copy.deepcopy(q['before'])
    q['after']['datasets'].append(dataset('C'))
    q['after']['steps'].append(step('r',['B'],['C']));q['after']['steps'][1]['inputs'].append('C')
    return bind(q)
def key(x):return x['type'],x['id']
def cli(q):return subprocess.run([sys.executable,'-I','-B',str(D/'all_path.py')],input=M.C.canon(q),capture_output=True)
def paths(g,source,target):
    adj={}
    for s in g['steps']:
        u=('step',s['step_id'])
        for x in s['inputs']:adj.setdefault(('dataset',x),[]).append(u)
        for x in s['outputs']:adj.setdefault(u,[]).append(('dataset',x))
    found=[]
    def go(p):
        if p[-1]==target:found.append(p);return
        for n in adj.get(p[-1],[]):go(p+[n])
    go([source]);return found
class Tests(unittest.TestCase):
    def test_falsifier(self):
        x=M.audit(fixture())['pairs'][0]
        self.assertEqual(x['before']['all_path_count'],'1');self.assertEqual(x['after']['all_path_count'],'2')
        self.assertEqual(x['after']['shortest_path_count'],'1')
        self.assertTrue(x['forward_witness_unchanged']);self.assertTrue(x['reverse_witness_unchanged'])
        self.assertIn(('dataset','A'),{key(n) for n in x['mandatory_nodes_removed']})
        self.assertIn(('dataset','A'),{key(n) for n in x['after']['shortest_only_mandatory_nodes']})
    def test_seeded_oracle(self):
        rng=random.Random(20261231)
        for _ in range(100):
            def make():
                ds=[dataset('d0')];ss=[step('p',[],['d0'])]
                for j in range(1,7):
                    ds.append(dataset(f'd{j}'));ins=[f'd{i}' for i in range(j) if rng.randrange(2)]
                    ss.append(step(f's{j}',ins,[f'd{j}']))
                return dict(datasets=ds,steps=ss)
            q=dict(before=make(),after=make(),pairs=[dict(producer_id='p',target=dict(type='dataset',id='d6'))])
            r=M.audit(bind(q))['pairs'][0]
            for side in ('before','after'):
                ps=paths(q[side],('step','p'),('dataset','d6'));v=r[side]
                self.assertEqual(int(v['all_path_count']),len(ps))
                nodes=Counter(n for p in ps for n in p);edges=Counter(e for p in ps for e in zip(p,p[1:]))
                self.assertEqual({key(n['node']):int(n['path_count']) for n in v['nodes']},nodes)
                self.assertEqual({(key(e['from']),key(e['to'])):int(e['path_count']) for e in v['edges']},edges)
                self.assertEqual({key(n['node']) for n in v['nodes'] if n['mandatory']},{n for n,c in nodes.items() if c==len(ps)})
    def test_absent_unreachable(self):
        q=json.loads((D.parent/'shortest-redundancy/example.unreachable.json').read_text())
        r=M.audit(bind(q))
        for p in r['pairs']:
            for side in ('before','after'):
                if p[side]['status']!='reachable':self.assertEqual(p[side]['all_path_count'],'0');self.assertEqual(p[side]['nodes'],[])
    def test_reorder(self):
        q=fixture()['shortest']
        for side in ('before','after'):
            q[side]['datasets'].reverse();q[side]['steps'].reverse()
            for s in q[side]['steps']:s['inputs'].reverse();s['outputs'].reverse()
        r=M.audit(bind(q));self.assertEqual(r['pairs'],M.audit(fixture())['pairs'])
    def test_big_count(self):
        ds=[dataset('root')];ss=[step('p',[],['root'])];prev=['root']
        for l in range(14):
            cur=[f'd{l}a',f'd{l}b'];ds.extend(dataset(n) for n in cur)
            ss.extend(step(f's{l}{i}',prev,[n]) for i,n in enumerate(cur));prev=cur
        ds.append(dataset('T'));ss.append(step('t',prev,['T']))
        g=dict(datasets=ds,steps=ss);q=dict(before=g,after=g,pairs=[dict(producer_id='p',target=dict(type='dataset',id='T'))])
        r=M.audit(bind(q))['pairs'][0]['before'];self.assertEqual(r['all_path_count'],str(2**14))
    def test_refusals(self):
        q=fixture();q['shortest_sha256']='0'*64;r=cli(q);self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'')
        q=fixture();q['shortest']['ancestry_receipt_sha256']='0'*64;self.assertEqual(cli(q).returncode,2)
        for raw in (b'{"x":1,"x":2}',b'\xff',b'{}',b' '*(M.MAX_WIRE+1)):
            r=subprocess.run([sys.executable,'-I','-B',str(D/'all_path.py')],input=raw,capture_output=True)
            self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'')
    def test_tamper(self):
        for rel,_,_ in M.PINS:
            with tempfile.TemporaryDirectory() as tmp:
                root=pathlib.Path(tmp);shutil.copytree(M.ROOT/'portable_lattice',root/'portable_lattice')
                mark=root/'marker';(root/rel).write_text("from pathlib import Path\nPath("+repr(str(mark))+").write_text('bad')\n")
                r=subprocess.run([sys.executable,'-I','-B',str(root/'portable_lattice/l17/all-path-necessity/all_path.py')],input=b'{}',capture_output=True)
                self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'');self.assertFalse(mark.exists())
    def test_cli(self):
        q=fixture();r=cli(q);self.assertEqual(r.returncode,0);self.assertEqual(r.stdout,M.C.canon(M.audit(q))+b'\n')
    def test_typed_ids(self):
        g={'datasets':[dataset('p'),dataset('q'),dataset('T')],'steps':[step('p',[],['p']),step('q',['p'],['q']),step('t',['q'],['T'])]}
        q=dict(before=g,after=g,pairs=[dict(producer_id='p',target=dict(type='dataset',id='T')),dict(producer_id='p',target=dict(type='step',id='q'))])
        out=M.audit(bind(q))['pairs'];keys={key(x['node']) for p in out for x in p['before']['nodes']}
        self.assertIn(('step','p'),keys);self.assertIn(('dataset','p'),keys);self.assertIn(('step','q'),keys);self.assertIn(('dataset','q'),keys)
        self.assertTrue(all(p['before']['all_path_count']=='1' for p in out))
    def test_equal_shortest_all(self):
        q=json.loads((D.parent/'shortest-redundancy/example.json').read_text())
        r=M.audit(bind(q))['pairs'][0]['after']
        self.assertEqual(r['all_path_count'],'2');self.assertEqual(r['shortest_path_count'],'2')
        self.assertEqual(r['shortest_only_mandatory_nodes'],[]);self.assertEqual(r['shortest_only_mandatory_edges'],[])
    def test_graph_cap(self):
        q=fixture()['shortest'];q['after']['datasets'] += [dataset(f'pad{i}','external') for i in range(57)]
        self.assertEqual(len(q['after']['datasets'])+len(q['after']['steps']),65)
        with self.assertRaises(ValueError):bind(q)
if __name__=='__main__':unittest.main()
