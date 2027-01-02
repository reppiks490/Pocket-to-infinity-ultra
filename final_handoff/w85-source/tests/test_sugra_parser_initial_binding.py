"""Original standard parser framing must survive adapter decoding and close."""
import contextlib,io,json,unittest
from http.client import HTTPResponse
from unittest.mock import Mock,patch
from test_sugra_receipts import m
class InitialBinding(unittest.TestCase):
    def call(self,framing,stage=None,field=None,value=None):
        body=b'true';header=b'HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n'
        if framing=='known':header+=b'Content-Length: 4\r\n'
        elif framing=='chunked':header+=b'Transfer-Encoding: chunked\r\n';body=b'4\r\ntrue\r\n0\r\n\r\n'
        sock=Mock();sock.makefile.return_value=io.BytesIO(header+b'\r\n'+body)
        r=HTTPResponse(sock);r.begin();r.geturl=lambda:m.BASE+'/fixture';op=Mock();op.open.return_value=r
        original=r.close
        def close():
            original()
            if stage=='close':setattr(r,field,value)
        def decode(response):
            result=json.loads(response.read())
            if stage=='decode':setattr(response,field,value)
            response.close=close
            return result
        if stage=='initial':setattr(r,field,value)
        with patch.object(m.urllib.request,'build_opener',return_value=op),patch.object(m,'read_json_response',side_effect=decode) as reader,contextlib.redirect_stdout(io.StringIO()) as out:
            try:m.fetch('/fixture',False);code=0
            except SystemExit as e:code=e.code
        original();return code,json.loads(out.getvalue()),reader.call_count
    def test_ordinary_framing(self):
        for f in ('known','chunked','lengthless'):self.assertEqual(self.call(f),(0,True,1))
    def test_decode_drift_refused_even_when_close_preserves_mutation(self):
        for f in ('known','chunked','lengthless'):
            for field,value in [('version',10),('version',True),('will_close',None),('chunk_left',99)]:
                with self.subTest(f=f,field=field,value=value):self.assertEqual(self.call(f,'decode',field,value),(1,{'error_code':'INVALID_RESPONSE'},1))
    def test_initial_parser_shape_refuses_before_adapter(self):
        for f in ('known','chunked','lengthless'):
            for field,value in [('version',True),('will_close',None),('chunk_left',99)]:
                with self.subTest(f=f,field=field):self.assertEqual(self.call(f,'initial',field,value),(1,{'error_code':'INVALID_RESPONSE'},0))
    def test_post_close_version_drift(self):
        for f in ('known','chunked','lengthless'):
            self.assertEqual(self.call(f,'close','version',10),(1,{'error_code':'INVALID_RESPONSE'},1))
