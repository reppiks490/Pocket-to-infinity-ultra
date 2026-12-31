import copy,json,pathlib,random,subprocess,sys,tempfile,shutil,unittest,importlib.util
P=pathlib.Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('overlap',P/'overlap.py');M=importlib.util.module_from_spec(s);s.loader.exec_module(M)
def bind(e,nom=None):
    e['impact_sha256']=M.C.sha(M.C.B.audit(e['impact']))
    d={'explanation':e,'explanation_sha256':M.C.sha(M.C.audit(e))}
    children=e['impact']['children'];ids=[M.C.sha(M.C._key(x,e['impact']['child_identity_keys'])[1]) for x in children]
    return dict(delta=d,delta_sha256=M.C.sha(M.D.audit(d)),pairs=nom if nom is not None else [ids[:2]])
def fixture(shared_edges=False):
    q=json.loads((P.parent/'ambiguity-explanation/example.json').read_text())
    imp=q['impact'];imp['children']=imp['children'][:2]
    for side in ('before','after'):
        b=imp[side]['bridges'];imp[side]['bridges']=b[:4]
        b[0]['target']=b[1]['target']=1
        b[2]['target']=b[3]['target']=1 if side=='before' else 2
    if shared_edges:imp['children'][1]['ref']='a'
    return bind(q)
def cli(q):return subprocess.run([sys.executable,'-I','-B',str(P/'overlap.py')],input=M.C.canon(q),capture_output=True)
class Tests(unittest.TestCase):
    def test_falsifier(self):
        p=M.audit(fixture())['pairs'][0]
        self.assertEqual(p['comparison'],'compared')
        self.assertEqual(p['before']['terminals']['counts']['shared'],1)
        self.assertEqual(p['after']['terminals']['counts']['shared'],0)
        self.assertEqual(p['before']['bridges']['counts']['shared'],0)
        self.assertEqual(p['terminal_shared_count_delta'],-1)
    def test_shared_edges(self):
        p=M.audit(fixture(True))['pairs'][0]
        self.assertEqual(p['before']['edges']['counts']['shared'],2)
        self.assertEqual(p['after']['bridges']['counts']['shared'],2)
        self.assertEqual(p['edge_shared_count_delta'],0)
    def test_invalid_nom(self):
        q=fixture();q['pairs']=[['0'*64,'1'*64]]
        self.assertEqual(cli(q).returncode,2)
        q=fixture();q['pairs'].append(list(reversed(q['pairs'][0])))
        self.assertEqual(cli(q).returncode,2)
        q=fixture();q['pairs']=[[q['pairs'][0][0]]*2];self.assertEqual(cli(q).returncode,2)
    def test_withhold(self):
        for kind in ('null','absent','duplicate','orphan','nonambiguous'):
            q=fixture();e=q['delta']['explanation'];b=e['impact']['after']['bridges']
            if kind=='null':b[0]['bid']=None
            elif kind=='absent':del b[0]['bid']
            elif kind=='duplicate':b[0]['bid']=b[1]['bid']
            elif kind=='orphan':b[0]['target']=99
            else:b.pop(0)
            p=M.audit(bind(e))['pairs'][0];self.assertEqual(p['comparison'],'withheld');self.assertIsNone(p['before']);self.assertIsNone(p['after'])
    def test_oracle(self):
        rng=random.Random(20261231)
        for i in range(100):
            q=fixture();e=q['delta']['explanation'];imp=e['impact'];expected={}
            for side in ('before','after'):
                bs=imp[side]['bridges'];refs=[rng.choice(('a','b')) for _ in range(2)];imp['children'][0]['ref'],imp['children'][1]['ref']=refs
                # Same child rows apply both sides; set refs once later.
                for b in bs:b['target']=rng.choice((1,2))
            for side in ('before','after'):
                b=imp[side]['bridges'];rows=[{(x['bid'],x['target']) for x in b if x['k']==c['ref']} for c in imp['children']]
                expected[side]=[len({x[0] for x in rows[0]}&{x[0] for x in rows[1]}),len({x[1] for x in rows[0]}&{x[1] for x in rows[1]}),len(rows[0]&rows[1])]
            p=M.audit(bind(e))['pairs'][0]
            for side in ('before','after'):self.assertEqual([p[side][k]['counts']['shared'] for k in ('bridges','terminals','edges')],expected[side])
    def test_typed(self):
        q=fixture();e=q['delta']['explanation'];imp=e['impact']
        for side in ('before','after'):
            p=imp[side]['parents'];p[0]['pid']=True;p[1]['pid']=1
        r=M.audit(bind(e))['pairs'][0];self.assertEqual(r['before']['terminals']['counts']['shared'],1);self.assertEqual(r['after']['terminals']['counts']['shared'],0)
    def test_marker_and_refusals(self):
        for rel,_,_ in M.PINS:
            with tempfile.TemporaryDirectory() as tmp:
                root=pathlib.Path(tmp);shutil.copytree(M.ROOT/'portable_lattice',root/'portable_lattice');mark=root/'marker'
                (root/rel).write_text("from pathlib import Path\nPath("+repr(str(mark))+").write_text('bad')\n")
                r=subprocess.run([sys.executable,'-I','-B',str(root/'portable_lattice/l07/candidate-overlap/overlap.py')],input=b'{}',capture_output=True)
                self.assertEqual(r.returncode,2);self.assertFalse(mark.exists());self.assertEqual(r.stdout,b'')
        q=fixture();q['delta_sha256']='0'*64;self.assertEqual(cli(q).returncode,2)
        for raw in (b'{"a":1,"a":2}',b'\xff',b'{}',b' '*(M.MAX_INPUT+1)):
            r=subprocess.run([sys.executable,'-I','-B',str(P/'overlap.py')],input=raw,capture_output=True)
            self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b'')
    def test_cli(self):
        q=fixture();r=cli(q);self.assertEqual(r.returncode,0);self.assertEqual(r.stdout,M.C.canon(M.audit(q))+b'\n');self.assertNotIn(b'VALUE_SECRET',r.stdout)
    def test_pair_cap_and_canonical(self):
        import itertools
        q=fixture();e=q['delta']['explanation'];e['impact']['children']=[{'cid':i,'ref':'a'} for i in range(5)]
        ids=[M.C.sha(M.C._key(x,e['impact']['child_identity_keys'])[1]) for x in e['impact']['children']]
        pairs=[list(p) for p in itertools.combinations(ids,2)]
        q=bind(e,pairs[:8]);r=M.audit(q);self.assertEqual(r['compared_count'],8)
        q['pairs']=[list(reversed(x)) for x in reversed(q['pairs'])]
        self.assertEqual(M.audit(q)['pairs'],r['pairs'])
        q['pairs']=pairs[:9];self.assertEqual(cli(q).returncode,2)
    def test_reorder(self):
        q=fixture();e=q['delta']['explanation']
        for side in ('before','after'):
            for k in ('bridges','parents'):e['impact'][side][k].reverse()
        self.assertEqual(M.audit(bind(e))['pairs'],M.audit(fixture())['pairs'])
    def test_digest_witness(self):
        q=fixture(True);r=M.audit(q)['pairs'][0]['before']
        ids=[M.C.sha((('string',x),)) for x in ('A1','A2')]
        self.assertEqual(set(r['bridges']['shared']),set(ids))
        self.assertEqual(r['edges']['counts']['union'],2)
        self.assertEqual(len(r['edges']['shared']),2)
if __name__=='__main__':unittest.main()
