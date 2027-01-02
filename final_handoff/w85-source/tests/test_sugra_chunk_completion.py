"""Explicit chunked response completion, real stdlib parser on inert bytes."""
from http.client import HTTPResponse
import contextlib,io,json,unittest
from unittest.mock import Mock,patch
from test_sugra_receipts import m,fixture_opener
class ChunkCompletion(unittest.TestCase):
    def run_case(self,mode):
        sock=Mock();sock.makefile.return_value=io.BytesIO(b'HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n4\r\ntrue\r\n0\r\n\r\n')
        response=HTTPResponse(sock);response.begin();response.geturl=lambda:m.BASE+'/fixture'
        opener=Mock();opener.open.return_value=response
        def decode(r):
            if mode=='partial':r.read(2)
            elif mode=='body-only':r.read(4)
            elif mode=='manual-close':r.close()
            elif mode=='read-and-close':r.read();r.close()
            elif mode=='complete':r.read()
            return {'fixture':True}
        with patch.object(m.urllib.request,'build_opener',return_value=opener),patch.object(m,'read_json_response',side_effect=decode)as adapter,contextlib.redirect_stdout(io.StringIO())as out:
            try:m.fetch('/fixture',False);code=0
            except SystemExit as e:code=e.code
        self.assertEqual(adapter.call_count,1);return code,json.loads(out.getvalue())
    def test_partial_body_and_unread_terminator_refuse(self):
        for mode in ('partial','body-only','manual-close','read-and-close','unread'):
            with self.subTest(mode=mode):self.assertEqual(self.run_case(mode),(1,{'error_code':'INCOMPLETE_RESPONSE'}))
    def test_complete_parser_state_positive(self):self.assertEqual(self.run_case('complete'),(0,{'fixture':True}))
    def test_dirty_initial_parser_refuses_before_adapter(self):
        opener=fixture_opener();r=opener.open.return_value.__enter__.return_value;r.headers['Transfer-Encoding']='chunked';r.chunked=True;r.chunk_left=1;r.closed=False;r.isclosed.return_value=False
        with patch.object(m.urllib.request,'build_opener',return_value=opener),patch.object(m,'read_json_response',return_value={})as adapter,contextlib.redirect_stdout(io.StringIO())as out:
            with self.assertRaises(SystemExit):m.fetch('/fixture',False)
            self.assertEqual(json.loads(out.getvalue()),{'error_code':'INVALID_RESPONSE'});adapter.assert_not_called()
