import hashlib
import json
import pathlib
import subprocess
import sys
import unittest
from unittest.mock import patch
from portable_lattice.l17.e06 import provenance_claims as m
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[2]

def sample():return json.loads((HERE/'example.json').read_bytes())
def repin(q):
    for d in q['datasets']:
        rows=[r for r in q['claim_rows'] if r['dataset_id']==d['dataset_id']]
        rows.sort(key=lambda r:json.dumps(r,sort_keys=True,separators=(',',':'),ensure_ascii=True))
        raw=json.dumps(rows,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
        d['sha256']=hashlib.sha256(b'pocket-lattice-e06-dataset-claims-v1\x00'+raw).hexdigest()

class Tests(unittest.TestCase):
    def test_valid(self):
        r=m.run(**sample())
        self.assertTrue(r['gate']['qualified'])
        self.assertEqual(r['reconciliation']['counts']['comparable_groups'],1)
        self.assertEqual(r['reconciliation']['groups'][0]['cross_source_spread'],'0.2')
        self.assertTrue(r['reconciliation']['groups'][0]['tolerance_disagreement'])
        self.assertEqual(r['reconciliation']['groups'][0]['spread'],'0.3')
        self.assertEqual(r['revision_audit']['counts']['repeated_digest'],1)
        self.assertEqual(r['revision_audit']['counts']['reversions'],1)

    def withheld(self,q,code):
        with patch.object(m.reconcile,'audit',side_effect=AssertionError('withheld stage called')):
            r=m.run(**q)
        self.assertFalse(r['gate']['qualified'])
        self.assertIn(code,r['gate']['blocker_codes'])
        self.assertIsNone(r['reconciliation'])
        self.assertIsNone(r['stage_hashes']['reconciliation'])

    def test_digest(self):
        q=sample();q['claim_rows'][0]['claim']['value']='12'
        self.withheld(q,'DATASET_DIGEST_MISMATCH')

    def test_unknown_dataset(self):
        q=sample();q['claim_rows'][0]['dataset_id']='unknown'
        repin(q);self.withheld(q,'UNKNOWN_CLAIM_DATASET')

    def test_gap(self):
        q=sample();q['claim_rows'].pop(1);repin(q)
        self.withheld(q,'REVISION_GAP')

    def test_cycle(self):
        q=sample();q['steps'][0]['inputs'].append('derived')
        self.withheld(q,'LINEAGE_INVALID')

    def test_revision_conflict(self):
        q=sample();q['claim_rows'][1]['claim']['revision_id']=q['claim_rows'][0]['claim']['revision_id']
        repin(q);self.withheld(q,'REVISION_CONFLICT')

    def test_context_mismatch(self):
        q=sample();q['claim_rows'][-1]['claim']['unit']='cm';repin(q)
        r=m.run(**q)
        self.assertTrue(r['gate']['qualified'])
        self.assertEqual(r['reconciliation']['counts']['comparable_groups'],0)
        self.assertEqual(r['reconciliation']['counts']['groups'],2)

    def test_order_and_multiplicity(self):
        q=sample();baseline=m.run(**q)
        for name in ('claim_rows','datasets','steps','revision_windows'):q[name].reverse()
        self.assertEqual(m.run(**q),baseline)
        q['claim_rows'].append(q['claim_rows'][0])
        self.withheld(q,'DATASET_DIGEST_MISMATCH')
        repin(q);self.assertTrue(m.run(**q)['gate']['qualified'])

    def test_explicit_trailing_gap(self):
        q=sample();q['revision_windows'][0]['end']=5
        self.withheld(q,'REVISION_GAP')

    def test_derived_bounds_and_explicit_absent_stream(self):
        q=sample();q.pop('revision_windows')
        r=m.run(**q)
        self.assertEqual(r['revision_audit']['window_mode'],'observed_end')
        self.assertTrue(r['gate']['qualified'])
        q=sample();q['revision_windows'].append({'measurement_id':'other','source_id':'C','start':1,'end':2})
        self.withheld(q,'REVISION_GAP')

    def test_stage_receipts(self):
        r=m.run(**sample())
        for stage,result in [('binding',r['bindings']),('lineage',r['lineage']),
                             ('revision',r['revision_audit']),('reconciliation',r['reconciliation'])]:
            expected=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()).hexdigest()
            self.assertEqual(r['stage_hashes'][stage]['output_sha256'],expected)
        identities={(x['source_id'],x['revision_id']):x['event_revision_id'] for x in r['revision_mapping']}
        self.assertNotEqual(identities['A','r1'],identities['B','r1'])

    def test_invalid(self):
        q=sample();q['claim_rows'][0]['claim']['value']=1
        with self.assertRaises(ValueError):m.run(**q)
        q=sample();q['tolerance']='-1'
        with self.assertRaises(ValueError):m.run(**q)

    def cli(self,b):return subprocess.run([sys.executable,'-B','-m','portable_lattice.l17.e06.provenance_claims'],cwd=ROOT,input=b,capture_output=True)

    def test_exact_cli(self):
        p=self.cli((HERE/'example.json').read_bytes())
        self.assertEqual((p.returncode,p.stderr,p.stdout),(0,b'',(HERE/'example.expected.json').read_bytes()))

    def test_bad_cli(self):
        for b in (b'{}',b'{"datasets":[],"datasets":[]}',b'{"x":NaN}',b'{"x":1.1}',b'\xff',b' '*2097153):
            p=self.cli(b);self.assertEqual((p.returncode,p.stdout),(2,b''))
            self.assertEqual(json.loads(p.stderr)['error']['code'],'INVALID_INPUT')
if __name__=='__main__':unittest.main()
