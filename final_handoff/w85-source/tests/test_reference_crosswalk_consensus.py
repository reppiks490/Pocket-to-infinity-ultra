"""Independent storage, endpoint and evidence label crosswalks must not be conflated."""
import unittest,itertools
from test_reference_provenance import row
import reference_provenance as r
class JointCrosswalk(unittest.TestCase):
    def compare(self,a,b):return r.compare(a,b,'a'*40,'b'*40)['joint_label_crosswalk']
    def test_evidence_swap_conflicts_despite_stable_storage_and_urls(self):
        a=[row('a','https://x.invalid/a',evidence='1'*64),row('b','https://x.invalid/b',evidence='2'*64)]
        b=[dict(a[0],evidence_sha256='2'*64),dict(a[1],evidence_sha256='1'*64)]
        for x,y in itertools.product((a,a[::-1]),(b,b[::-1])):
            c=self.compare(x,y);self.assertEqual(c['conflicting_unique_targets'],2);self.assertEqual(c['all_three_agree'],0)
            self.assertFalse(c['identity_verified'])
    def test_move_supported_by_two_labels_and_no_storage(self):
        a=[row('a','https://x.invalid/a',evidence='1'*64)]
        b=[dict(a[0],id='b')]
        c=self.compare(a,b);self.assertEqual(c['two_agree'],1);self.assertEqual(c['missing_storage_target'],1)
    def test_ambiguous_before_or_after_not_independent_vote(self):
        a=[row('a','https://x.invalid/a',evidence='1'*64),row('b','https://x.invalid/b',evidence='1'*64)]
        b=[dict(a[0]),dict(a[1],url=a[0]['url'])]
        c=self.compare(a,b);self.assertEqual(c['ambiguous_evidence_label'],2);self.assertEqual(c['ambiguous_endpoint_label'],1)
        self.assertEqual(c['single_unique_target'],2)
    def test_total_partition_and_missing_evidence(self):
        a=[row('a','https://x.invalid/a'),row('b','https://x.invalid/b',evidence='2'*64),row('c','https://x.invalid/c',evidence='3'*64)]
        b=[dict(a[1]),row('d','https://x.invalid/new')]
        c=self.compare(a,b);self.assertEqual(c['no_unique_target'],2);self.assertEqual(c['all_three_agree'],1)
        self.assertEqual(c['missing_evidence_input'],1)
        self.assertEqual(sum(c[k] for k in ('no_unique_target','single_unique_target','two_agree','all_three_agree','conflicting_unique_targets')),len(a))
