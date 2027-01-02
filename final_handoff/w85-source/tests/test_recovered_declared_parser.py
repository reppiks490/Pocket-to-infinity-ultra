import unittest,io,json,contextlib
from unittest.mock import Mock,patch
from http.client import HTTPResponse
from test_sugra_receipts import m
class RecoveredDeclaredParser(unittest.TestCase):
    def call(self,adapter):
        sock=Mock();sock.makefile.return_value=io.BytesIO(b'HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: 4\r\n\r\ntrue')
        r=HTTPResponse(sock);r.begin();r.geturl=lambda:m.BASE+'/fixture'
        opener=Mock();opener.open.return_value=r
        with patch.object(m.urllib.request,'build_opener',return_value=opener),patch.object(m,'read_json_response',side_effect=adapter),contextlib.redirect_stdout(io.StringIO()) as out:
            try:m.fetch('/fixture',False);code=0
            except SystemExit as e:code=e.code
        return code,json.loads(out.getvalue())
    def test_counter_only_or_manual_close_refuses(self):
        def counter(r):r.length=0;return True
        def close(r):r.read(1);r.length=0;r.close();return True
        for fn in (counter,close):
            self.assertEqual(self.call(fn),(1,{'error_code':'INCOMPLETE_RESPONSE'}))
    def test_complete_positive(self):
        self.assertEqual(self.call(lambda r:json.loads(r.read())),(0,True))
        self.assertEqual(self.call(lambda r:json.loads(r.read(2)+r.read(2))),(0,True))
