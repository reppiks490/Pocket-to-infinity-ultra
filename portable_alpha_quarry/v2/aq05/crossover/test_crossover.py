import unittest, json, subprocess, sys, pathlib, itertools, collections, csv, io
if len(sys.argv)>1 and sys.argv[1].startswith('# AQ05'):
    SOURCE=sys.argv.pop(1)
else:
    SOURCE=(pathlib.Path(__file__).parent/'crossover.py').read_text()
def run(payload, *args):
    return subprocess.run([sys.executable,'-I','-B','-c',SOURCE,*args], input=json.dumps(payload), text=True, capture_output=True, timeout=5)
def model(n,rep=1,seed=''):
    return {'treatments':['T'+str(i) for i in range(n)],'replicates':rep,'seed':seed}
class Tests(unittest.TestCase):
    def check(self,n,rep=1,seed=''):
        inp=model(n,rep,seed); p=run(inp)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertTrue(p.stdout,'missing design output'); out=json.loads(p.stdout); tr=inp['treatments']; rows=[r['order'] for r in out['sequences']]
        multiplicity=rep*(1+n%2)
        self.assertEqual(len(rows),n*multiplicity)
        self.assertEqual(len(set(r['sequence_id'] for r in out['sequences'])),len(rows))
        self.assertTrue(all(sorted(row)==sorted(tr) for row in rows))
        periods=[collections.Counter(row[i] for row in rows) for i in range(n)]
        pairs=collections.Counter(zip(itertools.chain.from_iterable(r[:-1] for r in rows),itertools.chain.from_iterable(r[1:] for r in rows)))
        expect={t:multiplicity for t in tr}
        self.assertTrue(all(c==expect for c in periods))
        self.assertEqual(dict(pairs),{(a,b):multiplicity for a in tr for b in tr if a!=b})
        self.assertEqual(out['period_counts'],[dict(c) for c in periods])
        self.assertEqual(out['directed_counts'],{a:{b:pairs[a,b] for b in tr} for a in tr})
        self.assertEqual(out['adjacent_transitions'],len(rows)*(n-1))
        self.assertTrue(out['balanced'])
        for block in range(1,rep+1):
            subset=[r['order'] for r in out['sequences'] if r['replicate']==block]
            self.assertEqual(len(subset),n*(1+n%2))
            self.assertEqual(collections.Counter((a,b) for row in subset for a,b in zip(row,row[1:])),{(a,b):1+n%2 for a in tr for b in tr if a!=b})
        return p.stdout
    def test_even_odd_independent_counts(self):
        for n in range(2,33):
            with self.subTest(n=n):self.check(n)
    def test_seed_and_replicates(self):
        a=self.check(7,3,'demo'); self.assertEqual(a,self.check(7,3,'demo'))
        self.assertNotEqual(a,self.check(7,3,'other'))
        self.check(8,4,'even')
    def test_two_treatments(self):
        x=json.loads(self.check(2));self.assertEqual({tuple(r['order']) for r in x['sequences']},{('T0','T1'),('T1','T0')})
    def test_csv_roundtrip(self):
        inp=model(5,2,'v'); j=json.loads(run(inp).stdout); p=run(inp,'--csv')
        self.assertEqual(p.returncode,0,p.stderr)
        rows=list(csv.DictReader(io.StringIO(p.stdout)))
        self.assertEqual([(r['sequence_id'],int(r['replicate']),[r['period_'+str(i)] for i in range(1,6)]) for r in rows],[(r['sequence_id'],r['replicate'],r['order']) for r in j['sequences']])
    def test_refusals(self):
        for x in [model(1),model(33),model(4,0),model(4,17),model(4,True),model(4,1,[]),{'treatments':['A','A']},{'treatments':['A','=bad']},{'treatments':['A',' B']},{'treatments':['A','B'],'unexpected':1}]:
            with self.subTest(x=x):
                p=run(x);self.assertEqual(p.returncode,2,p.stderr);self.assertFalse(p.stdout)
    def test_malformed_and_size(self):
        for data in ['{"treatments":["A","B"],"treatments":["C","D"]}', '{', ' '*65537, '{"treatments":["A","B"],"replicates":NaN}']:
            p=subprocess.run([sys.executable,'-I','-B','-c',SOURCE],input=data,text=True,capture_output=True,timeout=5)
            self.assertEqual(p.returncode,2,p.stderr);self.assertFalse(p.stdout)
if __name__=='__main__':unittest.main()
