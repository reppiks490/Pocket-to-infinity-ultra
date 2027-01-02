"""An explicitly empty HTTP body cannot supply a complete JSON receipt."""
import unittest
import test_sugra_response_framing as f
class EmptyBody(unittest.TestCase):
    def test_zero_and_padded_zero_refused_before_adapter(self):
        fixture=f.DeclaredLength()
        for token in ('0','0000',' 0 '):
            self.assertEqual(fixture.call(lengths=(token,),before=0),(1,{'error_code':'EMPTY_RESPONSE'},0))
    def test_suppressed_empty_response_no_adapter_or_payload(self):
        self.assertEqual(f.DeclaredLength().call(lengths=('0',),before=0,suppress=True),(1,{'error_code':'INVALID_RESPONSE'},0))
    def test_nonempty_and_unknown_legacy_not_reclassified(self):
        fixture=f.DeclaredLength()
        self.assertEqual(fixture.call(),(0,{'fixture':True},1))
        self.assertEqual(fixture.call(lengths=(),before=None,after=None),(0,{'fixture':True},1))
