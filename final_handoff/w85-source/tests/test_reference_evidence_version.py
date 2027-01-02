import unittest
import reference_provenance as p
S='a'*40;T='b'*40;H='c'*64
def row(i='r1',version='v1',url='https://ref.invalid/item',label=H):
    return dict(id=i,url=url,family='fixture',version=version,license_state='unknown',evidence_sha256=label)
class EvidenceVersion(unittest.TestCase):
    def test_unique_evidence_version_movement_across_rekey_and_endpoint(self):
        for a,b,expected in [('v1','v2','changed_known'),(None,'v2','became_known'),('v1',None,'became_missing'),(None,None,'unchanged_missing'),('v1','v1','unchanged_known')]:
            old=[row(version=a)];new=[row('r2',b,'https://newref.invalid/item')]
            r=p.compare(old,new,S,T)['evidence_label_delta']
            self.assertEqual(r['unique_version_label_transitions'][expected],1)
            self.assertEqual(sum(r['unique_version_label_transitions'].values()),1)
            self.assertFalse(r['content_identity_verified'])
    def test_ambiguous_label_excluded_from_version_transition(self):
        r=p.compare([row(),row('r2','v2')],[row('r3','v3')],S,T)['evidence_label_delta']
        self.assertEqual(r['retained_ambiguous_either'],1)
        self.assertEqual(sum(r['unique_version_label_transitions'].values()),0)
    def test_transition_counts_order_independent_and_reconcile(self):
        old=[row('a',None,label='1'*64),row('b','v1',label='2'*64)]
        new=[row('c','v2',label='1'*64),row('d',None,label='2'*64)]
        a=p.compare(old,new,S,T)['evidence_label_delta'];b=p.compare(old[::-1],new[::-1],S,T)['evidence_label_delta']
        self.assertEqual(a,b)
        self.assertEqual(sum(a['unique_version_label_transitions'].values()),a['unique_both_labels'])
        self.assertEqual(a['unique_version_label_transitions']['became_known'],1)
        self.assertEqual(a['unique_version_label_transitions']['became_missing'],1)
