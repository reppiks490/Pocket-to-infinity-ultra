import hashlib
import json
import pathlib
import subprocess
import sys
import unittest
from html.parser import HTMLParser
from portable_lattice.l03.e03.temporal_coverage import run

HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[2]

def sample():return json.loads((HERE/'example.json').read_bytes())
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()).hexdigest()

class Tests(unittest.TestCase):
    def test_temporal_conservation(self):
        r=run(**sample())
        self.assertEqual(r['selection']['counts']['excluded_recorded'],2)
        g=r['grid']
        self.assertEqual((g['observed_buckets'],g['expected_buckets'],g['duplicate_on_grid_observations'],
                          g['off_grid_observations'],g['out_of_window_observations']),(1,3,1,1,1))
        self.assertEqual(g['total_observations'],r['selection']['counts']['selected'])
        self.assertEqual(r['interval']['durations']['double_covered'],2)
        self.assertEqual(r['interval']['durations']['gap'],2)
        self.assertNotIn('future-only',str(r['selection']['selected']))
        self.assertFalse(r['report']['external_completeness_verified'])

    def test_late_known_only_changes_later_query(self):
        q=sample(); baseline=run(**q)
        q['known_at']='2026-01-02T00:00:00Z'
        later=run(**q)
        self.assertGreater(later['grid']['observed_buckets'],baseline['grid']['observed_buckets'])
        self.assertEqual(later['interval'],baseline['interval'])

    def test_hashes(self):
        q=sample();r=run(**q)
        stages=r['stage_hashes']
        self.assertEqual(stages['grid']['output_sha256'],digest(r['grid']))
        self.assertEqual(stages['interval']['output_sha256'],digest(r['interval']))
        self.assertEqual(stages['report']['output_sha256'],digest(r['report']))
        self.assertEqual(stages['report']['input_sha256'],digest({'grid':r['grid'],'interval':r['interval']}))
        timestamps=[s['effective_at'] for s in r['selection']['selected']]
        self.assertEqual(stages['grid']['input_sha256'],digest({**q['grid'],'observations':timestamps}))

    def test_empty(self):
        q=sample();q['revisions']=[];q['intervals']=[]
        r=run(**q)
        self.assertEqual(r['grid']['observed_buckets'],0)
        self.assertEqual(r['grid']['missing_buckets'],3)
        self.assertEqual(r['interval']['durations']['gap'],8)

    def test_html_static_accessible(self):
        p=run(**sample())['report']['html']
        self.assertIn('<html lang="en">',p)
        self.assertIn('<caption>',p)
        self.assertIn('caller-declared integer units',p)
        self.assertNotIn('<script',p)
        class Tags(HTMLParser):
            def __init__(self):
                super().__init__();self.tags=[];self.scope=[]
            def handle_starttag(self,t,attrs):
                self.tags.append(t)
                if t=='th':self.scope.append(dict(attrs).get('scope'))
        parser=Tags();parser.feed(p)
        self.assertEqual(parser.tags.count('table'),4)
        self.assertEqual(parser.tags.count('caption'),4)
        self.assertTrue(all(v in ('row','col') for v in parser.scope))

    def test_minimized_projection_and_invalid_ambiguity(self):
        q=sample();r=run(**q)
        self.assertTrue(all(set(x)=={'entity_id','revision_id','effective_at','recorded_at'}
                            for x in r['selection']['selected']))
        q['revisions'].append(dict(q['revisions'][0],revision_id='conflict'))
        with self.assertRaises(ValueError):run(**q)

    def test_invalid(self):
        for part,v in [('grid',{'start':'x','end':'x','step_seconds':1}),('interval_window',[9,1]),
                       ('revisions',[{'entity_id':'x'}]),('intervals',[{'id':'x','start':3,'end':2}])]:
            q=sample();q[part]=v
            with self.subTest(part=part),self.assertRaises(ValueError):run(**q)

    def cli(self,b):
        return subprocess.run([sys.executable,'-B','-m','portable_lattice.l03.e03.temporal_coverage'],cwd=ROOT,input=b,capture_output=True)

    def test_exact_cli(self):
        p=self.cli((HERE/'example.json').read_bytes())
        self.assertEqual((p.returncode,p.stderr,p.stdout),(0,b'',(HERE/'example.expected.json').read_bytes()))

    def test_bad_cli(self):
        for b in (b'{}',b'{"grid":{},"grid":{}}',b'{"x":NaN}',b'\xff',b' '*2097153):
            p=self.cli(b);self.assertEqual((p.returncode,p.stdout),(2,b''))
            self.assertEqual(json.loads(p.stderr)['error']['code'],'INVALID_INPUT')

if __name__=='__main__':unittest.main()
