"""Source, raw spelling, and normalized label identity remain distinct."""
import unittest
import reference_provenance as r
from test_reference_provenance import row
A='a'*40;B='b'*40
class ReferenceContent(unittest.TestCase):
    def test_spelling_only_changed_not_normalized_content(self):
        x=[row('r1','HTTPS://FIXTURE.invalid:443/%7e')];y=[row('r1','https://fixture.invalid/~')]
        d=r.compare(x,y,A,A)
        self.assertEqual(d['snapshot_binding'],{'source_claim_changed':False,'raw_content_changed':True,'normalized_content_changed':False,'same_source_claim_different_observations':True})
        self.assertFalse(d['reuse_authorized'])
    def test_source_only_and_changed_evidence(self):
        x=[row('r1','https://fixture.invalid/a')]
        self.assertEqual(r.compare(x,x,A,B)['snapshot_binding'],{'source_claim_changed':True,'raw_content_changed':False,'normalized_content_changed':False,'same_source_claim_different_observations':False})
        y=[dict(x[0],evidence_sha256='c'*64)]
        self.assertTrue(r.compare(x,y,A,A)['snapshot_binding']['normalized_content_changed'])
    def test_order_independent_but_id_binding_preserved(self):
        x=[row('r1','https://fixture.invalid/a'),row('r2','https://fixture.invalid/b')]
        a=r.report(x,A);b=r.report(x[::-1],B)
        self.assertEqual(a['raw_row_content_sha256'],b['raw_row_content_sha256'])
        self.assertEqual(a['normalized_row_content_sha256'],b['normalized_row_content_sha256'])
        self.assertNotEqual(a['normalized_row_content_sha256'],r.report([dict(x[0],id='r3'),x[1]],A)['normalized_row_content_sha256'])
