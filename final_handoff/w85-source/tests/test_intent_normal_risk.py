"""Non-prefix ambiguous results retain hidden top-ranked safety context."""
import copy
import unittest
import intent_retrieval as i
import intent_prefix as p
import intent_receipt as r

def row(n,name,alias,state='declared',desc=''):
    return dict(id=n,name=name,aliases=[alias],description=desc,state=state)

class NormalTieRisk(unittest.TestCase):
    def test_all_top_claimants_before_k(self):
        rows=[row(1,'fixture.one','same clue'),row(2,'fixture.two','same clue','blocked'),
              row(3,'fixture.three','same clue','quarantined','x\u202e'),
              row(4,'fixture.four','distinct','unknown','same clue')]
        for result in (i.rank('same clue',rows,k=1),i.prepare(rows[::-1]).rank('same clue',k=1),
                       p.prepare_prefix(rows).rank('same clue',k=1)):
            self.assertEqual(result['status'],'AMBIGUOUS')
            self.assertEqual(result['best_ties'],3)
            self.assertEqual(result['candidates'][0]['id'],1)
            self.assertEqual(result['best_candidate_review'],{'display_control_ids':1,'nondeclared_state_ids':2,
                'scope':'all_tied_best_candidates_before_limit'})
            self.assertIsNone(result['suggested_id'])
            self.assertFalse(result['invocation_authorized'])
    def test_lower_rank_risk_and_clean_ties_distinct(self):
        rows=[row(1,'alpha','same clue'),row(2,'beta','same clue'),row(3,'other','x','blocked','same clue\u202e')]
        self.assertNotIn('best_candidate_review',i.rank('same clue',rows,k=1))
        self.assertEqual(i.rank('alpha',rows)['status'],'DISCOVERY_ONLY')
    def test_receipt_replay_rejects_missing_tie_risk_evidence(self):
        rows=[row(1,'alpha','same clue'),row(2,'beta','same clue','unknown')]
        receipt=r.capture('same clue',rows,k=1)
        self.assertEqual(r.verify(receipt,'same clue',rows,k=1)['status'],'REPLAY_MATCHED')
        self.assertEqual(receipt['result']['best_candidate_review']['nondeclared_state_ids'],1)
        old=copy.deepcopy(receipt);old['result'].pop('best_candidate_review')
        self.assertEqual(r.verify(old,'same clue',rows,k=1)['reason'],'RESULT_MISMATCH')
