"""Do not send path segments likely to be normalized differently by a server."""
import contextlib,io,json,unittest
from unittest.mock import patch
from test_sugra_receipts import m,fixture_opener
class AmbiguousPath(unittest.TestCase):
    def test_ambiguous_path_refused_before_fake_broker(self):
        for path in ('/a/../b','/a/./b','/a/%2e%2E/b','/a/.%2e/b','/a%2Fb','/a%5Cb'):
            with self.subTest(path=path),patch.object(m,'add_surrogate_to_request') as broker,patch.object(m.urllib.request,'build_opener',return_value=fixture_opener()) as transport,patch.object(m,'read_json_response',return_value={}),contextlib.redirect_stdout(io.StringIO()) as out:
                with self.assertRaises(SystemExit):m.fetch(path,True)
                self.assertEqual(json.loads(out.getvalue()),{'error_code':'INVALID_PATH'})
                broker.assert_not_called();transport.assert_not_called()
    def test_query_values_and_nonsegment_dots_preserved(self):
        opener=fixture_opener()
        path='/fixture/a.b?q=%2F%5C%2e'
        with patch.object(m.urllib.request,'build_opener',return_value=opener),patch.object(m,'read_json_response',return_value={}),patch.object(m,'add_surrogate_to_request'),contextlib.redirect_stdout(io.StringIO()):
            m.fetch(path,True)
        self.assertEqual(opener.open.call_args.args[0].full_url,m.BASE+path)
