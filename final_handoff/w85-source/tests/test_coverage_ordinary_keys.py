import unittest
from unittest.mock import patch
import coverage_matrix as c
class Key(str):pass
S='a'*40
ROW={'id':1,'name':'fixture','kind':'local','state':'bound_declaration','receipt_group':None}
class OrdinaryKeys(unittest.TestCase):
    def test_subclass_row_key_denied_before_digest(self):
        for key in ROW:
            x={Key(k) if k==key else k:v for k,v in ROW.items()}
            with patch.object(c,'_digest',side_effect=AssertionError('must not digest')):
                with self.assertRaises(ValueError):c.report([x],S)
    def test_claim_keys_must_be_ordinary(self):
        for classes,groups in [({Key('bound_declaration'):1},{}),
                               ({'bound_declaration':1},{Key('bound_declaration'):1})]:
            with self.assertRaises(ValueError):c.owner_claim_matrix(1,classes,groups,S)
    def test_valid_shape_and_exact_delta(self):
        r=c.report([ROW],S)
        self.assertEqual(r['rows'],1);self.assertFalse(r['promotion_authorized'])
        self.assertEqual(c.compare([ROW],[ROW],S,S)['identity_delta']['unchanged_ids'],1)
        self.assertEqual(c.owner_claim_matrix(1,{'bound_declaration':1},{'bound_declaration':1},S)['rows'],1)
