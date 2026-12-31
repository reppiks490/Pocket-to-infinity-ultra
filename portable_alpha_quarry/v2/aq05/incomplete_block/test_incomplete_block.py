import unittest,sys,pathlib,json,subprocess,itertools,collections,csv,io
if len(sys.argv)>1 and sys.argv[1].startswith('# AQ05'):
    SOURCE=sys.argv.pop(1)
else:SOURCE=(pathlib.Path(__file__).parent/'incomplete_block.py').read_text()
def cli(p,*args):
    return subprocess.run([sys.executable,'-I','-B','-c',SOURCE,*args],input=json.dumps(p),text=True,capture_output=True,timeout=5)
def fixture(p,seed=''):
    return {'order':p,'treatments':['T'+str(x) for x in range(p*p)],'seed':seed}
class Tests(unittest.TestCase):
    def check(self,order,seed=''):
        req=fixture(order,seed);result=cli(req);self.assertEqual(result.returncode,0,result.stderr);self.assertTrue(result.stdout,'missing report')
        x=json.loads(result.stdout);names=req['treatments'];blocks=x['blocks'];d=x['diagnostics']
        self.assertEqual(len(blocks),order*(order+1))
        self.assertEqual(len(set(b['block_id'] for b in blocks)),len(blocks))
        self.assertTrue(all(len(b['treatments'])==order and len(set(b['treatments']))==order for b in blocks))
        self.assertEqual(collections.Counter(t for b in blocks for t in b['treatments']),{t:order+1 for t in names})
        classes=collections.defaultdict(list)
        for b in blocks:classes[b['parallel_class_id']].append(b['treatments'])
        self.assertEqual(len(classes),order+1)
        for rows in classes.values():
            self.assertEqual(len(rows),order);self.assertEqual(collections.Counter(itertools.chain.from_iterable(rows)),{t:1 for t in names})
        pair_counts=collections.Counter(frozenset(c) for b in blocks for c in itertools.combinations(b['treatments'],2))
        self.assertEqual(pair_counts,{frozenset(c):1 for c in itertools.combinations(names,2)})
        self.assertEqual(d['distinct_pairs'],len(pair_counts));self.assertEqual(d['missing_pairs'],0);self.assertEqual(d['repeated_pairs'],0)
        self.assertTrue(d['balanced']);self.assertTrue(d['all_parallel_classes_partition'])
        return result.stdout
    def test_all_supported_orders(self):
        for p in (2,3,5,7,11,13):
            with self.subTest(p=p):self.check(p)
    def test_seed_repeat_change(self):
        a=self.check(5,'ordinary');self.assertEqual(a,self.check(5,'ordinary'));self.assertNotEqual(a,self.check(5,'other'))
    def test_q2_known_design(self):
        x=json.loads(self.check(2));self.assertEqual(len(x['blocks']),6)
        self.assertEqual({frozenset(b['treatments']) for b in x['blocks']},{frozenset(c) for c in itertools.combinations(fixture(2)['treatments'],2)})
    def test_csv_roundtrip(self):
        req=fixture(3,'demo');raw=cli(req,'--csv');self.assertEqual(raw.returncode,0,raw.stderr)
        records=list(csv.DictReader(io.StringIO(raw.stdout)));out=json.loads(cli(req).stdout)
        self.assertEqual([(r['parallel_class_id'],r['block_id'],[r['member_'+str(i)] for i in range(1,4)]) for r in records],[(b['parallel_class_id'],b['block_id'],b['treatments']) for b in out['blocks']])
    def test_refusal_bounds(self):
        for v in [fixture(1),fixture(4),fixture(17),dict(fixture(2),order=True),dict(fixture(2),treatments=['A','B','C']),dict(fixture(2),treatments=['A','A','B','C']),dict(fixture(2),treatments=['A','B','C','=formula']),dict(fixture(2),seed='x'*129),dict(fixture(2),unknown=1)]:
            with self.subTest(v=v):
                p=cli(v);self.assertEqual(p.returncode,2);self.assertFalse(p.stdout)
    def test_malformed(self):
        for raw in [' '*65537,'{"order":2,"order":3}','{"order":NaN}','{']:
            r=subprocess.run([sys.executable,'-I','-B','-c',SOURCE],input=raw,text=True,capture_output=True,timeout=5);self.assertEqual(r.returncode,2);self.assertFalse(r.stdout)
if __name__=='__main__':unittest.main()
