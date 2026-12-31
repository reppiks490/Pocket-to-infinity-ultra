import copy,json,pathlib,random,subprocess,sys,unittest
from collections import deque
HERE=pathlib.Path(__file__).resolve().parent
CLI=HERE/'descendant_delta.py'
def run(x):
    b=x if isinstance(x,bytes) else json.dumps(x,ensure_ascii=False).encode()
    return subprocess.run([sys.executable,'-I','-B',str(CLI)],input=b,capture_output=True)
def result(x):
    r=run(x)
    if r.returncode:raise AssertionError(r.stderr)
    return json.loads(r.stdout)
def dataset(i,kind="generated",digest="0"):
    return dict(dataset_id=i,kind=kind,sha256=digest*64)
def step(i,ins=(),outs=()):
    return dict(step_id=i,inputs=list(ins),outputs=list(outs))
def graph(ds,ss):return dict(datasets=ds,steps=ss)
def request(b,a,ids):return dict(before=b,after=a,changed_producer_ids=ids)
def diamond():
    ds=[dataset(i) for i in ('p','q','out')]
    b=graph(ds,[step('root',outs=['p','q']),step('middle',['p','q'],['out'])])
    a=graph(ds,[step('root',outs=['q']),step('alternate',outs=['p']),step('middle',['p','q'],['out'])])
    return request(b,a,['root','alternate'])
def key(x):return (x['type'],x['id'])
def oracle(g,s):
    # Independent level enumeration with path lists; all shortest tie candidates
    # considered then lexicographic path selected, no production helper imports.
    edges=set()
    for r in g['steps']:
        edges.update((('dataset',i),('step',r['step_id'])) for i in r['inputs'])
        edges.update((('step',r['step_id']),('dataset',i)) for i in r['outputs'])
    start=('step',s)
    if not any(x['step_id']==s for x in g['steps']):return {}
    found={start:(start,)};level=[(start,)]
    while level:
        nxt={}
        for path in level:
            for u,v in edges:
                if u==path[-1] and v not in found:
                    cand=path+(v,)
                    if v not in nxt or cand<nxt[v]:nxt[v]=cand
        found.update(nxt);level=list(nxt.values())
    del found[start]
    return found
