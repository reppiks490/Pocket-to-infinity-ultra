import json, math, unittest
from pathlib import Path
from pocket_executor import Executor
from p12_statistics import NAMES

CASES=json.loads(Path(__file__).with_name('p12-reference.json').read_text())
class P12ReferenceTests(unittest.TestCase):
    def compare(self,observed,expected):
        if isinstance(expected,dict):
            self.assertEqual(observed.keys(),expected.keys())
            for k,v in expected.items(): self.compare(observed[k],v)
        elif isinstance(expected,list):
            self.assertEqual(len(observed),len(expected))
            for x,y in zip(observed,expected):self.compare(x,y)
        elif isinstance(expected,(int,float)):
            self.assertTrue(math.isclose(observed,expected,rel_tol=1e-9,abs_tol=1e-8),(observed,expected))
        else:self.assertEqual(observed,expected)
    def test_reference_cases(self):
        ex=Executor(lambda *args:self.fail('unexpected network I/O'))
        self.assertEqual({r['route'] for r in CASES},NAMES)
        for row in CASES:
            with self.subTest(route=row['route']):
                r=ex.run(row['route'],row['args'],'execute')
                self.assertEqual(r['status'],'EXECUTED',r);self.compare(r['result'],row['expected'])
    def test_refusals_and_bounds(self):
        ex=Executor()
        rows=[
            ('stats.robust_location',{'values':[0]*257}),
            ('stats.robust_location',{'values':[True]}),
            ('stats.robust_location',{'values':[float('nan')]}),
            ('stats.robust_location',{'values':[1e13]}),
            ('stats.robust_location',{'values':[1],'extra':1}),
            ('stats.winsorized_mean',{'values':[1,2],'fraction':-.01}),
            ('stats.kendall_tau_b',{'x':[1,2],'y':[1]}),
            ('stats.bootstrap_mean_ci',{'values':[1,2],'alpha':.1,'replicates':100,'seed':2**32}),
            ('stats.bootstrap_mean_ci',{'values':[1,2],'alpha':0,'replicates':100,'seed':1}),
            ('stats.permutation_mean',{'x':[1]*128,'y':[2]*129,'replicates':100,'seed':1}),
            ('stats.permutation_mean',{'x':[1,2],'y':[3,4],'replicates':100.5,'seed':1}),
            ('forecast.conformal_radius',{'actual':[1],'predicted':[1],'alpha':.1}),
            ('forecast.interval_score',{'actual':[1,2],'lower':[1],'upper':[2],'alpha':.1}),
            ('forecast.rolling_origin_naive',{'values':[1,2,3],'min_train':2,'horizon':1.5}),
            ('forecast.damped_holt',{'values':[1,2],'alpha':.5,'beta':0,'phi':.9,'horizon':129}),
            ('stats.binary_calibration',{'actual':[2],'predicted':[1],'bins':4}),
            ('stats.binary_calibration',{'actual':[1],'predicted':[1],'bins':33})
        ]
        for route,args in rows:
            with self.subTest(route=route,args=str(args)[:100]): self.assertEqual(ex.run(route,args,'execute')['status'],'REFUSED')
    def test_max_bounds_and_determinism(self):
        ex=Executor()
        rows=[('stats.bootstrap_mean_ci',dict(values=list(range(256)),alpha=.1,replicates=2000,seed=2**32-1)),
              ('stats.permutation_mean',dict(x=list(range(128)),y=list(range(1,129)),replicates=2000,seed=2**32-1)),
              ('stats.hodges_lehmann',dict(values=list(range(256)))),
              ('stats.theil_sen',dict(x=list(range(256)),y=[2*k+1 for k in range(256)]))]
        for route,args in rows:
            with self.subTest(route=route):
                r=ex.run(route,args,'execute');rr=ex.run(route,args,'execute')
                self.assertEqual(r['status'],'EXECUTED',r);self.assertEqual(r['result_sha256'],rr['result_sha256'])
        self.assertEqual(ex.run('stats.hodges_lehmann',dict(values=list(range(256))),'execute')['result']['walsh_pairs'],32896)
        self.assertEqual(ex.run('forecast.rolling_origin_naive',dict(values=[1,2,4,8,16],min_train=2,horizon=2),'execute')['result']['mae'],[3,9])
