import copy,unittest
from unittest.mock import patch
import receipt_compare_binding as binding
import receipt_compare as cmp
from test_receipt_compare import BASE,row
class SnapshotMutation(unittest.TestCase):
    def test_comparator_cannot_publish_result_for_changed_working_input(self):
        source=[row(run_id='3'*32,receipt_group='4'*64)]
        original=cmp.compare
        def mutate(base,rows,*,artifact_mode):
            rows[0]['run_id']='5'*32
            return original(base,rows,artifact_mode=artifact_mode)
        with patch.object(cmp,'compare',side_effect=mutate):
            with self.assertRaises(ValueError):binding.capture(BASE,source,artifact_mode='exact')
        self.assertEqual(source[0]['run_id'],'3'*32)
    def test_original_input_changed_during_verify_refuses(self):
        source=[row(run_id='3'*32,receipt_group='4'*64)]
        r=binding.capture(BASE,source,artifact_mode='exact')
        original=cmp.compare
        def mutate(base,rows,*,artifact_mode):
            result=original(base,rows,artifact_mode=artifact_mode)
            source[0]['run_id']='5'*32
            return result
        with patch.object(cmp,'compare',side_effect=mutate):
            verdict=binding.verify(r,BASE,source,artifact_mode='exact')
        self.assertEqual(verdict['status'],'REFUSED')
        self.assertFalse(verdict['execution_authorized'])
    def test_match_and_stale_early_refusal(self):
        source=[row(run_id='3'*32,receipt_group='4'*64)]
        r=binding.capture(BASE,source,artifact_mode='exact')
        self.assertEqual(binding.verify(r,BASE,source,artifact_mode='exact')['status'],'REPLAY_MATCHED')
        changed=copy.deepcopy(source);changed[0]['run_id']='5'*32
        with patch.object(cmp,'compare',side_effect=AssertionError('must not compare')):
            self.assertEqual(binding.verify(r,BASE,changed,artifact_mode='exact')['reason'],'CONTEXT_CHANGED')
