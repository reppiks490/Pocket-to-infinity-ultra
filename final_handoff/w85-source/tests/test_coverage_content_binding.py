"""Distinguish content identity from a caller's source commit claim."""
import unittest
import coverage_matrix as c
A='a'*40;B='b'*40
def row(i,name):return {'id':i,'name':name,'kind':'local','state':'bound_declaration','receipt_group':None}
class CoverageContent(unittest.TestCase):
    def test_source_only_change_does_not_imply_content_change(self):
        rows=[row(1,'a'),row(2,'b')]
        r=c.compare(rows,list(reversed(rows)),A,B)
        self.assertNotEqual(r['before']['source_bound_sha256'],r['after']['source_bound_sha256'])
        self.assertEqual(r['before']['row_content_sha256'],r['after']['row_content_sha256'])
        self.assertEqual(r['snapshot_binding'],{'source_claim_changed':True,'row_content_changed':False,'same_source_claim_different_observations':False})
    def test_same_source_with_changed_observations_is_visible(self):
        r=c.compare([row(1,'a')],[row(1,'b')],A,A)
        self.assertEqual(r['snapshot_binding'],{'source_claim_changed':False,'row_content_changed':True,'same_source_claim_different_observations':True})
        self.assertFalse(r['promotion_authorized'])
    def test_empty_and_aggregate_claim_not_qualified_content(self):
        r=c.compare([],[],A,A)
        self.assertFalse(r['snapshot_binding']['row_content_changed'])
        a=c.owner_claim_matrix(0,{}, {},A)
        self.assertIsNone(a['row_content_sha256'])
