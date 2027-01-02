import unittest
from unittest.mock import patch
import review_binding as b
from test_review_workflow import fixture
class EarlyReviewEnvelope(unittest.TestCase):
    def test_invalid_envelope_refused_without_recompute(self):
        f=fixture();r=b.capture(**f)
        for bad in [None,{},dict(r,schema='pocket.synthetic-query-review/1'),dict(r,query_sha256='x'*64),dict(r,context_sha256='a'*63),dict(r,result_sha256=1),dict(r,source_authenticity_verified=0),dict(r,execution_authorized=True),dict(r,invocation_authorized=True),dict(r,result=[])]:
            with self.subTest(kind=type(bad)),patch.object(b,'capture',side_effect=AssertionError('must not replay')) as cap:
                self.assertEqual(b.verify(bad,**f)['reason'],'INVALID_RECEIPT')
                self.assertIn('Plan: none',b.summary(bad,**f))
                cap.assert_not_called()
    def test_valid_envelope_still_recomputes_exact_context(self):
        f=fixture();r=b.capture(**f)
        self.assertEqual(b.verify(r,**f)['status'],'REPLAY_MATCHED')
        f['raw']='{"count":2}'
        self.assertEqual(b.verify(r,**f)['reason'],'CONTEXT_CHANGED')
        self.assertIn('Candidate ID (advisory): none',b.summary(r,**f))
    def test_valid_receipt_invalid_input_refuses(self):
        f=fixture();r=b.capture(**f);f['raw']=object()
        self.assertEqual(b.verify(r,**f)['reason'],'INVALID_REPLAY_INPUT')
