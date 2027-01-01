"""The entered response must be the exact object returned by transport."""
import contextlib,io,json,unittest
from unittest.mock import patch,MagicMock
from test_sugra_receipts import m,fixture_opener
class ContextIdentity(unittest.TestCase):
    def call(self,substitute,suppressed=False):
        opener=fixture_opener();response=opener.open.return_value
        entered=response.__enter__.return_value
        if substitute:response.__enter__.return_value=entered if entered is not response else MagicMock(status=200,headers=response.headers,geturl=response.geturl)
        response.__exit__.return_value=suppressed
        with patch.object(m.urllib.request,'build_opener',return_value=opener),patch.object(m,'read_json_response',return_value={'fixture':True}) as decoder,contextlib.redirect_stdout(io.StringIO()) as out:
            try:m.fetch('/fixture',False);code=0
            except SystemExit as e:code=e.code
        response.__exit__.assert_called_once();return code,json.loads(out.getvalue()),decoder.call_count
    def test_substitute_refused_before_decode_even_if_suppressed(self):
        for suppress in (False,True):
            self.assertEqual(self.call(True,suppress),(1,{'error_code':'INVALID_RESPONSE'},0))
    def test_self_enter_preserves_success(self):
        self.assertEqual(self.call(False),(0,{'fixture':True},1))