class Tests(unittest.TestCase):
    def test_diamond(self):
        x=result(diamond());rows={r['producer_id']:r for r in x['producers']}
        root=rows['root']; self.assertEqual(root['before_status'],'present')
        out=next(r for r in root['descendants'] if key(r['node'])==('dataset','out'))
        self.assertEqual(out['transition'],'retained_witness_changed')
        self.assertEqual(out['before']['distance_edges'],out['after']['distance_edges'])
        self.assertFalse(out['claimed_digest_changed'])
        self.assertEqual(rows['alternate']['before_status'],'absent')
        self.assertEqual(rows['alternate']['after_status'],'present')
    def test_empty_isolated_removed(self):
        b=graph([], [step('empty'), step('removed')]); a=graph([], [step('empty'),step('new')])
        y=result(request(b,a,['empty','removed','new']))
        rows={r['producer_id']:r for r in y['producers']}
        self.assertEqual(rows['empty']['before_status'],'present')
        self.assertEqual(rows['removed']['after_status'],'absent')
        self.assertEqual(rows['new']['before_status'],'absent')
        self.assertEqual(rows['empty']['descendants'],[])
        self.assertEqual(result(request(graph([],[]),graph([],[]),[]))['producers'],[])
    def test_refusals(self):
        x=diamond()
        for ids in [['root','root'],['unknown'],[False],[''],['x']*17]:
            y={**x,'changed_producer_ids':ids};r=run(y);self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'')
        for b in [b'{"before":1,"before":2}',b'\xff',b'[]',b' '*524289]:
            r=run(b);self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'')
        bad=copy.deepcopy(x);bad['after']['steps'][0]['inputs']=['out']
        r=run(bad);self.assertEqual(r.returncode,2);self.assertIn(b'INVALID_GRAPH',r.stderr)
    def test_permutation(self):
        x=diamond();y=copy.deepcopy(x)
        y['changed_producer_ids'].reverse()
        for g in (y['before'],y['after']):
            g['datasets'].reverse();g['steps'].reverse()
            for s in g['steps']:s['inputs'].reverse();s['outputs'].reverse()
        self.assertEqual(run(x).stdout,run(y).stdout)
    def test_oracle(self):
        rng=random.Random(9147)
        def gen():
            ds=[dataset('0','external')]+[dataset(str(i),digest=rng.choice('01')) for i in range(1,8)]
            ss=[]
            for i in range(1,8):
                ins=[str(j) for j in range(i) if rng.random()<.4]
                ss.append(step(str(i),ins,[str(i)]))
            return graph(ds,ss)
        for n in range(120):
            b,a=gen(),gen();ids=['1','2','4']
            y=result(request(b,a,ids))
            for row in y['producers']:
                bm=oracle(b,row['producer_id']);am=oracle(a,row['producer_id'])
                self.assertEqual({key(d['node']) for d in row['descendants']},set(bm)|set(am))
                for d in row['descendants']:
                    k=key(d['node']);p=bm.get(k);q=am.get(k)
                    self.assertEqual(d['transition'],'newly_reachable' if p is None else 'removed_reachability' if q is None else 'retained_witness_changed' if p!=q else 'retained_witness_unchanged')
                    for side,path in [('before',p),('after',q)]:
                        witness=d[side]
                        if path is None:self.assertIsNone(witness)
                        else:
                            self.assertEqual(tuple(key(v) for v in witness['path']),path)
                            self.assertEqual(witness['distance_edges'],len(path)-1)
                            self.assertEqual(witness['edge_roles'],['input' if u[0]=='dataset' else 'output' for u in path[:-1]])
                self.assertEqual(sum(row['counts'].values()),len(set(bm)|set(am)))
    def test_bounds(self):
        g=graph([], [step(str(i)) for i in range(256)])
        x=request(g,g,[str(i) for i in range(16)]); self.assertEqual(run(x).returncode,0)
        self.assertEqual(run({**x,'changed_producer_ids':[str(i) for i in range(17)]}).returncode,2)
        g['steps'].append(step('257'));self.assertEqual(run(x).returncode,2)
        good=json.dumps(diamond()).encode();self.assertEqual(run(good+b' '*(524288-len(good))).returncode,0)
        self.assertEqual(run(good+b' '*(524289-len(good))).returncode,2)
    def test_witness_budget(self):
        # Two 160-edge paths from an early producer produce >50,000 path nodes
        # once several explicit producers request closure. Reject, do not truncate.
        ds=[dataset('x','external')]+[dataset(str(i)) for i in range(1,81)]
        ss=[step(str(i),['x' if i==1 else str(i-1)],[str(i)]) for i in range(1,81)]
        g=graph(ds,ss)
        ok=run(request(g,g,['80']));self.assertEqual(ok.returncode,0)
        refused=run(request(g,g,['1','2','3','4']))
        self.assertEqual(refused.returncode,2);self.assertEqual(refused.stdout,b'')
    def test_digest_distinct(self):
        b=graph([dataset('a')],[step('r',outs=['a'])]);a=copy.deepcopy(b);a['datasets'][0]['sha256']='1'*64
        row=result(request(b,a,['r']))['producers'][0]['descendants'][0]
        self.assertEqual(row['transition'],'retained_witness_unchanged');self.assertTrue(row['claimed_digest_changed'])
    def test_dependency_gate(self):
        import shutil,tempfile
        with tempfile.TemporaryDirectory() as t:
            base=pathlib.Path(t)/'l17';shutil.copytree(HERE.parent,base)
            cli=base/HERE.name/CLI.name
            for target in [base/'graph-delta'/'graph_delta.py',base/'provenance_dag.py']:
                data=target.read_bytes()
                marker=base/'MARKER'
                target.write_bytes(("from pathlib import Path\nPath("+repr(str(marker))+").write_text('unsafe')\n").encode()+data)
                r=subprocess.run([sys.executable,'-I','-B',str(cli)],input=json.dumps(diamond()).encode(),capture_output=True)
                self.assertEqual(r.returncode,2);self.assertIn(b'DEPENDENCY_MISMATCH',r.stderr);self.assertFalse(marker.exists())
                target.write_bytes(data)
if __name__=='__main__':unittest.main()
