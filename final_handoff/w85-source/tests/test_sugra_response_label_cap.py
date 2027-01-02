import unittest
import test_sugra_content_encoding as ce
import test_sugra_transfer_encoding as te
import test_sugra_response_framing as cl
class ResponseLabelCap(unittest.TestCase):
    def test_padded_encoding_labels_rejected_before_adapter(self):
        a=ce.ContentEncoding();b=te.TransferEncoding()
        with self.subTest(label='content'):
            self.assertEqual(a.call((' '*129+'identity',)),(1,{'error_code':'INVALID_RESPONSE'},0))
        with self.subTest(label='transfer'):
            self.assertEqual(b.call((' '*129+'chunked',),True),(1,{'error_code':'INVALID_RESPONSE'},0))
    def test_padded_content_length_rejected_before_adapter(self):
        a=cl.DeclaredLength()
        self.assertEqual(a.call(lengths=(' '*65+'4',),before=4),(1,{'error_code':'INVALID_RESPONSE'},0))
    def test_normal_ascii_o_w_s_and_legacy_positive(self):
        self.assertEqual(ce.ContentEncoding().call((' IDENTITY\t',)),(0,{'fixture':True},1))
        self.assertEqual(te.TransferEncoding().call((' CHUNKED\t',),True),(0,{'fixture':True},1))
        self.assertEqual(cl.DeclaredLength().call(lengths=(' 4\t',),before=4),(0,{'fixture':True},1))
