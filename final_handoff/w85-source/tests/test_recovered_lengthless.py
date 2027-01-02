import unittest,io,json,contextlib
from unittest.mock import Mock,patch
from http.client import HTTPResponse
from test_sugra_receipts import m

class RecoveredLengthless(unittest.TestCase):
    def call(self,adapter,version='1.0'):
        sock=Mock();sock.makefile.return_value=io.BytesIO(('HTTP/'+version+' 200 OK\r\nContent-Type: application/json\r\n\r\ntrue').encode())
        r=HTTPResponse(sock);r.begin();r.geturl=lambda:m.BASE+'/fixture'
        opener=Mock();opener.open.return_value=r
        with patch.object(m.urllib.request,'build_opener',return_value=opener),patch.object(m,'read_json_response',side_effect=adapter),contextlib.redirect_stdout(io.StringIO()) as out:
            try:m.fetch('/fixture',False);code=0
            except SystemExit as e:code=e.code
        return code,json.loads(out.getvalue())
    def test_unread_or_partial_must_refuse(self):
        for adapter in (lambda r:True,lambda r:(r.read(1),True)[1],lambda r:(r.read(4),True)[1],lambda r:(r.close(),True)[1]):
            self.assertEqual(self.call(adapter),(1,{'error_code':'INCOMPLETE_RESPONSE'}))
    def test_standard_read_to_eof(self):
        for version in ('1.0','1.1'):
            self.assertEqual(self.call(lambda r:json.loads(r.read()),version),(0,True))
