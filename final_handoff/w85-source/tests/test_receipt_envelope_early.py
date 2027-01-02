import copy,unittest
from unittest.mock import patch
import receipt_compare_binding as b
from test_receipt_compare import BASE,row
class EarlyEnvelope(unittest.TestCase):
    def test_invalid_envelopes_refuse_before_comparison(self):
        rows=[row(run_id='3'*32,receipt_group='4'*64)]
        receipt=b.capture(BASE,rows,artifact_mode='exact')
        invalid=[None,{},dict(receipt,context_sha256='x'*64),dict(receipt,result_sha256='a'*63),
                 dict(receipt,source_authenticity_verified=0),dict(receipt,execution_authorized=True),
                 dict(receipt,independent_executions_verified=False),dict(receipt,result=[]),
                 dict(receipt,schema='other'),dict(receipt,scope='other')]
        for candidate in invalid:
            with patch.object(b,'capture',side_effect=AssertionError('must not compare')) as cap:
                self.assertEqual(b.verify(candidate,BASE,rows,artifact_mode='exact')['reason'],'INVALID_RECEIPT')
                cap.assert_not_called()
    def test_exact_valid_still_replays_and_changed_result_refuses(self):
        rows=[row(run_id='3'*32,receipt_group='4'*64)]
        receipt=b.capture(BASE,rows,artifact_mode='exact')
        self.assertEqual(b.verify(receipt,BASE,rows,artifact_mode='exact')['status'],'REPLAY_MATCHED')
        bad=copy.deepcopy(receipt);bad['result']['matching_distinct_group_labels']=99
        self.assertEqual(b.verify(bad,BASE,rows,artifact_mode='exact')['reason'],'RESULT_MISMATCH')
    def test_valid_envelope_invalid_context_refuses(self):
        receipt=b.capture(BASE,[],artifact_mode='exact')
        self.assertEqual(b.verify(receipt,BASE,[{}],artifact_mode='exact')['reason'],'INVALID_CONTEXT')
