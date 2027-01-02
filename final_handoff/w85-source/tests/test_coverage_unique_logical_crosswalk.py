import unittest
import coverage_matrix as c
A='a'*40;B='b'*40
def row(i,name,state='bound_declaration',group=None,kind='local'):
    return dict(id=i,name=name,kind=kind,state=state,receipt_group=group)
class LogicalCrosswalk(unittest.TestCase):
    def test_rekeyed_different_status_and_receipt_label(self):
        a=[row(1,'same','blocked','1'*64)]
        b=[row(2,'same','bound_declaration','2'*64)]
        x=c.compare(a,b,A,B)['unique_logical_identity_crosswalk']
        self.assertEqual(x['retained_unique_both'],1);self.assertEqual(x['moved_storage_ids'],1)
        self.assertEqual(x['state_transitions'],[{'before':'blocked','after':'bound_declaration','rows':1}])
        self.assertEqual(x['group_label_transitions']['changed_known'],1)
        self.assertFalse(x['identity_authenticated'])
    def test_ambiguity_and_kind_change_never_infer_remap(self):
        a=[row(1,'same'),row(2,'same'),row(3,'other')]
        b=[row(4,'same'),row(3,'other',kind='remote')]
        x=c.compare(a,b,A,B)['unique_logical_identity_crosswalk']
        self.assertEqual(x['retained_ambiguous_either'],1)
        self.assertEqual(x['retained_unique_both'],0)
        self.assertEqual(x['removed_logical_identities'],1);self.assertEqual(x['introduced_logical_identities'],1)
    def test_conservation_and_group_transitions_reconcile(self):
        a=[row(1,'a'),row(2,'b',group='1'*64),row(3,'c',group='2'*64),row(4,'d'),row(5,'e',group='3'*64)]
        b=[row(8,'a',group='4'*64),row(2,'b'),row(3,'c',group='5'*64),row(4,'d'),row(5,'e',group='3'*64)]
        r=c.compare(a,b,A,B);x=r['unique_logical_identity_crosswalk']
        self.assertEqual(x,c.compare(a[::-1],b[::-1],A,B)['unique_logical_identity_crosswalk'])
        self.assertEqual(set(x['group_label_transitions'].values()),{1})
        self.assertEqual(sum(x['group_label_transitions'].values()),x['retained_unique_both'])
        self.assertEqual(x['moved_storage_ids']+x['same_storage_ids'],x['retained_unique_both'])
        self.assertFalse(r['promotion_authorized'])
