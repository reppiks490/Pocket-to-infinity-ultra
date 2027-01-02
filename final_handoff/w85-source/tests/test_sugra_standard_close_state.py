"""Exact stdlib parser completion and successful context-close are distinct."""
import contextlib,io,json,unittest
from http.client import HTTPResponse
from unittest.mock import Mock,patch
from test_sugra_receipts import m
class StandardCloseState(unittest.TestCase):
    def call(self,framing,change=None):
        body=b'true';header=b'HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n'
        if framing=='known':header+=b'Content-Length: 4\r\n'
        elif framing=='chunked':header+=b'Transfer-Encoding: chunked\r\n';body=b'4\r\ntrue\r\n0\r\n\r\n'
        sock=Mock();sock.makefile.return_value=io.BytesIO(header+b'\r\n'+body)
        r=HTTPResponse(sock);r.begin();r.geturl=lambda:m.BASE+'/fixture'
        opener=Mock();opener.open.return_value=r
        ordinary_close=r.close
        def clean():
            if change=='no-close':return
            ordinary_close()
            if change=='will-close':r.will_close=not r.will_close
            if change=='chunk-state':r.chunked=None
            if change=='chunk-left':r.chunk_left=17
            if change=='length-type':r.length='unknown'
        def decode(response):
            value=json.loads(response.read())
            # Modify only context cleanup, not read/parser completion.
            response.close=clean
            return value
        with patch.object(m.urllib.request,'build_opener',return_value=opener),patch.object(m,'read_json_response',side_effect=decode),contextlib.redirect_stdout(io.StringIO()) as out:
            try:m.fetch('/fixture',False);code=0
            except SystemExit as e:code=e.code
        ordinary_close()
        return code,json.loads(out.getvalue())
    def test_positive_standard_framings(self):
        for f in ('known','chunked','lengthless'):self.assertEqual(self.call(f),(0,True))
    def test_no_close_after_complete_read(self):
        for f in ('known','chunked','lengthless'):self.assertEqual(self.call(f,'no-close'),(1,{'error_code':'INVALID_RESPONSE'}))
    def test_parser_identity_cleanup_changes(self):
        for f in ('known','chunked','lengthless'):
            for mutation in ('will-close','chunk-state','chunk-left','length-type'):
                with self.subTest(framing=f,mutation=mutation):self.assertEqual(self.call(f,mutation),(1,{'error_code':'INVALID_RESPONSE'}))
