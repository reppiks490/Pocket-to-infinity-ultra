import unittest, json, subprocess, pathlib, sys, fractions as F, datetime as dt, random
if len(sys.argv)>1 and sys.argv[1].startswith('# AQ13'):
    SOURCE=sys.argv.pop(1)
else:SOURCE=(pathlib.Path(__file__).parent/'tide_pair.py').read_text()
def run(p):
    return subprocess.run([sys.executable,'-I','-B','-c',SOURCE],input=json.dumps(p),text=True,capture_output=True,timeout=5)
def ts(i):return (dt.datetime(2024,1,1)+dt.timedelta(minutes=6*i)).strftime('%Y-%m-%d %H:%M')
def obs(i,v,q='v',f='0,0,0,0',s='0.01'):
    return {'t':ts(i),'v':str(v),'q':q,'f':f,'s':s}
def pred(i,v):return {'t':ts(i),'v':str(v)}
def packet(o,p,slots=10,units='metric'):
    ctx={'station':'0000000','datum':'MLLW','units':units,'time_zone':'gmt','window_start':ts(0),'window_end':ts(slots)}
    return {'observed':{'context':dict(ctx,product='water_level'),'response':{'metadata':{'id':'0000000'},'data':o}},
            'predicted':{'context':dict(ctx,product='predictions'),'response':{'metadata':{'id':'0000000'},'predictions':p}}}
class Tests(unittest.TestCase):
    def output(self,x):
        p=run(x);self.assertEqual(p.returncode,0,p.stdout);self.assertTrue(p.stdout,'missing result');return json.loads(p.stdout)
    def test_exact_pairs_and_missing(self):
        d=self.output(packet([obs(0,'1.2'),obs(1,'-0.1'),obs(3,'1')],[pred(0,'1.0'),pred(1,'0.2'),pred(2,'1.1')]))
        self.assertEqual(d['matched_count'],2);self.assertEqual(d['bias_exact'],'-1/20');self.assertEqual(d['mae_exact'],'1/4')
        self.assertEqual(d['observed_only_count'],1);self.assertEqual(d['predicted_only_count'],1)
        self.assertEqual(d['unit'],'m')
        self.assertEqual([r['residual_exact'] for r in d['pairs']],['1/5','-3/10'])
    def test_quality_and_dupes(self):
        o=[obs(0,1),obs(0,2),obs(1,1,'p'),obs(2,1,f='1,0,0,0'),obs(3,1,f='0,0,1,0'),obs(4,1,f='0,0,0,2'),obs(5,1,s='-1'),obs(6,'')]
        d=self.output(packet(o,[pred(i,0) for i in range(8)]))
        self.assertEqual(d['matched_count'],0);self.assertIsNone(d['mae_exact']);self.assertEqual(d['observed_accounting']['rejected_rows'],8)
        self.assertEqual(d['observed_accounting']['reason_counts'],{'duplicate_time':2,'not_verified':1,'verified_flags_set':2,'invalid_flags':1,'invalid_sigma':1,'invalid_value':1})
    def test_exact_independent_oracle(self):
        rng=random.Random(1313)
        for trial in range(15):
            a={i:rng.randint(-1000,1000) for i in range(20) if rng.randrange(3)}
            b={i:rng.randint(-1000,1000) for i in range(20) if rng.randrange(3)}
            fmt=lambda x:str(FractionDecimal(x))
            d=self.output(packet([obs(i,fmt(a[i])) for i in reversed(a)],[pred(i,fmt(b[i])) for i in b],20))
            residual=[F.Fraction(a[i]-b[i],100) for i in sorted(set(a)&set(b))]
            self.assertEqual(d['matched_count'],len(residual))
            if residual:
                q=lambda x:f'{x.numerator}/{x.denominator}'
                self.assertEqual(d['bias_exact'],q(sum(residual)/len(residual)))
                self.assertEqual(d['mae_exact'],q(sum(map(abs,residual))/len(residual)))
    def test_context_refusals(self):
        for key,val in [('station','1234567'),('datum','MSL'),('units','english'),('time_zone','lst'),('window_end',ts(11)),('product','high_low')]:
            p=packet([],[]);p['predicted']['context'][key]=val;self.assertEqual(run(p).returncode,2)
        p=packet([],[]);p['observed']['response']['metadata']['id']='1234567';self.assertEqual(run(p).returncode,2)
        p=packet([],[]);p['predicted']['response']={'error':{'message':'anything'}};self.assertEqual(run(p).returncode,2)
    def test_grid_and_prediction_duplicates(self):
        o=[obs(0,1),obs(1,2),obs(10,1),dict(obs(2,1),t='2024-01-01 00:13'),dict(obs(3,1),t='2024-02-30 00:00')]
        p=[pred(0,0),pred(1,0),pred(1,1),pred(10,0),dict(pred(2,2),ty='H')]
        d=self.output(packet(o,p))
        self.assertEqual(d['matched_count'],1);self.assertEqual(d['observed_accounting']['rejected_rows'],3);self.assertEqual(d['predicted_accounting']['rejected_rows'],4)
    def test_empty_english_and_bounds(self):
        x=self.output(packet([],[],240,'english'));self.assertEqual(x['unit'],'ft');self.assertIsNone(x['bias_exact'])
        p=packet([],[]);del p['predicted']['response']['metadata'];self.assertFalse(self.output(p)['predicted_metadata_id_present'])
        self.assertEqual(run(packet([],[],241)).returncode,2)
        self.assertEqual(run(packet([obs(0,1)]*241,[])).returncode,2)
    def test_malformed(self):
        for raw in [' '*65537,'{"a":1,"a":1}','{"a":NaN}','{']:
            x=subprocess.run([sys.executable,'-I','-B','-c',SOURCE],input=raw,text=True,capture_output=True,timeout=5);self.assertEqual(x.returncode,2)
def FractionDecimal(x):return ('-' if x<0 else '')+str(abs(x)//100)+'.'+str(abs(x)%100).zfill(2)
if __name__=='__main__':unittest.main()
