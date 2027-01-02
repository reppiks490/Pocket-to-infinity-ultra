"""Input changes cannot replay identical early-denial evidence."""
import copy,unittest
from unittest.mock import patch
import review_binding as b
import review_workflow as w
from test_review_workflow import fixture
class FullContext(unittest.TestCase):
    def test_same_denial_changed_raw_context_and_request_refused(self):
        f=fixture();f['context']['permission']='unknown';r=b.capture(**f)
        for field,key,value in [('context','permission','none'),('request','nonce','d'*32),('schema','count',{'kind':'string','required':True,'nullable':False}),('raw',None,'{"count":2}')]:
            changed=copy.deepcopy(f)
            if key is None:changed[field]=value
            else:changed[field][key]=value
            self.assertEqual(w.review(**f),w.review(**changed))
            self.assertEqual(b.verify(r,**changed)['reason'],'CONTEXT_CHANGED')
            self.assertIn('Exact review replay: REFUSED',b.summary(r,**changed))
    def test_exact_positive_and_bytes_distinction(self):
        f=fixture();r=b.capture(**f)
        self.assertEqual(b.verify(r,**f)['status'],'REPLAY_MATCHED')
        f['raw']=f['raw'].encode()
        self.assertEqual(b.verify(r,**f)['reason'],'CONTEXT_CHANGED')
        self.assertEqual(b.verify(b.capture(**f),**f)['status'],'REPLAY_MATCHED')
    def test_nonordinary_or_oversized_context_rejected_before_workflow(self):
        f=fixture();f['context']['permission']='unknown'
        for raw in [object(),'x'*65537,chr(0xd800)]:
            f['raw']=raw
            with patch.object(b.work,'review',side_effect=AssertionError('should not review')) as review:
                with self.assertRaises(ValueError):b.capture(**f)
                review.assert_not_called()
