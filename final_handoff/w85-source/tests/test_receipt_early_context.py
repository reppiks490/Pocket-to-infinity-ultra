"""A stale supplied context cannot trigger comparison work."""
import unittest
from unittest.mock import patch
import receipt_compare as c
import receipt_compare_binding as b
from test_receipt_compare import BASE,row
class EarlyContext(unittest.TestCase):
    def test_stale_snapshot_rejected_without_recomputation(self):
        a=[row(run_id='3'*32,receipt_group='4'*64)]
        receipt=b.capture(BASE,a,artifact_mode='exact')
        changed=[dict(a[0],count=4)]
        with patch.object(c,'compare',wraps=c.compare) as compare:
            r=b.verify(receipt,BASE,changed,artifact_mode='exact')
            self.assertEqual(r['reason'],'CONTEXT_CHANGED');compare.assert_not_called()
    def test_bad_scope_not_reclassified_as_stale(self):
        receipt=b.capture(BASE,[],artifact_mode='exact')
        with patch.object(c,'compare',wraps=c.compare) as compare:
            for mode in ('bad','none',True):
                self.assertEqual(b.verify(receipt,BASE,[],artifact_mode=mode)['reason'],'INVALID_CONTEXT')
            compare.assert_not_called()
    def test_exact_context_recomputes_once(self):
        receipt=b.capture(BASE,[],artifact_mode='exact')
        with patch.object(c,'compare',wraps=c.compare) as compare:
            self.assertEqual(b.verify(receipt,BASE,[],artifact_mode='exact')['status'],'REPLAY_MATCHED')
            compare.assert_called_once()
