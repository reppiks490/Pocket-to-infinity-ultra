"""Same storage/name identity state movements are observations, not promotion."""
import itertools,unittest
import coverage_matrix as c
A='a'*40;B='b'*40
def row(i,state,group=None,name=None):
    return dict(id=i,name=name or 'fixture'+str(i),kind='local',state=state,receipt_group=group)
class StateTransitions(unittest.TestCase):
    def test_exhaustive_state_pairs_partition_stable_ids(self):
        old=[];new=[]
        for i,(x,y) in enumerate(itertools.product(c.STATES,repeat=2)):
            old.append(row(i,x));new.append(row(i,y))
        r=c.compare(old,new,A,B)
        matrix=r['stable_identity_state_transitions']
        self.assertEqual(len(matrix),len(c.STATES)**2)
        self.assertTrue(all(x['rows']==1 for x in matrix))
        self.assertEqual(sum(x['rows'] for x in matrix),r['identity_delta']['unchanged_ids']+r['identity_delta']['same_identity_changed_evidence_ids'])
        self.assertFalse(r['promotion_authorized'])
    def test_reassigned_and_added_removed_not_counted(self):
        a=[row(1,'blocked',name='old'),row(2,'missing_evidence'),row(3,'reference')]
        b=[row(1,'bound_declaration',name='new'),row(2,'bound_declaration','a'*64),row(4,'synthetic_task_label')]
        r=c.compare(a,b,A,B)
        self.assertEqual(r['stable_identity_state_transitions'],[{'before':'missing_evidence','after':'bound_declaration','rows':1}])
        self.assertFalse(r['invocation_authorized'])
    def test_group_only_change_stays_same_state_and_order_invariant(self):
        a=[row(1,'bound_declaration'),row(2,'blocked')];b=[row(1,'bound_declaration','b'*64),row(2,'blocked')]
        r=c.compare(a,b,A,B)
        self.assertEqual(r['stable_identity_state_transitions'],c.compare(a[::-1],b[::-1],A,B)['stable_identity_state_transitions'])
        self.assertEqual(sum(x['rows'] for x in r['stable_identity_state_transitions']),2)
        self.assertTrue(all(x['before']==x['after'] for x in r['stable_identity_state_transitions']))
