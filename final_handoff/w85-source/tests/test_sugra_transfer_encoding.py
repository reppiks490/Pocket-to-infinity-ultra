"""Explicit HTTP transfer coding consistency without network or credentials."""
import contextlib
import io
import json
import unittest
from unittest.mock import patch,Mock
from test_sugra_receipts import m,fixture_opener

class TransferEncoding(unittest.TestCase):
    def call(self,headers=(),chunked=False,change=None,suppress=False):
        opener=fixture_opener();context=opener.open.return_value
        context.__exit__.return_value=suppress
        reply=context.__enter__.return_value
        for v in headers:reply.headers["Transfer-Encoding"]=v
        reply.chunked=chunked;reply.chunk_left=None;reply.closed=False;reply.isclosed.return_value=False
        def decode(_):
            reply.isclosed.return_value=True
            if change=="ABSENT":
                if "Transfer-Encoding" in reply.headers:del reply.headers["Transfer-Encoding"]
            elif change=="FLAG":reply.chunked=not chunked
            elif change is not None:
                if "Transfer-Encoding" in reply.headers:del reply.headers["Transfer-Encoding"]
                reply.headers["Transfer-Encoding"]=change
            return {"fixture":True}
        with patch.object(m.urllib.request,"build_opener",return_value=opener),patch.object(m,"read_json_response",side_effect=decode) as reader,contextlib.redirect_stdout(io.StringIO()) as out:
            try:m.fetch("/fixture",auth=False);code=0
            except SystemExit as e:code=e.code
        return code,json.loads(out.getvalue()),reader.call_count
    def test_unsupported_and_duplicated_coding_refused(self):
        for v in ("gzip","gzip, chunked","identity",""):
            with self.subTest(v=v):
                self.assertEqual(self.call((v,),True),(1,{"error_code":"UNSUPPORTED_TRANSFER_ENCODING"},0))
        self.assertEqual(self.call(("chunked","chunked"),True),(1,{"error_code":"INVALID_RESPONSE"},0))
        self.assertEqual(self.call(("gzip",),True,suppress=True),(1,{"error_code":"INVALID_RESPONSE"},0))
    def test_flag_and_declaration_changes_refused(self):
        cases=[(("chunked",),False,None,0),((),True,None,0),
               (("chunked",),True,"ABSENT",1),(("chunked",),True,"FLAG",1),
               ((),False,"chunked",1)]
        for h,c,change,count in cases:
            with self.subTest(h=h,c=c,change=change):
                self.assertEqual(self.call(h,c,change),(1,{"error_code":"INVALID_RESPONSE"},count))
    def test_explicit_chunked_and_legacy_absence_positive(self):
        self.assertEqual(self.call(("chunked",),True),(0,{"fixture":True},1))
        self.assertEqual(self.call((),False),(0,{"fixture":True},1))
        from http.client import HTTPResponse
        sock=Mock()
        sock.makefile.return_value=io.BytesIO(b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n4\r\ntrue\r\n0\r\n\r\n")
        with contextlib.closing(HTTPResponse(sock)) as response:
            response.begin()
            self.assertEqual(m.declared_transfer_encoding(response),"chunked")
            self.assertEqual(response.read(),b"true")
            self.assertEqual(m.declared_transfer_encoding(response),"chunked")
