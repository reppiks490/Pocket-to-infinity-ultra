import unittest,sys,pathlib,json,subprocess,fractions as F,random,itertools
if len(sys.argv)>2 and sys.argv[1].startswith('# AQ08'):
    SOURCE=sys.argv.pop(1);ORACLE=sys.argv.pop(1)
else:
    root=pathlib.Path(__file__).parent;SOURCE=(root/'covariance_input.py').read_text();ORACLE=(root/'oracle-multi.py').read_text()
def run(src,p):
    return subprocess.run([sys.executable,'-I','-B','-c',src],input=json.dumps(p),text=True,capture_output=True,timeout=5)
def make(u,R,dims=None):
    n=len(u);dims=dims or [[0]*7 for _ in u]
    return {'inputs':[{'name':'x'+str(i),'dimension':dims[i],'standard_uncertainty':v} for i,v in enumerate(u)],
            'correlations':R,'outputs':[{'name':'y'+str(i),'dimension':dims[i],
            'sensitivities':[{'value':str(int(i==j)),'dimension':[a-b for a,b in zip(dims[i],dims[j])]} for j in range(n)]} for i in range(n)]}
class Tests(unittest.TestCase):
    def check(self,p,bridge=True):
        z=run(SOURCE,p);self.assertEqual(z.returncode,0,z.stdout);self.assertTrue(z.stdout,'missing report');r=json.loads(z.stdout)
        u=[F.Fraction(x['standard_uncertainty']) for x in p['inputs']]
        expected=[[u[i]*u[j]*F.Fraction(v) if v is not None else F.Fraction(0) for j,v in enumerate(row)] for i,row in enumerate(p['correlations'])]
        self.assertEqual([[F.Fraction(x) for x in row] for row in r['covariance_exact']],expected)
        if bridge:
            self.assertIsNotNone(r['multi_request']);q=run(ORACLE,r['multi_request']);self.assertEqual(q.returncode,0,q.stdout)
            x=json.loads(q.stdout);self.assertEqual([[F.Fraction(v) for v in row] for row in x['covariance_exact']],expected)
            self.assertEqual(x['input_covariance_rank'],r['covariance_rank'])
            self.assertEqual(x['covariance_dimensions'],r['covariance_dimensions'])
        else:self.assertIsNone(r['multi_request']);self.assertTrue(r['bridge_refusals'])
        return r
    def test_correlated_mixed_dimensions(self):
        self.check(make(['2.5','0.4'],[['1','-0.75'],['-0.75','1']],[[1,0,0,0,0,0,0],[0,1,0,0,0,0,0]]))
    def test_zero_and_singular(self):
        r=self.check(make(['1','2','0'],[['1','-1',None],['-1','1',None],[None,None,None]]))
        self.assertEqual(r['covariance_rank'],1);self.assertEqual(r['zero_variance_inputs'],['x2'])
        r=self.check(make(['0','0'],[[None,None],[None,None]]));self.assertEqual(r['covariance_rank'],0)
    def test_independent_rank_one_oracle(self):
        rng=random.Random(8085)
        for n in range(1,9):
            sign=[rng.choice([-1,1]) for _ in range(n)];u=[str(rng.randint(1,20)/10) for _ in range(n)]
            self.check(make(u,[[str(a*b) for b in sign] for a in sign]))
    def test_precision_refusal_not_rounding(self):
        r=self.check(make(['0.000000000001'],[['1']]),False);self.assertEqual(r['covariance_exact'],[['1/1000000000000000000000000']])
        self.check(make(['999999999999'],[['1']]),False)
    def test_correlation_refusals(self):
        for p in [make(['1','1'],[['1','0.4'],['0.5','1']]),make(['1','1'],[['1','1.1'],['1.1','1']]),
                  make(['1','1','1'],[['1','0.75','0.75'],['0.75','1','-0.75'],['0.75','-0.75','1']]),
                  make(['0','1'],[['1','0'],['0','1']]),make(['1','1'],[['1',None],[None,'1']]),make(['-1'],[['1']]),make(['1'],[['0']])]:
            self.assertEqual(run(SOURCE,p).returncode,2)
    def test_dimension_and_schema_refusals(self):
        p=make(['1'],[['1']]);p['outputs'][0]['sensitivities'][0]['dimension']=[1,0,0,0,0,0,0];self.assertEqual(run(SOURCE,p).returncode,2)
        for p in [dict(make(['1'],[['1']]),extra=1),make(['1']*17,[['1']*17]*17),make(['1'],[])]:
            self.assertEqual(run(SOURCE,p).returncode,2)
    def test_malformed(self):
        for raw in [' '*65537,'{"a":1,"a":1}','{"a":NaN}','{']:
            p=subprocess.run([sys.executable,'-I','-B','-c',SOURCE],input=raw,text=True,capture_output=True,timeout=5);self.assertEqual(p.returncode,2)
if __name__=='__main__':unittest.main()
