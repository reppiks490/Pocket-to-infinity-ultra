import unittest,sys,pathlib,json,subprocess,fractions as F,random,decimal
if len(sys.argv)>2 and sys.argv[1].startswith('# AQ08'):
    SOURCE=sys.argv.pop(1); ORACLE=sys.argv.pop(1)
else:
    root=pathlib.Path(__file__).parent; SOURCE=(root/'correlation.py').read_text();ORACLE=(root/'oracle-multi.py').read_text()
def cli(src,payload):
    return subprocess.run([sys.executable,'-I','-B','-c',src],input=json.dumps(payload),text=True,capture_output=True,timeout=10)
def receipt(a,j,dims=None):
    n=len(a);m=len(j);d=[0]*7
    if dims is None:dims=[d]*m
    p={'inputs':[{'name':'x'+str(i),'dimension':d} for i in range(n)],
       'outputs':[{'name':'y'+str(i),'dimension':dims[i],'sensitivities':[{'value':str(v),'dimension':dims[i]} for v in r]} for i,r in enumerate(j)],
       'covariance':[[str(sum(x*y for x,y in zip(r,s))) for s in a] for r in a]}
    q=cli(ORACLE,p)
    assert q.returncode==0,q.stdout
    return json.loads(q.stdout)
class Tests(unittest.TestCase):
    def check(self,a,j,dims=None):
        p=cli(SOURCE,receipt(a,j,dims));self.assertEqual(p.returncode,0,p.stdout)
        self.assertTrue(p.stdout,'missing report');r=json.loads(p.stdout)
        b=[[sum(v*w[k] for v,w in zip(row,a)) for k in range(len(a[0]))] for row in j]
        norm=[sum(x*x for x in row) for row in b]
        for i,u in enumerate(b):
            for k,v in enumerate(b):
                c=sum(x*y for x,y in zip(u,v));cell=r['correlations'][i][k]
                if not norm[i] or not norm[k]:
                    self.assertEqual(cell,{'status':'undefined_zero_variance','sign':None,'squared_exact':None,'decimal_34sig':None})
                else:
                    e=F.Fraction(c*c,norm[i]*norm[k]);sign=(c>0)-(c<0)
                    self.assertEqual(cell['status'],'defined');self.assertEqual(cell['sign'],sign)
                    self.assertEqual(cell['squared_exact'],str(e.numerator)+'/'+str(e.denominator))
                    with decimal.localcontext() as ctx:
                        ctx.prec=60;want=sign*(decimal.Decimal(e.numerator)/decimal.Decimal(e.denominator)).sqrt()
                        self.assertLessEqual(abs(decimal.Decimal(cell['decimal_34sig'])-want),decimal.Decimal('1e-33'))
        self.assertEqual(r['correlation_dimensions'],[0]*7)
        return r
    def test_analytic(self):
        self.check([[1,0],[0,2]],[[1,1],[1,-1],[0,0]])
    def test_rank_one_and_zero(self):
        self.check([[1],[2]],[[1,0],[-2,0],[2,-1]])
        self.check([[0],[0]],[[1,0],[0,1]])
    def test_gram_25_cases(self):
        rng=random.Random(808)
        for case in range(25):
            n=1+case%5;m=1+case%8;cols=1+case%4
            a=[[rng.randint(-3,3) for _ in range(cols)] for _ in range(n)]
            j=[[rng.randint(-3,3) for _ in range(n)] for _ in range(m)]
            self.check(a,j)
    def test_dimensionless(self):
        self.check([[1,0],[0,1]],[[2,1],[1,-1]],[[1,0,0,0,0,0,0],[0,1,0,0,0,0,0]])
    def test_indefinite_and_asymmetric(self):
        p=receipt([[1,0,0],[0,1,0],[0,0,1]],[[1,0,0],[0,1,0],[0,0,1]])
        for c in [[['1/1','3/4','3/4'],['3/4','1/1','-3/4'],['3/4','-3/4','1/1']],[['1/1','1/2','0/1'],['0/1','1/1','0/1'],['0/1','0/1','1/1']],[['0/1','1/1','0/1'],['1/1','1/1','0/1'],['0/1','0/1','1/1']]]:
            q=dict(p,covariance_exact=c);self.assertEqual(cli(SOURCE,q).returncode,2)
    def test_shape_rank_dimensions_refused(self):
        p=receipt([[1,0],[0,1]],[[1,0],[0,1]])
        for q in [dict(p,output_covariance_rank=1),dict(p,input_covariance_rank=True),dict(p,output_covariance_psd=False),dict(p,covariance_dimensions=[]),dict(p,output_names=['x','x']),dict(p,covariance_exact=[['2/2','0/1'],['0/1','1/1']]),dict(p,standard_uncertainties_decimal_34sig=['2','1']),dict(p,extra='forged')]:
            self.assertEqual(cli(SOURCE,q).returncode,2)
    def test_bounds_and_duplicate(self):
        for raw in [' '*65537,'{"a":1,"a":1}','{"a":NaN}','{']:
            p=subprocess.run([sys.executable,'-I','-B','-c',SOURCE],input=raw,text=True,capture_output=True,timeout=5)
            self.assertEqual(p.returncode,2)
if __name__=='__main__':unittest.main()
