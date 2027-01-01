"""Successful cleanup cannot silently change final response metadata."""
import contextlib,io,json,unittest
from unittest.mock import patch
from test_sugra_receipts import m,fixture_opener
class CleanupReceipt(unittest.TestCase):
    def call(self,mutation):
        opener=fixture_opener();context=opener.open.return_value;response=context.__enter__.return_value
        response.headers['Content-Type']='application/json'
        response.headers['Content-Length']='16';response.length=16
        def read(_):response.length=0;return {'fixture':True}
        def cleanup(*args):
            if mutation=='target':response.geturl.side_effect=None;response.geturl.return_value=m.BASE+'/other'
            elif mutation=='status':response.status=429
            elif mutation=='media':response.headers.replace_header('Content-Type','text/plain')
            elif mutation=='length':response.headers.replace_header('Content-Length','17')
            elif mutation=='range':response.headers['Content-Range']='bytes 0-3/16'
            elif mutation=='coding':response.headers['Content-Encoding']='gzip'
            return False
        context.__exit__.side_effect=cleanup
        with patch.object(m.urllib.request,'build_opener',return_value=opener),patch.object(m,'read_json_response',side_effect=read) as reader,contextlib.redirect_stdout(io.StringIO()) as out:
            try:m.fetch('/fixture',False);code=0
            except SystemExit as e:code=e.code
        self.assertEqual(reader.call_count,1);self.assertEqual(opener.open.call_count,1);context.__exit__.assert_called_once()
        return code,json.loads(out.getvalue())
    def test_mutations_during_cleanup_are_invalid_not_http_status(self):
        for kind in ('target','status','media','length','range','coding'):
            with self.subTest(kind=kind):self.assertEqual(self.call(kind),(1,{'error_code':'INVALID_RESPONSE'}))
    def test_ordinary_cleanup_preserves_receipt(self):
        self.assertEqual(self.call(None),(0,{'fixture':True}))
